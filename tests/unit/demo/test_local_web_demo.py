# Modified by tant66758-droid for the after-sales policy and order agent.
from __future__ import annotations

import pytest
from starlette.requests import Request

from decision_agent.demo import DemoCase, build_demo_request
from decision_agent.demo.web import LocalDemoSecurityContextResolver
from decision_agent.security import SecurityAuthorizationError, SecurityErrorCode


def _request(client_host: str | None) -> Request:
    scope = {
        "type": "http",
        "method": "POST",
        "path": "/api/v1/agent/execute",
        "headers": [],
        "client": (client_host, 50000) if client_host is not None else None,
        "server": ("127.0.0.1", 8000),
        "scheme": "http",
        "query_string": b"",
    }
    return Request(scope)


def test_default_web_workspace_allows_three_routes_with_owned_resource_grants() -> None:
    web = LocalDemoSecurityContextResolver().resolve(
        request=_request("127.0.0.1"), request_id="unified-workspace"
    )
    knowledge = build_demo_request(
        DemoCase.KNOWLEDGE, request_id="knowledge", trace_id="knowledge"
    ).security_context
    data = build_demo_request(DemoCase.DATA, request_id="data", trace_id="data").security_context
    assert knowledge is not None and data is not None
    assert web.allowed_scenarios == {"knowledge", "data", "mixed"}
    assert web.allowed_workflows == {"direct", "controlled_mixed"}
    assert web.knowledge_scope is not None and knowledge.knowledge_scope is not None
    assert (
        web.knowledge_scope.allowed_document_ids == knowledge.knowledge_scope.allowed_document_ids
    )
    assert web.knowledge_scope.for_mixed().allowed_document_ids == {"DOC-INV-001"}
    assert web.data_scope == data.data_scope
    assert web.order_status_scope is None
    assert web.session_scope is not None


@pytest.mark.parametrize("case", [DemoCase.KNOWLEDGE, DemoCase.DATA])
def test_web_freeform_questions_receive_same_resource_grants_as_cli(case: DemoCase) -> None:
    web = LocalDemoSecurityContextResolver(case).resolve(
        request=_request("127.0.0.1"), request_id="browser-request"
    )
    cli = build_demo_request(case, request_id="cli-request", trace_id="cli-trace").security_context

    assert cli is not None
    assert web.knowledge_scope == cli.knowledge_scope
    assert web.data_scope == cli.data_scope
    assert web.order_status_scope is None


def test_local_demo_resolver_accepts_only_loopback_and_builds_server_owned_context() -> None:
    context = LocalDemoSecurityContextResolver(DemoCase.MIXED).resolve(
        request=_request("127.0.0.1"),
        request_id="browser-request",
    )

    assert context.request_id == "browser-request"
    assert context.principal.subject_id == "local-demo-principal"
    assert context.allowed_scenarios == frozenset({"mixed"})
    assert context.allowed_workflows == frozenset({"controlled_mixed"})
    assert context.allowed_skills == frozenset({"inventory-risk-diagnosis"})
    assert context.allowed_tools == frozenset({"run_data_agent", "run_knowledge_agent"})
    assert context.data_scope is not None
    assert context.data_scope.allowed_query_capabilities == frozenset({"read"})
    assert context.data_scope.allowed_resources == frozenset(
        {"products", "inventory_snapshots", "purchase_orders", "suppliers"}
    )
    assert context.knowledge_scope is not None
    assert context.order_status_scope is None
    assert context.knowledge_scope.allowed_document_ids == frozenset({"DOC-INV-001"})
    assert context.session_scope is not None
    assert context.session_scope.tenant_id == context.principal.tenant_id
    assert context.session_scope.subject_id == context.principal.subject_id


def test_order_demo_grants_only_the_dedicated_order_status_scope() -> None:
    context = LocalDemoSecurityContextResolver(DemoCase.ORDERS).resolve(
        request=_request("127.0.0.1"),
        request_id="browser-order-request",
    )

    assert context.order_status_scope is not None
    assert context.data_scope is not None
    assert context.data_scope.allowed_resources == frozenset()
    assert context.session_scope is not None


def test_local_demo_resolver_rejects_non_loopback_before_runtime() -> None:
    resolver = LocalDemoSecurityContextResolver(DemoCase.MIXED)

    try:
        resolver.resolve(request=_request("192.0.2.10"), request_id="remote-request")
    except SecurityAuthorizationError as exc:
        assert exc.code == SecurityErrorCode.UNAUTHENTICATED.value
    else:  # pragma: no cover - explicit fail-closed assertion
        raise AssertionError("non-loopback request was accepted")
