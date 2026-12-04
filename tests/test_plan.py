import json
import os
import subprocess

from datetime import date

from tea_explorers_club import send_dry_run, send_from_plan
from tea_explorers_club.issue import Issue
from tea_explorers_club.plan import build_plan, check_plan, read_plan, write_plan
from tea_explorers_club.subscribers import load_subscribers

RUN_DATE = date.fromisoformat("2026-12-07")

BAD_ISSUE_TEXT = (
    "Subject: Hello\n"
    "Preview: A short look at this week's newsletter.\n\n"
    "Hi there,\n\n"
    "[Read more](https://example.com/newsletter)\n\n"
    "Thanks,\n"
    "Team\n"
)


def write_plan_file(tmp_path):
    plan = build_plan(
        Issue.from_file("issues/issue-01.md"),
        load_subscribers(),
        RUN_DATE,
    )
    path = tmp_path / "plan.json"
    write_plan(plan, str(path))
    return path


def write_and_read(tmp_path):
    path = write_plan_file(tmp_path)
    return json.loads(path.read_text(encoding="utf-8"))


def test_plan_has_one_entry_per_subscriber(tmp_path):
    data = write_and_read(tmp_path)
    assert len(data["entries"]) == 24


def test_plan_run_date_is_text_in_the_file(tmp_path):
    data = write_and_read(tmp_path)
    assert data["run_date"] == "2026-12-07"


def test_plan_entry_has_three_fields(tmp_path):
    data = write_and_read(tmp_path)
    for entry in data["entries"]:
        assert len(entry) == 3
        assert "to" in entry
        assert "subject" in entry
        assert "text" in entry


def test_plan_first_entry_is_for_ayesha(tmp_path):
    data = write_and_read(tmp_path)
    first = data["entries"][0]
    assert first["to"] == "ayesha.khan@example.com"
    assert first["subject"] == "The Steep Club opens Monday"
    assert first["text"].startswith("Hi Ayesha,")


def test_plan_fills_the_company_address(tmp_path):
    data = write_and_read(tmp_path)
    for entry in data["entries"]:
        assert "12 Leaf Lane, Portland, OR 97201" in entry["text"]


def test_plan_fills_the_unsubscribe_link(tmp_path):
    data = write_and_read(tmp_path)
    for entry in data["entries"]:
        assert "https://kettlebird.example/unsubscribe" in entry["text"]


def test_plan_leaves_no_placeholder(tmp_path):
    data = write_and_read(tmp_path)
    for entry in data["entries"]:
        assert "{{" not in entry["text"]


def test_plan_text_is_the_body_only(tmp_path):
    data = write_and_read(tmp_path)
    for entry in data["entries"]:
        assert "Subject: The Steep Club opens Monday" not in entry["text"]
        assert "Preview:" not in entry["text"]


def test_dry_run_returns_0_and_writes_the_plan(tmp_path):
    out_path = tmp_path / "plan.json"
    code = send_dry_run("issues/issue-01.md", RUN_DATE, str(out_path))
    assert code == 0
    assert out_path.exists()


def test_dry_run_writes_nothing_when_the_issue_fails(tmp_path):
    issue_file = tmp_path / "issue.md"
    issue_file.write_text(BAD_ISSUE_TEXT, encoding="utf-8")
    out_path = tmp_path / "plan.json"
    code = send_dry_run(str(issue_file), RUN_DATE, str(out_path))
    assert code == 1
    assert not out_path.exists()


def test_dry_run_returns_2_when_the_issue_file_is_missing(tmp_path):
    code = send_dry_run("does-not-exist.md", RUN_DATE, str(tmp_path / "plan.json"))
    assert code == 2


def test_send_dry_run_command_exits_1_for_a_bad_issue(tmp_path):
    issue_file = tmp_path / "issue.md"
    issue_file.write_text(BAD_ISSUE_TEXT, encoding="utf-8")
    result = subprocess.run(
        [
            "uv",
            "run",
            "tea-explorers-club",
            "send",
            str(issue_file),
            "--dry-run",
            "--run-date",
            "2026-12-07",
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 1
    assert result.stdout.splitlines() == [
        "line 1, greeting: greeting is missing {{first_name}}",
        "line 9, footer: footer is missing",
    ]


def test_send_without_dry_run_refuses():
    result = subprocess.run(
        [
            "uv",
            "run",
            "tea-explorers-club",
            "send",
            "issues/issue-01.md",
            "--run-date",
            "2026-12-07",
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 2


def test_send_dry_run_command_exits_2_for_a_missing_file():
    env = dict(os.environ)
    env.pop("VIRTUAL_ENV", None)
    result = subprocess.run(
        [
            "uv",
            "run",
            "tea-explorers-club",
            "send",
            "does-not-exist.md",
            "--dry-run",
            "--run-date",
            "2026-12-07",
        ],
        capture_output=True,
        text=True,
        env=env,
    )
    assert result.returncode == 2
    assert result.stdout == "file not found: does-not-exist.md\n"
    assert result.stderr == ""


def write_plan_with_long_subject(tmp_path):
    path = write_plan_file(tmp_path)
    data = json.loads(path.read_text(encoding="utf-8"))
    data["entries"][0]["subject"] = "A" * 60
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_read_plan_turns_the_text_back_into_a_date(tmp_path):
    write_plan_file(tmp_path)
    plan = read_plan(str(tmp_path / "plan.json"))
    assert plan.run_date == date.fromisoformat("2026-12-07")


def test_from_plan_is_ok_for_the_written_plan(tmp_path):
    write_plan_file(tmp_path)
    assert send_from_plan(str(tmp_path / "plan.json")) == 0


def test_check_plan_catches_a_60_character_subject(tmp_path):
    plan = read_plan(str(write_plan_with_long_subject(tmp_path)))
    assert check_plan(plan) == [
        "entry 1, subject: subject is too long (more than 50 characters)"
    ]


def test_from_plan_returns_1_for_a_60_character_subject(tmp_path):
    assert send_from_plan(str(write_plan_with_long_subject(tmp_path))) == 1


def test_from_plan_returns_2_when_the_plan_file_is_missing(tmp_path):
    assert send_from_plan(str(tmp_path / "plan.json")) == 2


def test_from_plan_returns_2_when_the_plan_is_not_json(tmp_path):
    path = tmp_path / "plan.json"
    path.write_text("{ not json", encoding="utf-8")
    assert send_from_plan(str(path)) == 2


def test_from_plan_command_reads_the_plan_it_wrote():
    subprocess.run(
        [
            "uv",
            "run",
            "tea-explorers-club",
            "send",
            "issues/issue-01.md",
            "--dry-run",
            "--run-date",
            "2026-12-07",
        ],
        capture_output=True,
        text=True,
    )
    result = subprocess.run(
        ["uv", "run", "tea-explorers-club", "send", "--from-plan"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert result.stdout.strip() == "OK"
