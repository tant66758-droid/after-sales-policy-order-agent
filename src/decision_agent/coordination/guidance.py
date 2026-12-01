"""Short, server-authored replies for requests that need no business tool."""

# ruff: noqa: RUF001 -- Chinese replies use full-width punctuation.

from decision_agent.routing.models import GuidanceKind
from decision_agent.security.models import SecurityContext

_OPENINGS = {
    GuidanceKind.GREETING: ("Hello! How can I help? ", "你好！今天想查什么？"),
    GuidanceKind.THANKS: ("You're welcome!", "不客气！"),
    GuidanceKind.HELP: ("Type your question directly in this chat. ", "直接在这里输入问题就可以。"),
    GuidanceKind.READ_ONLY: (
        "I can look up information. Changes need to be made in the business system. ",
        "这里可以查询信息。要修改记录，请到相应的业务系统操作。",
    ),
    GuidanceKind.OUT_OF_SCOPE: (
        "This workspace helps with enterprise questions. ",
        "这里可以帮你查询企业业务问题。",
    ),
}


def guidance_reply(kind: GuidanceKind, query: str, context: SecurityContext | None) -> str:
    chinese = any("\u4e00" <= char <= "\u9fff" for char in query)
    language = 1 if chinese else 0
    opening = _OPENINGS[kind][language]
    if kind is GuidanceKind.THANKS:
        return opening
    routes = {"knowledge", "data", "mixed"} if context is None else context.allowed_scenarios
    examples = []
    if "knowledge" in routes:
        examples.append(("What do the enterprise policies cover?", "有哪些企业制度？")[language])
    if "data" in routes:
        if (
            context is not None
            and context.order_status_scope
            and (context.data_scope is None or not context.data_scope.allowed_resources)
        ):
            examples.append(("Has my order shipped?", "我的订单发货了吗？")[language])
        else:
            examples.append(("Which products are low on stock?", "哪些产品库存不足？")[language])
    if "mixed" in routes:
        examples.append(
            ("What should we replenish under our inventory policy?", "按补货政策该补哪些货？")[
                language
            ]
        )
    if not examples:
        return opening.strip()
    if chinese:
        return opening + "比如可以问：" + "、".join(f"“{example}”" for example in examples)
    return opening + "For example: " + " ".join(f'"{example}"' for example in examples)
