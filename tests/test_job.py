import json
from pathlib import Path

import pytest

from agentguard.job import JobConfig, JobConfigError, load_job_config

FIXTURE = Path(__file__).parent / "fixtures" / "job.yaml"
SHA = "0123456789abcdef0123456789abcdef01234567"
BASE = {"repo": "BilalAamir4/mapr-playground", "pr_number": 1, "head_sha": SHA}
INT_CAPS = [
    "max_tokens",
    "max_tool_calls",
    "max_steps",
    "max_verifier_findings",
    "max_diff_bytes",
    "max_changed_files",
]
NUM_CAPS = ["max_cost_usd", "max_wall_clock_s"]


def write_json(tmp_path: Path, data: object, name: str = "job.json") -> Path:
    path = tmp_path / name
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def fails(tmp_path: Path, data: object, *needles: str) -> None:
    path = write_json(tmp_path, data)
    with pytest.raises(JobConfigError) as info:
        load_job_config(path)
    message = str(info.value)
    assert "job.json" in message
    for needle in needles:
        assert needle in message


def test_load_yaml_fixture():
    job = load_job_config(FIXTURE)
    assert (job.owner, job.name, job.pr_number, job.head_sha) == (
        "BilalAamir4",
        "mapr-playground",
        1,
        SHA,
    )
    assert job.event == "COMMENT"
    assert job.caps.max_tokens is None


def test_load_json_with_caps(tmp_path):
    data = {**BASE, "caps": {"max_tokens": 1000, "max_cost_usd": 2.5}}
    job = load_job_config(write_json(tmp_path, data))
    assert job.caps.max_tokens == 1000
    assert job.caps.max_cost_usd == 2.5


def test_load_yml_suffix(tmp_path):
    path = tmp_path / "job.yml"
    path.write_text(FIXTURE.read_text(encoding="utf-8"), encoding="utf-8")
    assert load_job_config(path).pr_number == 1


@pytest.mark.parametrize("repo", ["-bad/name", "bad_owner/name", "noslash", "a/b/c", "o/"])
def test_bad_repo(tmp_path, repo):
    fails(tmp_path, {**BASE, "repo": repo}, "repo")


@pytest.mark.parametrize("repo", ["owner/..", "owner/."])
def test_dot_repo_name(tmp_path, repo):
    fails(tmp_path, {**BASE, "repo": repo}, "repo")


def test_repo_trailing_newline(tmp_path):
    fails(tmp_path, {**BASE, "repo": "owner/name\n"}, "repo")


@pytest.mark.parametrize("pr", [0, -1, True, "1", 1.0])
def test_bad_pr_number(tmp_path, pr):
    fails(tmp_path, {**BASE, "pr_number": pr}, "pr_number")


def test_pr_number_true_in_yaml(tmp_path):
    path = tmp_path / "job.yaml"
    path.write_text(f"repo: o/n\npr_number: true\nhead_sha: {SHA}\n", encoding="utf-8")
    with pytest.raises(JobConfigError, match="pr_number"):
        load_job_config(path)


def test_short_sha(tmp_path):
    fails(tmp_path, {**BASE, "head_sha": SHA[:39]}, "head_sha")


def test_uppercase_sha(tmp_path):
    fails(tmp_path, {**BASE, "head_sha": SHA.upper()}, "head_sha")


def test_sha_trailing_newline(tmp_path):
    fails(tmp_path, {**BASE, "head_sha": SHA + "\n"}, "head_sha")


def test_event_approve(tmp_path):
    fails(tmp_path, {**BASE, "event": "APPROVE"}, "event")


def test_unknown_top_level_key(tmp_path):
    fails(tmp_path, {**BASE, "extra": 1}, "extra")


def test_unknown_caps_key(tmp_path):
    fails(tmp_path, {**BASE, "caps": {"max_everything": 1}}, "max_everything")


@pytest.mark.parametrize("cap", INT_CAPS + NUM_CAPS)
@pytest.mark.parametrize("value", [0, -1])
def test_cap_not_positive(tmp_path, cap, value):
    fails(tmp_path, {**BASE, "caps": {cap: value}}, cap)


@pytest.mark.parametrize("cap", INT_CAPS)
@pytest.mark.parametrize("value", [True, "5", 2.5])
def test_int_cap_rejects_bool_str_float(tmp_path, cap, value):
    fails(tmp_path, {**BASE, "caps": {cap: value}}, cap)


def test_max_tokens_true_rejected(tmp_path):
    fails(tmp_path, {**BASE, "caps": {"max_tokens": True}}, "max_tokens")


@pytest.mark.parametrize("cap", NUM_CAPS)
@pytest.mark.parametrize("value", [5, 2.5])
def test_num_cap_accepts_int_and_float(tmp_path, cap, value):
    job = load_job_config(write_json(tmp_path, {**BASE, "caps": {cap: value}}))
    assert getattr(job.caps, cap) == value


@pytest.mark.parametrize("cap", NUM_CAPS)
@pytest.mark.parametrize("value", [0, -1, 0.0, True, "5"])
def test_num_cap_rejects(tmp_path, cap, value):
    fails(tmp_path, {**BASE, "caps": {cap: value}}, cap)


def test_unsupported_suffix(tmp_path):
    path = tmp_path / "job.toml"
    path.write_text("x = 1", encoding="utf-8")
    with pytest.raises(JobConfigError, match="job.toml"):
        load_job_config(path)


def test_non_mapping(tmp_path):
    fails(tmp_path, [1, 2], "mapping")


def test_parse_error(tmp_path):
    path = tmp_path / "job.json"
    path.write_text("{not json", encoding="utf-8")
    with pytest.raises(JobConfigError, match="parse error"):
        load_job_config(path)


def test_missing_file(tmp_path):
    with pytest.raises(JobConfigError, match="nope.yaml"):
        load_job_config(tmp_path / "nope.yaml")


def test_every_failing_field_named(tmp_path):
    fails(
        tmp_path, {"repo": "bad", "pr_number": 0, "head_sha": "x"}, "repo", "pr_number", "head_sha"
    )


def test_job_is_immutable():
    job = load_job_config(FIXTURE)
    with pytest.raises(Exception):  # noqa: B017 - pydantic ValidationError
        job.pr_number = 2
    with pytest.raises(Exception):  # noqa: B017
        job.caps.max_tokens = 5
    assert isinstance(job, JobConfig)
