"""The trusted job config.

Trust rule: the job config is built by the reviewer's CLI from its own arguments and GitHub's PR
metadata. It is never built from model output or environment variables, and nothing may mutate it
after load (the models are frozen).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Annotated, Literal

import yaml
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictFloat,
    StrictInt,
    ValidationError,
    field_validator,
)

PosInt = Annotated[StrictInt, Field(gt=0)]
PosNumber = Annotated[StrictInt, Field(gt=0)] | Annotated[StrictFloat, Field(gt=0)]


class JobConfigError(Exception):
    """The job config file could not be loaded or failed validation."""


class Caps(BaseModel):
    """Per-review caps. None means not enforced yet (M10 sets the numbers)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    max_tokens: PosInt | None = None
    max_cost_usd: PosNumber | None = None
    max_tool_calls: PosInt | None = None
    max_steps: PosInt | None = None
    max_verifier_findings: PosInt | None = None
    max_wall_clock_s: PosNumber | None = None
    max_diff_bytes: PosInt | None = None
    max_changed_files: PosInt | None = None


class JobConfig(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    repo: str = Field(pattern=r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})/[A-Za-z0-9._-]{1,100}$")
    pr_number: Annotated[StrictInt, Field(ge=1)]
    head_sha: str = Field(pattern=r"^[0-9a-f]{40}$")
    event: Literal["COMMENT"] = "COMMENT"
    caps: Caps = Field(default_factory=Caps)

    @field_validator("repo")
    @classmethod
    def _name_not_dots(cls, value: str) -> str:
        if value.partition("/")[2] in (".", ".."):
            raise ValueError("repo name must not be '.' or '..'")
        return value

    @property
    def owner(self) -> str:
        return self.repo.partition("/")[0]

    @property
    def name(self) -> str:
        return self.repo.partition("/")[2]


def load_job_config(path: Path) -> JobConfig:
    """Load and validate a job config from a .yaml, .yml or .json file."""
    suffix = path.suffix.lower()
    if suffix not in (".yaml", ".yml", ".json"):
        raise JobConfigError(f"{path}: unsupported file type {suffix!r} (use .yaml, .yml or .json)")
    try:
        text = path.read_bytes().decode("utf-8")
        data = json.loads(text) if suffix == ".json" else yaml.safe_load(text)
    except OSError as exc:
        raise JobConfigError(f"{path}: cannot read file: {exc.strerror or exc}") from exc
    except UnicodeDecodeError as exc:
        raise JobConfigError(f"{path}: not valid UTF-8: {exc}") from exc
    except (yaml.YAMLError, json.JSONDecodeError) as exc:
        raise JobConfigError(f"{path}: parse error: {exc}") from exc
    if not isinstance(data, dict):
        raise JobConfigError(f"{path}: top level must be a mapping")
    try:
        return JobConfig.model_validate(data)
    except ValidationError as exc:
        problems = "; ".join(
            f"{'.'.join(str(p) for p in err['loc']) or '<root>'}: {err['msg']}"
            for err in exc.errors()
        )
        raise JobConfigError(f"{path}: invalid job config: {problems}") from exc
