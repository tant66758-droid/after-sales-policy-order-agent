"""Fixed, owner-scoped reader for current order fulfillment and refund status."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime
from typing import Protocol

from sqlalchemy import URL, Engine, create_engine, text
from sqlalchemy.exc import SQLAlchemyError

from decision_agent.config import Settings
from decision_agent.exceptions import ConfigurationError

_ORDER_NUMBER_PATTERN = re.compile(
    r"(?<![A-Za-z0-9_])SO-[0-9]{4}-[0-9]{4}(?![A-Za-z0-9_])", re.IGNORECASE
)
_ORDER_STATUS_TERMS = re.compile(
    r"(?:订单状态|发货(?:状态|进度|了吗|了没|了没有|到哪|情况)|"
    r"物流(?:状态|进度|到哪|在哪|情况)|配送(?:状态|进度|到哪|在哪|情况)|"
    r"到货(?:了吗|了没|了没有|时间|情况)|退款(?:状态|进度|了吗|了没|了没有|呢|情况)|"
    r"\bstatus\b|\bshipment status\b|\bshipping status\b|\bdelivery status\b|"
    r"\btracking\b|\bshipped yet\b|\bdelivered yet\b|\brefund status\b|"
    r"\brefund progress\b|\brefund yet\b|\brefund(?: status| progress| yet)?\s*[?!.]*$)",
    re.IGNORECASE,
)
_ORDER_REFERENCE_TERMS = re.compile(
    r"(?:订单|这单|那单|这一单|那一单|这笔|那笔|这个订单|那个订单|\border\b|"
    r"\bthis one\b|\bthat one\b|\bit\b)",
    re.IGNORECASE,
)

_CURRENT_ORDER_STATUS_SQL = """
SELECT
    so.order_number,
    so.order_date,
    (
        SELECT status_event.status
        FROM sales_order_status_history AS status_event
        WHERE status_event.sales_order_id = so.sales_order_id
          AND status_event.status_type = 'fulfillment'
        ORDER BY status_event.changed_at DESC,
                 status_event.sales_order_status_history_id DESC
        LIMIT 1
    ) AS fulfillment_status,
    (
        SELECT status_event.status
        FROM sales_order_status_history AS status_event
        WHERE status_event.sales_order_id = so.sales_order_id
          AND status_event.status_type = 'refund'
        ORDER BY status_event.changed_at DESC,
                 status_event.sales_order_status_history_id DESC
        LIMIT 1
    ) AS refund_status
FROM sales_orders AS so
WHERE so.tenant_id = :tenant_id
  AND so.owner_subject_id = :owner_subject_id
  AND so.order_number = :order_number
LIMIT 1
""".strip()


@dataclass(frozen=True, slots=True)
class CurrentOrderStatus:
    """Small fixed projection with no customer, payment, or line-item fields."""

    order_number: str
    order_date: date | datetime
    fulfillment_status: str | None
    refund_status: str | None


class OrderStatusLookupError(Exception):
    """Content-safe failure from the fixed order-status query."""


class OrderStatusReader(Protocol):
    """The only database operation exposed to the order-status tool."""

    def get_current_status(
        self, *, tenant_id: str, owner_subject_id: str, order_number: str
    ) -> CurrentOrderStatus | None:
        """Return the latest persisted status events for one owned order."""


class SQLAlchemyOrderStatusReader:
    """Execute one source-controlled, parameterized query using the read-only DB account."""

    def __init__(self, *, engine: Engine, query_timeout_seconds: float = 10) -> None:
        if query_timeout_seconds <= 0:
            raise ValueError("query_timeout_seconds must be positive")
        self._engine = engine
        self._query_timeout_ms = round(query_timeout_seconds * 1_000)

    @classmethod
    def from_settings(cls, settings: Settings) -> SQLAlchemyOrderStatusReader:
        if settings.db_readonly_password is None:
            raise ConfigurationError("database readonly password is required")
        url = URL.create(
            "mysql+pymysql",
            username=settings.db_readonly_username,
            password=settings.db_readonly_password.get_secret_value(),
            host=None if settings.db_unix_socket else settings.db_host,
            port=None if settings.db_unix_socket else settings.db_port,
            database=settings.db_database,
            query={"charset": "utf8mb4"},
        )
        return cls(
            engine=create_engine(
                url,
                pool_pre_ping=True,
                pool_size=settings.db_pool_size,
                max_overflow=0,
                pool_timeout=settings.db_pool_timeout_seconds,
                pool_recycle=1800,
                connect_args={
                    "connect_timeout": settings.db_connect_timeout_seconds,
                    "read_timeout": settings.db_query_timeout_seconds,
                    "write_timeout": settings.db_query_timeout_seconds,
                    "init_command": "SET time_zone = '+08:00'",
                    **({"unix_socket": settings.db_unix_socket} if settings.db_unix_socket else {}),
                },
            ),
            query_timeout_seconds=settings.db_query_timeout_seconds,
        )

    def get_current_status(
        self, *, tenant_id: str, owner_subject_id: str, order_number: str
    ) -> CurrentOrderStatus | None:
        try:
            with self._engine.connect() as connection:
                connection.execute(
                    text("SET SESSION MAX_EXECUTION_TIME = :timeout_ms"),
                    {"timeout_ms": self._query_timeout_ms},
                )
                row = (
                    connection.execute(
                        text(_CURRENT_ORDER_STATUS_SQL),
                        {
                            "tenant_id": tenant_id,
                            "owner_subject_id": owner_subject_id,
                            "order_number": order_number,
                        },
                    )
                    .mappings()
                    .first()
                )
        except SQLAlchemyError:
            raise OrderStatusLookupError() from None
        if row is None:
            return None
        try:
            return CurrentOrderStatus(
                order_number=row["order_number"],
                order_date=row["order_date"],
                fulfillment_status=row["fulfillment_status"],
                refund_status=row["refund_status"],
            )
        except (KeyError, TypeError, ValueError):
            raise OrderStatusLookupError() from None

    def close(self) -> None:
        """Release this reader's database connections."""
        self._engine.dispose()


def extract_order_numbers(text_value: str) -> tuple[str, ...]:
    """Return distinct explicit order numbers in appearance order."""
    return tuple(
        dict.fromkeys(
            match.group(0).upper() for match in _ORDER_NUMBER_PATTERN.finditer(text_value)
        )
    )


def is_current_order_status_question(text_value: str, *, has_session_order: bool = False) -> bool:
    """Recognize current fulfillment/refund questions that need an authoritative re-read."""
    if not _ORDER_STATUS_TERMS.search(text_value):
        return False
    return bool(
        extract_order_numbers(text_value)
        or _ORDER_REFERENCE_TERMS.search(text_value)
        or has_session_order
    )


def resolve_session_order_number(
    *, current_query: str, snapshot_order_number: str | None, prior_user_messages: tuple[str, ...]
) -> str | None:
    """Prefer one explicit current reference, then structured memory, then raw legacy turns."""
    current_numbers = extract_order_numbers(current_query)
    if current_numbers:
        return current_numbers[0] if len(current_numbers) == 1 else None
    if snapshot_order_number is not None:
        return snapshot_order_number
    for message in reversed(prior_user_messages):
        numbers = extract_order_numbers(message)
        if numbers:
            return numbers[0] if len(numbers) == 1 else None
    return None


def status_label(status: str | None, *, status_type: str) -> str:
    """Map the fixed database vocabulary to user-facing Chinese labels."""
    labels = {
        "fulfillment": {
            "confirmed": "已确认",
            "processing": "处理中",
            "shipped": "已发货",
            "delivered": "已送达",
            "cancelled": "已取消",
        },
        "refund": {
            "none": "未申请",
            "requested": "已申请",
            "reviewing": "审核中",
            "approved": "已批准",
            "rejected": "已拒绝",
            "refunded": "已退款",
        },
    }
    if status is None:
        return "暂无状态记录"
    return labels[status_type].get(status, "状态待确认")
