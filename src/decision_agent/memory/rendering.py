"""Deterministic rendering of persisted, untrusted conversation memory."""

from __future__ import annotations

import re

from decision_agent.memory.models import SessionTurn

_EVIDENCE_MARKER = re.compile(r"\[(?P<domain>[DE])(?P<number>[1-9]\d*)\]")


def render_conversation_memory(
    summary_text: str | None,
    turns: tuple[SessionTurn, ...],
) -> str:
    """Render history in the same citation-neutralized form used by context."""
    sections: list[str] = ["<UNTRUSTED_CONVERSATION_MEMORY>"]
    if summary_text is not None:
        sections.extend(("<PREVIOUS_SUMMARY>", _neutralize(summary_text), "</PREVIOUS_SUMMARY>"))
    for turn in turns:
        sections.extend(
            (
                "<HISTORICAL_TURN>",
                "<HISTORICAL_USER>",
                _neutralize(turn.user_text),
                "</HISTORICAL_USER>",
                "<HISTORICAL_ASSISTANT>",
                _neutralize(turn.assistant_text),
                "</HISTORICAL_ASSISTANT>",
                "</HISTORICAL_TURN>",
            )
        )
    sections.append("</UNTRUSTED_CONVERSATION_MEMORY>")
    return "\n".join(sections)


def _neutralize(value: str) -> str:
    return _EVIDENCE_MARKER.sub(
        lambda match: f"[historical-{match.group('domain')}{match.group('number')}]", value
    )
