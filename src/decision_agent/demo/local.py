# Modified by tant66758-droid for the after-sales policy and order agent.
"""Server-owned, least-privilege local demo over the formal configured runtime."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from contextlib import AsyncExitStack
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from tempfile import gettempdir
from types import MappingProxyType
from uuid import uuid4

from decision_agent.application import FormalRequest, FormalRequestExecutor, FormalResponse
from decision_agent.application.bootstrap import RuntimeBuilder
from decision_agent.application.configured_runtime import create_configured_runtime_builder
from decision_agent.config import Settings
from decision_agent.security import (
    DataScope,
    KnowledgeScope,
    OrderStatusScope,
    SecurityContext,
    SessionScope,
    build_security_context,
    make_system_principal,
)

_DEMO_TENANT = "local-demo-tenant"
_DEMO_SUBJECT = "local-demo-principal"
_DEMO_ROLE = "local_demo_reader"
_KNOWLEDGE_NAMESPACE = "enterprise_kb"


class DemoCase(StrEnum):
    """Closed set of server-owned demo requests; arbitrary prompts are not accepted."""

    KNOWLEDGE = "knowledge"
    DATA = "data"
    ORDERS = "orders"
    MIXED = "mixed"


@dataclass(frozen=True, slots=True)
class DemoSpecification:
    question: str
    scenario: str
    workflow: str
    skill: str
    tools: frozenset[str]
    document_ids: frozenset[str]
    data_resources: frozenset[str]


DEMO_SPECIFICATIONS: Mapping[DemoCase, DemoSpecification] = MappingProxyType(
    {
        DemoCase.KNOWLEDGE: DemoSpecification(
            question="What are the business positioning and demonstration scope of Huaheng Intelligent Technology Co., Ltd.?",
            scenario="knowledge",
            workflow="direct",
            skill="enterprise-knowledge-qa",
            tools=frozenset({"run_knowledge_agent"}),
            document_ids=frozenset(
                {
                    "DOC-AGENT-001",
                    "DOC-CS-001",
                    "DOC-CS-002",
                    "DOC-FIN-001",
                    "DOC-HR-001",
                    "DOC-INV-001",
                    "DOC-ORG-001",
                    "DOC-PROC-001",
                    "DOC-PROC-002",
                    "DOC-SALES-001",
                    "DOC-SALES-002",
                    "DOC-SEC-001",
                }
            ),
            data_resources=frozenset(),
        ),
        DemoCase.DATA: DemoSpecification(
            question="As of June 30, 2026, which products are below safety stock?",
            scenario="data",
            workflow="direct",
            skill="enterprise-data-analysis",
            tools=frozenset({"run_data_agent"}),
            document_ids=frozenset(),
            data_resources=frozenset(
                {"products", "inventory_snapshots", "purchase_orders", "suppliers"}
            ),
        ),
        DemoCase.ORDERS: DemoSpecification(
            question="Has order SO-2026-0401 shipped, and what is its current refund status?",
            scenario="data",
            workflow="direct",
            skill="enterprise-data-analysis",
            tools=frozenset({"run_data_agent"}),
            document_ids=frozenset(),
            data_resources=frozenset(),
        ),
        DemoCase.MIXED: DemoSpecification(
            question=(
                "Based solely on current inventory data and DOC-INV-001 Inventory Safety Threshold and Replenishment Policy, "
                "analyze inventory risks as of June 30, 2026; provide a risk overview, policy basis, and action recommendations, "
                "with both data and knowledge citations."
            ),
            scenario="mixed",
            workflow="controlled_mixed",
            skill="inventory-risk-diagnosis",
            tools=frozenset({"run_data_agent", "run_knowledge_agent"}),
            document_ids=frozenset({"DOC-INV-001"}),
            data_resources=frozenset(
                {"products", "inventory_snapshots", "purchase_orders", "suppliers"}
            ),
        ),
    }
)


def prepare_demo_settings(
    settings: Settings,
    *,
    repository_root: Path,
    audit_root: Path | None = None,
) -> Settings:
    """Force the demo audit sink outside the repository and enable the fixed workflow."""
    repository = repository_root.resolve()
    external_root = (audit_root or Path(gettempdir()) / "enterprise-decision-agent-audit").resolve()
    if external_root == repository or repository in external_root.parents:
        raise ValueError("demo audit root must be outside the repository")
    external_root.mkdir(parents=True, exist_ok=True)
    audit_path = external_root / f"local-demo-{uuid4().hex}.jsonl"
    return settings.model_copy(
        update={
            "audit_mode": "file",
            "audit_log_path": audit_path,
            "controlled_workflow_enabled": True,
        }
    )


def build_demo_security_context(
    cases: Iterable[DemoCase],
    *,
    request_id: str,
    trace_id: str,
    include_session_scope: bool = False,
) -> SecurityContext:
    """Build immutable grants for a closed set of server-owned Demo cases."""
    selected_cases = tuple(dict.fromkeys(cases))
    if not selected_cases:
        raise ValueError("at least one demo case is required")
    specifications = tuple(DEMO_SPECIFICATIONS[case] for case in selected_cases)
    principal = make_system_principal(
        subject_id=_DEMO_SUBJECT,
        tenant_id=_DEMO_TENANT,
        roles=frozenset({_DEMO_ROLE}),
    )
    data_resources = frozenset(
        resource for specification in specifications for resource in specification.data_resources
    )
    document_ids = frozenset(
        document_id
        for specification in specifications
        for document_id in specification.document_ids
    )
    data_scope = (
        DataScope(
            tenant_id=_DEMO_TENANT,
            allowed_domains=frozenset({"enterprise_operations"}),
            allowed_resources=data_resources,
            allowed_query_capabilities=frozenset({"read"}),
        )
        if data_resources
        or any(specification.scenario == "data" for specification in specifications)
        else None
    )
    knowledge_scope = (
        KnowledgeScope(
            tenant_id=_DEMO_TENANT,
            allowed_namespaces=frozenset({_KNOWLEDGE_NAMESPACE}),
            allowed_document_ids=document_ids,
            mixed_allowed_document_ids=(
                DEMO_SPECIFICATIONS[DemoCase.MIXED].document_ids
                if DemoCase.MIXED in selected_cases
                else None
            ),
        )
        if document_ids
        else None
    )
    return build_security_context(
        principal=principal,
        request_id=request_id,
        trace_id=trace_id,
        allowed_scenarios=frozenset(specification.scenario for specification in specifications),
        allowed_workflows=frozenset(specification.workflow for specification in specifications),
        allowed_skills=frozenset(specification.skill for specification in specifications),
        allowed_tools=frozenset(
            tool for specification in specifications for tool in specification.tools
        ),
        data_scope=data_scope,
        order_status_scope=(
            OrderStatusScope(tenant_id=_DEMO_TENANT) if DemoCase.ORDERS in selected_cases else None
        ),
        knowledge_scope=knowledge_scope,
        session_scope=(
            SessionScope(tenant_id=_DEMO_TENANT, subject_id=_DEMO_SUBJECT)
            if include_session_scope
            else None
        ),
    )


def build_demo_request(case: DemoCase, *, request_id: str, trace_id: str) -> FormalRequest:
    """Build a fixed request and immutable grants; caller input cannot enlarge either scope."""
    specification = DEMO_SPECIFICATIONS[case]
    context = build_demo_security_context(
        (case,),
        request_id=request_id,
        trace_id=trace_id,
    )
    return FormalRequest(
        request_id=request_id,
        user_query=specification.question,
        security_context=context,
    )


async def run_demo(
    case: DemoCase,
    *,
    settings: Settings,
    runtime_builder_factory: Callable[[Settings], RuntimeBuilder] = (
        create_configured_runtime_builder
    ),
) -> FormalResponse:
    """Execute exactly one fixed case through the configured formal runtime."""
    request_id = f"local-demo-{uuid4().hex}"
    request = build_demo_request(case, request_id=request_id, trace_id=f"trace-{uuid4().hex}")
    async with AsyncExitStack() as stack:
        executor = await runtime_builder_factory(settings)(stack)
        if not isinstance(executor, FormalRequestExecutor):
            raise TypeError("configured runtime did not return FormalRequestExecutor")
        return await executor.execute(request)
