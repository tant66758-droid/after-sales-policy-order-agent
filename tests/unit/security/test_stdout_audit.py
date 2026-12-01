# Modified by tant66758-droid for the after-sales policy and order agent.
"""Mandatory stdout audit integrity and failure semantics; no cloud dependencies."""

import io
import json
from concurrent.futures import ThreadPoolExecutor

import pytest
from tests.unit.security.test_provider_policy_and_audit import _context, _event

from decision_agent.application.executor import FormalRequestExecutor
from decision_agent.application.models import FormalRequest
from decision_agent.context.conversation_memory import ConversationMemoryProjector
from decision_agent.coordination.models import CoordinatorResult, CoordinatorStatus
from decision_agent.observability.cloud_logging import CloudLogMetadata
from decision_agent.routing.models import RequestRoute
from decision_agent.security import (
    AuditChainError,
    DataClassification,
    DefaultDenyAuthorizationPolicy,
    DeterministicProviderRedactor,
    ProviderGovernance,
    ProviderPolicy,
    ProviderPolicyError,
    ProviderStage,
)
from decision_agent.security.audit import AuditEvent, StdoutAuditSink, _event_hash

pytestmark = pytest.mark.offline_integration


class FailingStream(io.StringIO):
    def __init__(self, *, fail_on=1, short=False, fail_flush=False):
        super().__init__()
        self.writes = 0
        self.fail_on = fail_on
        self.short = short
        self.fail_flush = fail_flush

    def write(self, value):
        self.writes += 1
        if self.writes >= self.fail_on:
            if self.short:
                return super().write(value[:10])
            if not self.fail_flush:
                raise OSError("PRIVATE_STREAM_SECRET")
        return super().write(value)

    def flush(self):
        if self.fail_flush:
            raise OSError("PRIVATE_FLUSH_SECRET")
        super().flush()


def test_stdout_chain_serializes_concurrent_events_with_release_metadata():
    stream = io.StringIO()
    metadata = CloudLogMetadata(release_id="p2", corpus_release_id="m2c1", revision="rev-1")
    sink = StdoutAuditSink(metadata=metadata, stream=stream)
    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(lambda n: sink.append(_event(n)), range(30)))
    previous = ""
    for line in stream.getvalue().splitlines():
        envelope = json.loads(line)
        assert set(envelope) == {"event", "severity", "runtime", "audit"}
        assert envelope["runtime"] == metadata.model_dump()
        event = AuditEvent.model_validate(envelope["audit"])
        assert event.previous_event_hash == previous
        assert event.event_hash == _event_hash(event.model_copy(update={"event_hash": ""}))
        previous = event.event_hash
    sink.close()
    sink.close()
    assert not stream.closed
    with pytest.raises(AuditChainError):
        sink.append(_event())


@pytest.mark.parametrize("options", [{}, {"short": True}, {"fail_flush": True}])
def test_write_failures_poison_sink_and_do_not_expose_underlying_error(options):
    stream = FailingStream(**options)
    sink = StdoutAuditSink(metadata=CloudLogMetadata(), stream=stream)
    with pytest.raises(AuditChainError) as caught:
        sink.append(_event())
    assert str(caught.value) == "audit_write_failed"
    with pytest.raises(AuditChainError, match="audit_sink_unavailable"):
        sink.append(_event())
    assert stream.writes == 1


@pytest.mark.parametrize("fail_on,expected_calls", [(1, 0), (2, 1)])
async def test_governance_denies_before_transport_or_after_completion_audit_failure(
    fail_on, expected_calls
):
    stream = FailingStream(fail_on=fail_on)
    sink = StdoutAuditSink(metadata=CloudLogMetadata(), stream=stream)
    governance = ProviderGovernance(
        policy=ProviderPolicy.controlled_mixed(),
        audit_sink=sink,
        redactor=DeterministicProviderRedactor(),
    )
    calls = []

    async def transport(payload):
        calls.append(payload)
        return {"content": "safe response"}

    with (
        governance.bind_request(
            request_id="request-1", trace_id="trace-1", security_context=_context()
        ),
        pytest.raises(ProviderPolicyError if fail_on == 1 else AuditChainError),
    ):
        await governance.call(
            stage=ProviderStage.ROUTING,
            payload={"query": "business question"},
            classification=DataClassification.INTERNAL,
            evidence_count=0,
            transport=transport,
        )
    assert len(calls) == expected_calls
    assert "business question" not in stream.getvalue()
    assert "safe response" not in stream.getvalue()


async def _execute_for_release(result, stream, *, query="private business question", context=None):
    from tests.unit.observability.test_executor_instrumentation import _Coordinator

    sink = StdoutAuditSink(metadata=CloudLogMetadata(), stream=stream)
    governance = ProviderGovernance(
        policy=ProviderPolicy.controlled_mixed(),
        audit_sink=sink,
        redactor=DeterministicProviderRedactor(),
    )
    executor = FormalRequestExecutor(
        coordinator=_Coordinator(result),
        memory_store=None,
        memory_projector=ConversationMemoryProjector(),
        authorization_policy=DefaultDenyAuthorizationPolicy(),
        provider_governance=governance,
    )
    return await executor.execute(
        FormalRequest(
            request_id="request-1",
            user_query=query,
            security_context=_context() if context is None else context,
        )
    )


_INSUFFICIENT_EN = "The available Evidence is insufficient to determine the answer."
_INSUFFICIENT_ZH = "当前授权资料不足，暂时无法确定。"  # noqa: RUF001


def _result_without_citations(
    answer, *, route=RequestRoute.KNOWLEDGE, skill="enterprise-knowledge-qa"
):
    return CoordinatorResult(
        status=CoordinatorStatus.COMPLETED,
        route=route,
        skill_name=skill,
        answer=answer,
        coordinator_steps=("route_request", "select_skill", "execute_skill"),
        tool_steps=("validate_selected_tool", "map_result"),
    )


@pytest.mark.parametrize("failing", [False, True])
@pytest.mark.parametrize("abstains", [False, True])
async def test_actual_executor_blocks_answer_release_when_stdout_audit_fails(failing, abstains):
    from tests.unit.observability.test_executor_instrumentation import _completed_result

    result = _result_without_citations(_INSUFFICIENT_EN) if abstains else _completed_result()
    stream = FailingStream(fail_on=3) if failing else io.StringIO()
    response = await _execute_for_release(result, stream)
    if failing:
        assert response.result.answer is None and not response.result.citations
        assert response.result.error_code == "response_release_blocked"
    else:
        assert response.result.answer == result.answer
        assert response.result.citations == result.citations
        assert (
            json.loads(stream.getvalue().splitlines()[-1])["audit"]["event_type"]
            == "response_release_allowed"
        )
    assert "private business question" not in stream.getvalue()
    assert result.answer not in stream.getvalue()


@pytest.mark.parametrize(
    ("route", "skill", "tool", "answer"),
    [
        (
            RequestRoute.KNOWLEDGE,
            "enterprise-knowledge-qa",
            "run_knowledge_agent",
            _INSUFFICIENT_ZH,
        ),
        (
            RequestRoute.DATA,
            "enterprise-data-analysis",
            "run_data_agent",
            "当前授权数据不足，暂时无法确定。",  # noqa: RUF001
        ),
    ],
)
async def test_chinese_abstention_is_returned_without_fabricated_citations(
    route, skill, tool, answer
):
    context = _context().model_copy(
        update={
            "allowed_scenarios": frozenset({route.value}),
            "allowed_skills": frozenset({skill}),
            "allowed_tools": frozenset({tool}),
        }
    )
    response = await _execute_for_release(
        _result_without_citations(answer, route=route, skill=skill),
        io.StringIO(),
        query="查询授权资料中没有的内容",
        context=context,
    )
    assert response.result.status is CoordinatorStatus.COMPLETED
    assert response.result.answer == answer
    assert response.result.citations == []


@pytest.mark.parametrize(
    "result",
    [
        _result_without_citations("The warranty is 36 months."),
        _result_without_citations(_INSUFFICIENT_EN + " The warranty is 36 months."),
        _result_without_citations(
            _INSUFFICIENT_EN, route=RequestRoute.DATA, skill="enterprise-data-analysis"
        ),
        _result_without_citations(_INSUFFICIENT_EN, skill="different-knowledge-skill"),
        CoordinatorResult(status=CoordinatorStatus.UNSUPPORTED, route=RequestRoute.UNSUPPORTED),
        CoordinatorResult(
            status=CoordinatorStatus.UNSUPPORTED,
            route=RequestRoute.UNSUPPORTED,
            answer="The refund was approved.",
            coordinator_steps=("route_request", "short_circuit_unsupported"),
        ),
    ],
)
async def test_executor_still_blocks_unverified_uncited_results(result):
    stream = io.StringIO()
    response = await _execute_for_release(result, stream)
    assert response.result.error_code == "response_release_blocked"
    assert response.result.answer is None and not response.result.citations
    assert (
        json.loads(stream.getvalue().splitlines()[-1])["audit"]["event_type"]
        == "response_release_blocked"
    )


async def test_unauthorized_request_cannot_release_an_abstention():
    context = _context().model_copy(update={"request_id": "different-request"})
    stream = io.StringIO()
    response = await _execute_for_release(
        _result_without_citations(_INSUFFICIENT_EN), stream, context=context
    )
    assert response.result.error_code == "response_release_blocked"
    assert response.result.answer is None
    assert [json.loads(line)["audit"]["event_type"] for line in stream.getvalue().splitlines()] == [
        "response_release_blocked"
    ]
