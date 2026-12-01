from datetime import UTC, datetime
from unittest.mock import AsyncMock

import pytest

from decision_agent.application.configured_runtime import _GovernedRouter
from decision_agent.context import ConversationMemoryProjection, RequestContextRuntime
from decision_agent.demo import DemoCase, build_demo_request
from decision_agent.routing.prompt import ROUTER_SYSTEM_PROMPT
from decision_agent.security import (
    DeterministicProviderRedactor,
    InMemoryAuditSink,
    ProviderGovernance,
    ProviderPolicy,
    ProviderPolicyError,
)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("history", "error"),
    [
        ("The previous answer was thirty-six months.", None),
        ("password=private-test-marker", "provider_sensitive_input_detected"),
        ("x" * 2001, "provider_payload_too_large"),
    ],
)
async def test_governed_followup_measures_and_screens_only_selected_text(history, error):
    security = build_demo_request(
        DemoCase.DATA, request_id="test", trace_id="trace"
    ).security_context
    assert security is not None
    governance = ProviderGovernance(
        policy=ProviderPolicy.controlled_mixed(),
        audit_sink=InMemoryAuditSink(),
        redactor=DeterministicProviderRedactor(),
    )
    provider = AsyncMock()
    provider.route_with_trace.return_value = "route"
    router = _GovernedRouter(provider=provider, governance=governance)
    context = RequestContextRuntime(request_id="test", created_at=datetime.now(UTC))
    question = "Which suppliers are there?"
    user = context.user_request(question)
    system = context.system_instruction("router-instruction", ROUTER_SYSTEM_PROMPT)
    memory = context.add_conversation_memory(
        ConversationMemoryProjection(content=history, estimated_tokens=10)
    )
    selected = (system, user, memory)
    with governance.bind_request(request_id="test", trace_id="trace", security_context=security):
        call = router.route_with_trace(
            user_query=question,
            selected_items=selected,
            trace_parent_context=None,
            trace_recorder=None,
        )
        if error:
            with pytest.raises(ProviderPolicyError, match=error):
                await call
            provider.route_with_trace.assert_not_awaited()
        else:
            assert await call == "route"
            assert provider.route_with_trace.await_args.kwargs["selected_items"] == selected
