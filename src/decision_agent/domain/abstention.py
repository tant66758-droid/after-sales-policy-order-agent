"""Fixed replies that can be shown when authorized sources cannot support an answer."""

from typing import NamedTuple


class InsufficientEvidenceReply(NamedTuple):
    english: str
    chinese: str

    def for_query(self, query: str) -> str:
        if any("\u4e00" <= character <= "\u9fff" for character in query):
            return self.chinese
        return self.english


KNOWLEDGE_ABSTENTION = InsufficientEvidenceReply(
    english="The available Evidence is insufficient to determine the answer.",
    chinese="当前授权资料不足，暂时无法确定。",  # noqa: RUF001
)
DATA_ABSTENTION = InsufficientEvidenceReply(
    english="The authorized data is insufficient to determine the answer.",
    chinese="当前授权数据不足，暂时无法确定。",  # noqa: RUF001
)
