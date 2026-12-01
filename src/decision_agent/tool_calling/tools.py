# Modified by tant66758-droid for the after-sales policy and order agent.
"""High-level tool adapters that reuse existing Agent entry points only."""

# Full-width punctuation is intentional in user-facing Chinese messages.
# ruff: noqa: RUF001

from __future__ import annotations

import asyncio
from collections.abc import Callable
from typing import Protocol

from decision_agent.agents.data_answer_generator import DataAnswerGenerator
from decision_agent.agents.data_query_planner import DataQueryPlanner
from decision_agent.data.order_status import (
    CurrentOrderStatus,
    OrderStatusLookupError,
    OrderStatusReader,
    extract_order_numbers,
    is_current_order_status_question,
    status_label,
)
from decision_agent.domain.citation_evidence import (
    MAX_PARENT_PREVIEW_CHARS,
    MAX_PREVIEW_ROWS,
    DatabaseCitation,
    KnowledgeCitation,
)
from decision_agent.observability.execution import TraceSpanRecorder
from decision_agent.observability.models import TraceContext
from decision_agent.security import SecurityContext, SecurityErrorCode
from decision_agent.tool_calling.models import AgentToolResult
from decision_agent.workflows.data_agent import (
    DataAgentState,
    DataAgentStatus,
    EnterpriseDataClient,
    run_data_agent,
)
from decision_agent.workflows.knowledge_qa import Answerability, KnowledgeQAState, run_knowledge_qa


class HighLevelAgentTool(Protocol):
    """The only tool shape visible to the native tool-calling runtime."""

    async def run(self, *, query: str) -> AgentToolResult:
        """Run one existing high-level Agent and project its safe public result."""


class KnowledgeAgentTool:
    """Adapter over the existing compiled Knowledge QA graph; no retrieval is reimplemented."""

    def __init__(self, *, graph: object) -> None:
        self._graph = graph

    async def run(self, *, query: str) -> AgentToolResult:
        state = await run_knowledge_qa(self._graph, user_query=query)
        return _knowledge_result(state)

    async def run_with_trace(
        self,
        *,
        query: str,
        trace_recorder: TraceSpanRecorder | None = None,
        trace_parent_context: TraceContext | None = None,
        security_context: SecurityContext | None = None,
    ) -> AgentToolResult:
        """Run the reusable graph with optional request-local observability context."""
        if security_context is not None and security_context.knowledge_scope is None:
            return AgentToolResult(
                status="failed",
                error_code=SecurityErrorCode.KNOWLEDGE_SCOPE_MISSING.value,
            )
        state = await run_knowledge_qa(
            self._graph,
            user_query=query,
            trace_recorder=trace_recorder,
            trace_parent_context=trace_parent_context,
            knowledge_scope=None if security_context is None else security_context.knowledge_scope,
        )
        return _knowledge_result(state)

    async def run_with_scope(
        self, *, query: str, security_context: SecurityContext
    ) -> AgentToolResult:
        """Run only with a context propagated from the secured formal request path."""
        if security_context.knowledge_scope is None:
            return AgentToolResult(
                status="failed",
                error_code=SecurityErrorCode.KNOWLEDGE_SCOPE_MISSING.value,
            )
        state = await run_knowledge_qa(
            self._graph,
            user_query=query,
            knowledge_scope=security_context.knowledge_scope,
        )
        return _knowledge_result(state)


class DataAgentTool:
    """Adapter over the existing Data Agent, which keeps its MCP-only data path."""

    def __init__(
        self,
        *,
        planner: DataQueryPlanner,
        enterprise_data_client_factory: Callable[[], EnterpriseDataClient],
        answer_generator: DataAnswerGenerator,
        order_status_reader: OrderStatusReader | None = None,
    ) -> None:
        self._planner = planner
        self._enterprise_data_client_factory = enterprise_data_client_factory
        self._answer_generator = answer_generator
        self._order_status_reader = order_status_reader

    async def run(self, *, query: str) -> AgentToolResult:
        if is_current_order_status_question(query):
            return _order_status_unconfirmed()
        state = await run_data_agent(
            query=query,
            planner=self._planner,
            enterprise_data_client_factory=self._enterprise_data_client_factory,
            answer_generator=self._answer_generator,
        )
        return _data_result(state)

    async def run_with_trace(
        self,
        *,
        query: str,
        trace_recorder: TraceSpanRecorder | None = None,
        trace_parent_context: TraceContext | None = None,
        security_context: SecurityContext | None = None,
    ) -> AgentToolResult:
        """Run the existing Data workflow with optional request-local trace context."""
        order_result = await self._run_order_status_if_requested(
            query=query,
            security_context=security_context,
        )
        if order_result is not None:
            return order_result
        if security_context is not None and security_context.data_scope is None:
            return AgentToolResult(
                status="failed",
                error_code=SecurityErrorCode.DATA_SCOPE_MISSING.value,
            )
        state = await run_data_agent(
            query=query,
            planner=self._planner,
            enterprise_data_client_factory=self._enterprise_data_client_factory,
            answer_generator=self._answer_generator,
            trace_recorder=trace_recorder,
            trace_parent_context=trace_parent_context,
            data_scope=None if security_context is None else security_context.data_scope,
        )
        return _data_result(state)

    async def run_with_scope(
        self, *, query: str, security_context: SecurityContext
    ) -> AgentToolResult:
        """Fail before MCP construction unless the secured request grants Data access."""
        order_result = await self._run_order_status_if_requested(
            query=query,
            security_context=security_context,
        )
        if order_result is not None:
            return order_result
        scope = security_context.data_scope
        if scope is None:
            error_code = SecurityErrorCode.DATA_SCOPE_MISSING.value
        elif not scope.permits(domain="enterprise_operations"):
            error_code = SecurityErrorCode.DATA_SCOPE_VIOLATION.value
        else:
            error_code = None
        if error_code is not None:
            return AgentToolResult(status="failed", error_code=error_code)
        state = await run_data_agent(
            query=query,
            planner=self._planner,
            enterprise_data_client_factory=self._enterprise_data_client_factory,
            answer_generator=self._answer_generator,
            data_scope=scope,
        )
        return _data_result(state)

    async def _run_order_status_if_requested(
        self,
        *,
        query: str,
        security_context: SecurityContext | None,
    ) -> AgentToolResult | None:
        has_session_order = (
            security_context is not None and security_context.session_order_number is not None
        )
        if not (
            (security_context is not None and security_context.order_status_intent)
            or is_current_order_status_question(query, has_session_order=has_session_order)
        ):
            return None
        if (
            security_context is None
            or security_context.order_status_scope is None
            or security_context.order_status_scope.tenant_id != security_context.principal.tenant_id
        ):
            return _order_status_unconfirmed()

        explicit_numbers = extract_order_numbers(query)
        if len(explicit_numbers) > 1 or security_context.order_reference_ambiguous:
            return _order_status_clarification("请一次提供一笔订单的订单号，我再查询它的当前状态。")
        order_number = (
            explicit_numbers[0] if explicit_numbers else security_context.session_order_number
        )
        if order_number is None:
            return _order_status_clarification("请提供订单号，或在同一会话中先提到要查询的订单。")
        if self._order_status_reader is None:
            return _order_status_unconfirmed()

        try:
            result = await asyncio.to_thread(
                self._order_status_reader.get_current_status,
                tenant_id=security_context.principal.tenant_id,
                owner_subject_id=security_context.principal.subject_id,
                order_number=order_number,
            )
        except (OrderStatusLookupError, OSError, TimeoutError):
            return _order_status_unconfirmed()
        except Exception:
            return _order_status_unconfirmed()
        if result is None:
            return _order_status_unconfirmed()
        return AgentToolResult(
            status="succeeded",
            answer=_format_order_status(result),
            citations=["[D1]"],
            evidence=[
                DatabaseCitation(
                    citation="[D1]",
                    tables=("sales_orders", "sales_order_status_history"),
                    columns=("order_number", "order_date", "fulfillment_status", "refund_status"),
                    rows=(
                        (
                            result.order_number,
                            result.order_date.isoformat(),
                            result.fulfillment_status,
                            result.refund_status,
                        ),
                    ),
                    row_count=1,
                )
            ],
        )


def _knowledge_result(state: KnowledgeQAState) -> AgentToolResult:
    if state.answerability is Answerability.FAILED or state.answer is None:
        return AgentToolResult(
            status="failed",
            error_code=state.errors[0].code if state.errors else "knowledge_agent_failed",
        )
    details = []
    for item in state.selected_evidence:
        citation = f"[{item.evidence_id}]"
        if citation in state.citations:
            original = state.full_parent_text.get(item.parent_id, item.content)
            details.append(
                KnowledgeCitation(
                    citation=citation,
                    document_id=item.document_id,
                    parent_id=item.parent_id,
                    content=original[:MAX_PARENT_PREVIEW_CHARS],
                    display_truncated=len(original) > MAX_PARENT_PREVIEW_CHARS
                    or (item.truncated and item.parent_id not in state.full_parent_text),
                )
            )
    return AgentToolResult(
        status="succeeded", answer=state.answer, citations=state.citations, evidence=details
    )


def _data_result(state: DataAgentState) -> AgentToolResult:
    if state.status is DataAgentStatus.FAILED or state.answer is None:
        return AgentToolResult(
            status="failed",
            error_code=state.errors[0].code if state.errors else "data_agent_failed",
        )
    return AgentToolResult(
        status="succeeded",
        answer=state.answer,
        citations=state.citations,
        evidence=[
            DatabaseCitation(
                citation=f"[{item.evidence_id}]",
                tables=tuple(item.accessed_tables),
                columns=tuple(item.columns),
                rows=tuple(tuple(row) for row in item.rows[:MAX_PREVIEW_ROWS]),
                row_count=item.row_count,
                query_result_truncated=item.truncated,
            )
            for item in state.data_evidence
            if f"[{item.evidence_id}]" in state.citations
        ],
    )


def _order_status_unconfirmed() -> AgentToolResult:
    return AgentToolResult(
        status="succeeded",
        answer="暂时无法确认这笔订单的当前状态，请核对订单号或稍后重试。[D1]",
        citations=["[D1]"],
    )


def _order_status_clarification(message: str) -> AgentToolResult:
    return AgentToolResult(status="succeeded", answer=f"{message}[D1]", citations=["[D1]"])


def _format_order_status(status: CurrentOrderStatus) -> str:
    fulfillment = status_label(status.fulfillment_status, status_type="fulfillment")
    refund = status_label(status.refund_status, status_type="refund")
    return f"订单 {status.order_number} 当前发货状态为“{fulfillment}”，退款状态为“{refund}”。[D1]"
