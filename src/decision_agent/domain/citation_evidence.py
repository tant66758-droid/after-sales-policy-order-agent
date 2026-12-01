"""Bounded source details for citations shown in the local web UI."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

MAX_PREVIEW_ROWS = 25
MAX_PARENT_PREVIEW_CHARS = 20_000


class DatabaseCitation(BaseModel):
    """Tables read and a preview of this query's returned rows."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    citation: str = Field(pattern=r"^\[D[1-9][0-9]*\]$")
    source_type: Literal["database"] = "database"
    tables: tuple[str, ...] = Field(min_length=1)
    columns: tuple[str, ...]
    rows: tuple[tuple[str | int | float | bool | None, ...], ...] = Field(
        max_length=MAX_PREVIEW_ROWS
    )
    row_count: int = Field(ge=0)
    query_result_truncated: bool = False

    @model_validator(mode="after")
    def validate_rows(self) -> DatabaseCitation:
        if len(self.rows) > self.row_count or any(
            len(row) != len(self.columns) for row in self.rows
        ):
            raise ValueError("preview rows must match the returned count and columns")
        return self


class KnowledgeCitation(BaseModel):
    """The parent chunk identified during this retrieval, before prompt truncation."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    citation: str = Field(pattern=r"^\[E[1-9][0-9]*\]$")
    source_type: Literal["knowledge"] = "knowledge"
    document_id: str
    parent_id: str
    content: str = Field(min_length=1, max_length=MAX_PARENT_PREVIEW_CHARS)
    display_truncated: bool = False


CitationEvidence = Annotated[
    DatabaseCitation | KnowledgeCitation, Field(discriminator="source_type")
]
