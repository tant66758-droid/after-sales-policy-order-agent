from __future__ import annotations

# Full-width punctuation is intentional in Chinese conversation fixtures.
# ruff: noqa: RUF001
from datetime import date

import pytest

from decision_agent.data.order_status import (
    CurrentOrderStatus,
    OrderStatusLookupError,
)
from decision_agent.security import (
    OrderStatusScope,
    SecurityErrorCode,
    build_security_context,
    make_test_principal,
)
from decision_agent.tool_calling.tools import DataAgentTool


class _StatusReader:
    def __init__(self, current: CurrentOrderStatus | None) -> None:
        self.current = current
        self.calls: list[dict[str, str]] = []
        self.error = False

    def get_current_status(self, **kwargs: str) -> CurrentOrderStatus | None:
        self.calls.append(kwargs)
        if self.error:
            raise OrderStatusLookupError()
        return self.current


def _security_context(
    *,
    order_scope: bool = True,
    session_order_number: str | None = "SO-2026-0401",
    order_reference_ambiguous: bool = False,
):
    return build_security_context(
        principal=make_test_principal(
            subject_id="customer-a",
            tenant_id="tenant-a",
            roles=frozenset({"order_reader"}),
        ),
        request_id="request-1",
        trace_id="trace-1",
        allowed_scenarios=frozenset({"data"}),
        allowed_workflows=frozenset({"direct"}),
        allowed_skills=frozenset({"enterprise-data-analysis"}),
        allowed_tools=frozenset({"run_data_agent"}),
        order_status_scope=(OrderStatusScope(tenant_id="tenant-a") if order_scope else None),
    ).model_copy(
        update={
            "session_order_number": session_order_number,
            "order_status_intent": True,
            "order_reference_ambiguous": order_reference_ambiguous,
        }
    )


def _tool(reader: _StatusReader) -> DataAgentTool:
    def unexpected_client() -> object:
        raise AssertionError("order-status questions must not enter the SQL planner")

    return DataAgentTool(
        planner=object(),  # type: ignore[arg-type]
        enterprise_data_client_factory=unexpected_client,
        answer_generator=object(),  # type: ignore[arg-type]
        order_status_reader=reader,
    )


@pytest.mark.asyncio
async def test_followup_queries_re_read_current_status_using_session_order_and_owner() -> None:
    reader = _StatusReader(
        CurrentOrderStatus(
            order_number="SO-2026-0401",
            order_date=date(2026, 4, 5),
            fulfillment_status="shipped",
            refund_status="reviewing",
        )
    )
    tool = _tool(reader)
    context = _security_context()

    first = await tool.run_with_scope(query="那笔订单现在退款了吗？", security_context=context)
    reader.current = CurrentOrderStatus(
        order_number="SO-2026-0401",
        order_date=date(2026, 4, 5),
        fulfillment_status="delivered",
        refund_status="refunded",
    )
    second = await tool.run_with_scope(query="那一单发货了吗？", security_context=context)

    assert first.answer == "订单 SO-2026-0401 当前发货状态为“已发货”，退款状态为“审核中”。[D1]"
    assert second.answer == "订单 SO-2026-0401 当前发货状态为“已送达”，退款状态为“已退款”。[D1]"
    assert len(reader.calls) == 2
    (detail,) = second.evidence
    assert detail.tables == ("sales_orders", "sales_order_status_history")
    assert detail.rows[0] == ("SO-2026-0401", "2026-04-05", "delivered", "refunded")
    assert all(
        call
        == {
            "tenant_id": "tenant-a",
            "owner_subject_id": "customer-a",
            "order_number": "SO-2026-0401",
        }
        for call in reader.calls
    )


@pytest.mark.asyncio
async def test_explicit_order_number_works_without_prior_session_reference() -> None:
    reader = _StatusReader(
        CurrentOrderStatus(
            order_number="SO-2026-0402",
            order_date=date(2026, 4, 22),
            fulfillment_status="shipped",
            refund_status="none",
        )
    )

    result = await _tool(reader).run_with_scope(
        query="SO-2026-0402 的发货状态是什么？",
        security_context=_security_context(session_order_number=None),
    )

    assert result.status == "succeeded"
    assert reader.calls[0]["order_number"] == "SO-2026-0402"


@pytest.mark.asyncio
async def test_missing_order_scope_fails_closed_without_calling_reader() -> None:
    reader = _StatusReader(None)
    result = await _tool(reader).run_with_scope(
        query="我的订单发货了吗？",
        security_context=_security_context(order_scope=False),
    )

    assert result.answer is not None and "暂时无法确认" in result.answer
    assert reader.calls == []
    assert result.evidence == []


@pytest.mark.asyncio
async def test_missing_or_other_owners_order_has_the_same_non_enumerating_answer() -> None:
    reader = _StatusReader(None)
    result = await _tool(reader).run_with_scope(
        query="SO-2026-0402 发货了吗？",
        security_context=_security_context(session_order_number=None),
    )

    assert result.answer == "暂时无法确认这笔订单的当前状态，请核对订单号或稍后重试。[D1]"
    assert reader.calls[0]["owner_subject_id"] == "customer-a"


@pytest.mark.asyncio
async def test_query_failure_returns_temporary_unconfirmed_message() -> None:
    reader = _StatusReader(None)
    reader.error = True
    result = await _tool(reader).run_with_scope(
        query="那单退款了吗？", security_context=_security_context()
    )

    assert result.answer == "暂时无法确认这笔订单的当前状态，请核对订单号或稍后重试。[D1]"
    assert len(reader.calls) == 1


@pytest.mark.asyncio
async def test_ambiguous_multiple_orders_request_clarification_without_lookup() -> None:
    reader = _StatusReader(None)
    result = await _tool(reader).run_with_scope(
        query="SO-2026-0401 和 SO-2026-0402 都发货了吗？",
        security_context=_security_context(order_reference_ambiguous=True),
    )

    assert result.answer == "请一次提供一笔订单的订单号，我再查询它的当前状态。[D1]"
    assert reader.calls == []


@pytest.mark.asyncio
async def test_ordinary_data_query_still_requires_data_scope() -> None:
    result = await _tool(_StatusReader(None)).run_with_scope(
        query="Which products are below safety stock?",
        security_context=_security_context().model_copy(
            update={"order_status_intent": False, "session_order_number": None}
        ),
    )

    assert result.status == "failed"
    assert result.error_code == SecurityErrorCode.DATA_SCOPE_MISSING.value
