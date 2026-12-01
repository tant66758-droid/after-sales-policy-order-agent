# Modified by tant66758-droid for the after-sales policy and order agent.
"""Environment-backed settings with no client initialization side effects."""

from __future__ import annotations

from enum import StrEnum
from ipaddress import ip_address
from pathlib import Path
from typing import Any, Literal
from urllib.parse import urlsplit

from pydantic import AliasChoices, Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_EMBEDDING_MODEL_REVISION = "7999e1d3359715c523056ef9478215996d62a620"
_RERANKER_MODEL_REVISION = "2cfc18c9415c912f9d8155881c133215df768a70"


class Environment(StrEnum):
    """Supported runtime environments."""

    DEVELOPMENT = "development"
    TEST = "test"
    PRODUCTION = "production"


class MilvusMetricType(StrEnum):
    """Metric supported by the M2B-2A dense retrieval adapter."""

    COSINE = "COSINE"


class MilvusIndexType(StrEnum):
    """Vector index supported by the M2B-2A Milvus adapter."""

    HNSW = "HNSW"
    AUTOINDEX = "AUTOINDEX"


class Settings(BaseSettings):
    """Core process settings; future integrations own their own required secrets."""

    model_config = SettingsConfigDict(
        env_prefix="DECISION_AGENT_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        hide_input_in_errors=True,
    )

    app_name: str = Field(min_length=1)
    environment: Environment = Environment.DEVELOPMENT
    deployment_mode: Literal["private", "public_demo"] = "private"
    public_demo_origin: str | None = None
    public_demo_signing_secret: SecretStr | None = None
    public_demo_cookie_ttl_seconds: int = Field(default=1800, ge=60, le=86400)
    public_demo_max_active: int = Field(default=2, ge=1, le=32)
    public_demo_requests_per_visitor: int = Field(default=10, ge=1, le=1000)
    public_demo_requests_global: int = Field(default=60, ge=1, le=10000)
    public_demo_bootstraps_global: int = Field(default=120, ge=1, le=10000)
    public_demo_window_seconds: int = Field(default=60, ge=1, le=3600)
    public_demo_max_visitors: int = Field(default=1000, ge=1, le=100000)
    public_demo_max_body_bytes: int = Field(default=65536, ge=1024, le=131072)
    public_demo_body_timeout_seconds: float = Field(default=10.0, gt=0, le=60)
    request_execution_timeout_seconds: float = Field(default=240.0, gt=0, le=240)
    required_dependencies: list[str] = Field(default_factory=list)
    milvus_uri: str = Field(default="http://localhost:19530", min_length=1)
    milvus_token: SecretStr | None = None
    milvus_database: str = Field(default="default", min_length=1)
    milvus_collection: str = Field(
        default="decision_agent_chunks", min_length=1, pattern=r"^[A-Za-z_][A-Za-z0-9_]*$"
    )
    milvus_dimension: int = Field(default=512, gt=0)
    milvus_metric_type: MilvusMetricType = MilvusMetricType.COSINE
    milvus_index_type: MilvusIndexType = MilvusIndexType.HNSW
    hnsw_m: int = Field(default=16, gt=0)
    hnsw_ef_construction: int = Field(default=200, gt=0)
    hnsw_ef_search: int = Field(default=64, gt=0)
    milvus_timeout_seconds: float = Field(default=10.0, gt=0)
    retrieval_provider: Literal["local", "dashscope"] = "local"
    dashscope_api_key: SecretStr | None = Field(
        default=None,
        validation_alias=AliasChoices(
            "DECISION_AGENT_DASHSCOPE_API_KEY", "DASHSCOPE_API_KEY", "dashscope_api_key"
        ),
    )
    dashscope_base_url: str = Field(
        default="https://dashscope.aliyuncs.com/compatible-mode/v1",
        validation_alias=AliasChoices(
            "DECISION_AGENT_DASHSCOPE_BASE_URL", "DASHSCOPE_BASE_URL", "dashscope_base_url"
        ),
    )
    dashscope_rerank_url: str = (
        "https://dashscope.aliyuncs.com/api/v1/services/rerank/text-rerank/text-rerank"
    )
    dashscope_timeout_seconds: float = Field(default=30.0, gt=0)
    embedding_model_name: str = Field(default="BAAI/bge-small-zh-v1.5", min_length=1)
    embedding_model_revision: str | None = _EMBEDDING_MODEL_REVISION
    embedding_dimension: int = Field(default=512, gt=0)
    embedding_device: str = Field(default="cpu", min_length=1)
    embedding_batch_size: int = Field(default=32, gt=0)
    embedding_normalize: bool = True
    embedding_query_instruction: str = Field(
        default="Represent this sentence for searching relevant passages: ",
        min_length=1,
    )
    embedding_cache_folder: str | None = None
    embedding_local_files_only: bool = False
    embedding_trust_remote_code: bool = False
    embedding_show_progress: bool = False
    knowledge_dataset_root: Path | None = None
    reranker_model_name: str = Field(default="BAAI/bge-reranker-base", min_length=1)
    reranker_model_revision: str | None = _RERANKER_MODEL_REVISION
    reranker_device: Literal["cpu"] = "cpu"
    reranker_batch_size: int = Field(default=8, gt=0)
    reranker_cache_folder: str | None = None
    reranker_local_files_only: bool = False
    llm_api_key: SecretStr | None = None
    llm_base_url: str | None = Field(default=None, min_length=1)
    llm_model_name: str | None = Field(default=None, min_length=1)
    llm_timeout_seconds: float = Field(default=30.0, gt=0)
    controlled_workflow_enabled: bool = False
    mcp_timeout_seconds: float = Field(default=10.0, gt=0)
    db_host: str = Field(default="127.0.0.1", min_length=1)
    db_unix_socket: str | None = None
    db_pool_size: int = Field(default=2, ge=1, le=32)
    db_pool_timeout_seconds: float = Field(default=5.0, gt=0, le=60)
    db_port: int = Field(default=3306, gt=0, le=65535)
    db_database: str = Field(default="enterprise_operations", min_length=1)
    db_readonly_username: str = Field(default="decision_agent_readonly", min_length=1)
    db_readonly_password: SecretStr | None = None
    db_connect_timeout_seconds: int = Field(default=5, gt=0)
    db_query_timeout_seconds: float = Field(default=5.0, gt=0)
    db_max_rows: int = Field(default=200, gt=0, le=10_000)
    db_max_result_cells: int = Field(default=2_000, gt=0, le=100_000)
    memory_mode: Literal["disabled", "in_memory", "redis"] = "disabled"
    memory_redis_url: SecretStr | None = None
    memory_redis_timeout_seconds: float = Field(default=5.0, gt=0)
    memory_ttl_seconds: int = Field(default=1800, gt=0)
    memory_max_turns: int = Field(default=20, gt=0)
    memory_max_sessions: int = Field(default=1000, ge=1, le=100000)
    memory_summary_enabled: bool = False
    memory_summary_trigger_tokens: int = Field(default=1_200, gt=0)
    memory_summary_retain_recent_turns: int = Field(default=2, gt=0)
    memory_summary_max_source_tokens: int = Field(default=6_000, gt=0)
    memory_summary_max_summary_tokens: int = Field(default=600, gt=0)
    memory_summary_max_source_chars: int = Field(default=8_000, gt=0)
    memory_summary_max_summary_chars: int = Field(default=2_000, gt=0)
    audit_mode: Literal["file", "stdout"] = "file"
    audit_log_path: Path | None = None
    runtime_revision: str = Field(default="local", pattern=r"^[A-Za-z0-9_.-]{1,128}$")
    release_manifest_path: Path | None = None
    release_id: str = Field(default="unversioned", pattern=r"^[A-Za-z0-9_.-]{1,128}$")
    corpus_release_id: str = Field(default="unversioned", pattern=r"^[A-Za-z0-9_.-]{1,128}$")

    @field_validator(
        "public_demo_origin",
        "public_demo_signing_secret",
        "milvus_token",
        "dashscope_api_key",
        "embedding_cache_folder",
        "reranker_cache_folder",
        "db_unix_socket",
        "knowledge_dataset_root",
        "release_manifest_path",
        "llm_api_key",
        "llm_base_url",
        "llm_model_name",
        "db_readonly_password",
        "memory_redis_url",
        "audit_log_path",
        mode="before",
    )
    @classmethod
    def empty_optional_value_to_none(cls, value: Any) -> Any:
        """Treat blank optional environment values as unset."""
        return None if value == "" else value

    @field_validator("embedding_model_revision", mode="before")
    @classmethod
    def blank_embedding_revision_uses_fixed_default(cls, value: Any) -> Any:
        """Keep an empty environment override from restoring Hugging Face's floating default."""
        return _EMBEDDING_MODEL_REVISION if value == "" else value

    @field_validator("reranker_model_revision", mode="before")
    @classmethod
    def blank_reranker_revision_uses_fixed_default(cls, value: Any) -> Any:
        """Keep an empty environment override from restoring Hugging Face's floating default."""
        return _RERANKER_MODEL_REVISION if value == "" else value

    @field_validator("embedding_trust_remote_code")
    @classmethod
    def reject_embedding_remote_code(cls, value: bool) -> bool:
        """Prevent model repositories from executing custom remote code."""
        if value:
            raise ValueError("embedding trust_remote_code must remain false")
        return value

    @field_validator("reranker_model_name")
    @classmethod
    def reject_blank_reranker_model_name(cls, value: str) -> str:
        """Reject whitespace-only model names without normalizing valid identifiers."""
        if not value.strip():
            raise ValueError("reranker model name cannot be blank")
        return value

    @field_validator("milvus_uri")
    @classmethod
    def validate_milvus_uri(cls, value: str) -> str:
        """Reject connection URLs that omit a scheme or embed credentials."""
        cls._validate_url_structure(value, field_name="milvus_uri")
        return value

    @field_validator("llm_base_url")
    @classmethod
    def validate_llm_base_url(cls, value: str | None) -> str | None:
        """Validate a configured LLM endpoint without making a request."""
        if value is not None:
            cls._validate_url_structure(value, field_name="llm_base_url")
        return value

    @field_validator("memory_redis_url")
    @classmethod
    def validate_memory_redis_url(cls, value: SecretStr | None) -> SecretStr | None:
        """Inspect the Redis secret only inside validation and never echo it."""
        if value is not None:
            cls._validate_url_structure(
                value.get_secret_value(),
                field_name="memory_redis_url",
            )
        return value

    @field_validator("db_unix_socket")
    @classmethod
    def validate_cloud_sql_socket(cls, value: str | None) -> str | None:
        if value is not None:
            import re

            if not re.fullmatch(
                r"/cloudsql/[a-z][a-z0-9-]{4,61}[a-z0-9]:[a-z][a-z0-9-]+:[a-z][a-z0-9-]*", value
            ):
                raise ValueError("database socket must identify a Cloud SQL instance")
            if len(value.encode()) > 100:
                raise ValueError("database socket exceeds the Unix socket path limit")
        return value

    @model_validator(mode="after")
    def validate_runtime_contract(self) -> Settings:
        """Fail fast on cross-field configuration contradictions only."""
        if self.retrieval_provider == "dashscope":
            if (
                self.dashscope_api_key is None
                or not self.dashscope_api_key.get_secret_value().strip()
            ):
                raise ValueError("DashScope retrieval requires dashscope_api_key")
            for endpoint in (self.dashscope_base_url, self.dashscope_rerank_url):
                self._validate_url_structure(endpoint, field_name="DashScope endpoint")
                parsed = urlsplit(endpoint)
                if parsed.scheme != "https" or parsed.query or parsed.fragment:
                    raise ValueError(
                        "DashScope endpoints must use HTTPS without a query or fragment"
                    )
        llm_values = (self.llm_api_key, self.llm_base_url, self.llm_model_name)
        if any(value is not None for value in llm_values) and not all(
            value is not None for value in llm_values
        ):
            raise ValueError("LLM configuration must provide all three fields or none")
        if self.embedding_dimension != self.milvus_dimension:
            raise ValueError("embedding and Milvus dimensions must match")
        if self.memory_mode == "redis":
            if self.memory_redis_url is None:
                raise ValueError("redis memory mode requires memory_redis_url")
        elif self.memory_redis_url is not None:
            raise ValueError("memory_redis_url is only valid in redis memory mode")
        if self.memory_summary_enabled and self.memory_mode == "disabled":
            raise ValueError("memory summary requires an enabled memory mode")
        if self.memory_summary_retain_recent_turns >= self.memory_max_turns:
            raise ValueError("summary retained turns must be less than memory_max_turns")
        if self.memory_summary_max_summary_tokens >= self.memory_summary_trigger_tokens:
            raise ValueError("summary output token budget must be less than trigger token budget")
        if self.memory_summary_max_summary_tokens >= self.memory_summary_max_source_tokens:
            raise ValueError("summary output token budget must be less than source token budget")
        if self.deployment_mode == "public_demo":
            self._validate_public_demo()
        return self

    def _validate_public_demo(self) -> None:
        """Require an explicit, non-placeholder deployment boundary before public access."""
        origin = urlsplit(self.public_demo_origin or "")
        if (
            origin.scheme != "https"
            or not origin.hostname
            or origin.username is not None
            or origin.password is not None
            or origin.path
            or origin.query
            or origin.fragment
            or origin.port == 443
            or self.public_demo_origin != f"https://{origin.netloc.lower()}"
        ):
            raise ValueError("public demo requires a canonical HTTPS origin without a path")
        secret = self.public_demo_signing_secret
        if secret is None or not 43 <= len(secret.get_secret_value()) <= 256:
            raise ValueError(
                "public demo requires a randomly generated signing secret of 43-256 characters"
            )
        secrets = (secret, self.llm_api_key, self.milvus_token, self.db_readonly_password)
        for value in secrets:
            if value is None or _is_placeholder(value.get_secret_value()):
                raise ValueError("public demo requires non-placeholder runtime secrets")
        if len(set(secret.get_secret_value())) < 8:
            raise ValueError("public demo signing secret must be randomly generated")
        if not self.controlled_workflow_enabled:
            raise ValueError("public demo requires the controlled mixed workflow")
        if self.knowledge_dataset_root is None or self.llm_model_name is None:
            raise ValueError("public demo requires corpus and model configuration")
        if _is_placeholder(self.llm_model_name):
            raise ValueError("public demo requires a non-placeholder model name")
        for value in (self.public_demo_origin, self.milvus_uri, self.llm_base_url):
            parsed = urlsplit(value or "")
            if parsed.scheme != "https" or _is_local_or_placeholder_host(parsed.hostname or ""):
                raise ValueError("public demo requires external HTTPS endpoints")
        if self.db_unix_socket is None and _is_local_or_placeholder_host(self.db_host):
            raise ValueError("public demo requires an explicit external database host")

    @staticmethod
    def _validate_url_structure(value: str, *, field_name: str) -> None:
        try:
            parsed = urlsplit(value)
            has_scheme_and_host = bool(parsed.scheme and parsed.hostname)
        except ValueError as exc:
            raise ValueError(f"{field_name} has an invalid URL structure") from exc
        if not has_scheme_and_host:
            raise ValueError(f"{field_name} must include a scheme and host")
        if parsed.username is not None or parsed.password is not None:
            raise ValueError(f"{field_name} must not embed user information")


def _is_placeholder(value: str) -> bool:
    return not value.strip() or any(
        marker in value.lower()
        for marker in (
            "change-me",
            "changeme",
            "replace-with",
            "replace-me",
            "replace_me",
            "placeholder",
            "example.invalid",
            "your-api-key",
            "your-secret",
            "test-secret",
        )
    )


def _is_local_or_placeholder_host(host: str) -> bool:
    name = host.lower().rstrip(".")
    if not name or name == "localhost" or name.endswith((".localhost", ".local", ".invalid")):
        return True
    try:
        address = ip_address(name)
    except ValueError:
        # Reject legacy numeric forms that some resolvers interpret as loopback IPv4.
        return all(part.isdecimal() for part in name.split(".")) or name.startswith("0x")
    return address.is_loopback or address.is_unspecified or address.is_link_local
