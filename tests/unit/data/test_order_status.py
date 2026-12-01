from __future__ import annotations

# Full-width punctuation is intentional in Chinese conversation fixtures.
# ruff: noqa: RUF001
from contextlib import AbstractContextManager
from datetime import date
from typing import Any

import pytest
from sqlalchemy.exc import SQLAlchemyError

from decision_agent.data.order_status import (
    CurrentOrderStatus,
    OrderStatusLookupError,
    SQLAlchemyOrderStatusReader,
    extract_order_numbers,
    is_current_order_status_question,
    resolve_session_order_number,
)


class _Mappings:
    def __init__(self, row: dict[str, object] | None) -> None:
        self._row = row

    def first(self) -> dict[str, object] | None:
        return self._row


class _Result:
    def __init__(self, row: dict[str, object] | None = None) -> None:
        self._row = row

    def mappings(self) -> _Mappings:
        return _Mappings(self._row)


class _Connection(AbstractContextManager["_Connection"]):
    def __init__(self, row: dict[str, object] | None) -> None:
        self.row = row
        self.calls: list[tuple[str, dict[str, object] | None]] = []
        self.fail = False

    def __enter__(self) -> _Connection:
        return self

    def __exit__(self, *args: object) -> None:
        return None

    def execute(self, statement: Any, parameters: dict[str, object] | None = None) -> _Result:
        self.calls.append((str(statement), parameters))
        if self.fail:
            raise SQLAlchemyError("database details are private")
        return _Result(self.row)


class _Engine:
    def __init__(self, row: dict[str, object] | None = None) -> None:
        self.connection = _Connection(row)

    def connect(self) -> _Connection:
        return self.connection


def test_reader_uses_fixed_parameterized_tenant_owner_order_filter() -> None:
    engine = _Engine(
        {
            "order_number": "SO-2026-0401",
            "order_date": date(2026, 4, 5),
            "fulfillment_status": "shipped",
            "refund_status": "none",
        }
    )
    reader = SQLAlchemyOrderStatusReader(engine=engine)  # type: ignore[arg-type]

    result = reader.get_current_status(
        tenant_id="tenant-a",
        owner_subject_id="customer-a",
        order_number="SO-2026-0401' OR 1=1 --",
    )

    assert result == CurrentOrderStatus(
        order_number="SO-2026-0401",
        order_date=date(2026, 4, 5),
        fulfillment_status="shipped",
        refund_status="none",
    )
    query, parameters = engine.connection.calls[1]
    assert "so.tenant_id = :tenant_id" in query
    assert "so.owner_subject_id = :owner_subject_id" in query
    assert "so.order_number = :order_number" in query
    assert parameters == {
        "tenant_id": "tenant-a",
        "owner_subject_id": "customer-a",
        "order_number": "SO-2026-0401' OR 1=1 --",
    }
    assert "SO-2026-0401' OR 1=1 --" not in query


def test_reader_returns_no_row_for_missing_or_unowned_order() -> None:
    reader = SQLAlchemyOrderStatusReader(engine=_Engine())  # type: ignore[arg-type]
    assert (
        reader.get_current_status(
            tenant_id="tenant-a",
            owner_subject_id="customer-a",
            order_number="SO-2026-0401",
        )
        is None
    )


def test_reader_maps_database_failure_to_content_safe_error() -> None:
    engine = _Engine()
    engine.connection.fail = True
    reader = SQLAlchemyOrderStatusReader(engine=engine)  # type: ignore[arg-type]

    with pytest.raises(OrderStatusLookupError) as raised:
        reader.get_current_status(
            tenant_id="tenant-a",
            owner_subject_id="customer-a",
            order_number="SO-2026-0401",
        )

    assert "database details" not in str(raised.value)
    assert raised.value.__cause__ is None


def test_session_reference_uses_current_query_then_structured_or_legacy_memory() -> None:
    assert (
        resolve_session_order_number(
            current_query="SO-2026-0402 发货了吗？",
            snapshot_order_number="SO-2026-0401",
            prior_user_messages=("SO-2026-0399 退款了吗？",),
        )
        == "SO-2026-0402"
    )
    assert (
        resolve_session_order_number(
            current_query="那笔退款了吗？",
            snapshot_order_number="SO-2026-0401",
            prior_user_messages=(),
        )
        == "SO-2026-0401"
    )
    assert (
        resolve_session_order_number(
            current_query="那笔退款了吗？",
            snapshot_order_number=None,
            prior_user_messages=("SO-2026-0399 发货了吗？",),
        )
        == "SO-2026-0399"
    )
    assert extract_order_numbers("SO-2026-0401 和 so-2026-0402") == (
        "SO-2026-0401",
        "SO-2026-0402",
    )
    assert extract_order_numbers("订单号SO-2026-0401发货了吗") == ("SO-2026-0401",)


def test_order_status_question_requires_status_language_and_order_reference() -> None:
    assert is_current_order_status_question("那一单退款了吗？")
    assert is_current_order_status_question("退款了吗？", has_session_order=True)
    assert not is_current_order_status_question("订单 SO-2026-0401 是什么商品？")
    assert not is_current_order_status_question("退款政策是什么？")
    assert not is_current_order_status_question(
        "What is the refund policy?", has_session_order=True
    )
