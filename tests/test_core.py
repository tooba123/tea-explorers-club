import os
import subprocess

from datetime import date

from tea_explorers_club.checks import (
    check_footer,
    check_greeting,
    check_issue,
    check_issue_text,
    check_main_link,
    check_preview,
    check_subject,
)
from pydantic import ValidationError

from tea_explorers_club.issue import Issue
from tea_explorers_club.dates import next_send
from tea_explorers_club.sending import send_practice
from tea_explorers_club.subscribers import (
    Subscriber,
    add_subscriber,
    count_by_group,
    count_consent,
    count_subscribers,
    is_allowed_email,
    load_subscribers,
    subscribers_joined_since_days,
)


def test_allows_example_and_resend_addresses():
    assert is_allowed_email("reader@example.com")
    assert is_allowed_email("practice@resend.dev")
    assert not is_allowed_email("real@person.com")


def test_rejects_real_address():
    subscribers: list[Subscriber] = []
    try:
        add_subscriber(
            subscribers,
            Subscriber(
                first_name="Real",
                last_name="Person",
                email="real@person.com",
                group="tea-curious",
                joined_on=date.fromisoformat("2026-11-20"),
                consent="yes",
            ),
        )
    except (ValueError, ValidationError):
        pass
    else:
        assert False
    assert subscribers == []


def test_check_issue_requires_title_and_body():
    assert check_issue({"title": "Welcome", "body": "Hello"})
    assert not check_issue({"title": "Welcome"})
    assert not check_issue({"body": "Hello"})
    assert not check_issue({"title": "", "body": "Hello"})


def test_send_practice_builds_messages():
    subscribers = ["reader@example.com", "practice@resend.dev"]
    messages = send_practice({"title": "Hello", "body": "Body"}, subscribers)
    assert len(messages) == 2
    assert "reader@example.com" in messages[0]
    assert "practice@resend.dev" in messages[1]


def test_total_subscriber_count_is_24():
    assert count_subscribers(load_subscribers()) == 24


def test_group_counts_are_eight_each():
    subscribers = load_subscribers()
    assert count_by_group(subscribers, "tea-curious") == 8
    assert count_by_group(subscribers, "gift-buyers") == 8
    assert count_by_group(subscribers, "daily-drinkers") == 8


def test_total_consent_count_is_24():
    assert count_consent(load_subscribers()) == 24


def test_consent_count_is_one():
    subscriber = Subscriber(
        first_name="Ayesha",
        last_name="Khan",
        email="ayesha.khan@example.com",
        group="tea-curious",
        joined_on=date.fromisoformat("2026-09-14"),
        consent="waitlist form",
    )
    assert count_consent([subscriber]) == 1


def test_subscribers_joined_in_last_30_days_include_edge():
    subscribers = load_subscribers()
    joined = subscribers_joined_since_days(subscribers, 30, date.fromisoformat("2026-11-20"))
    assert len(joined) == 7
    joined_dates = [subscriber.joined_on for subscriber in joined]
    assert date.fromisoformat("2026-10-21") in joined_dates


def test_subscribers_joined_since_days_with_text_run_date():
    subscribers = load_subscribers()
    joined = subscribers_joined_since_days(subscribers, 30, date.fromisoformat("2026-11-20"))
    assert len(joined) == 7


def test_next_send_is_first_monday_of_next_month():
    assert next_send("2026-11-20") == "2026-12-07"
    assert next_send("2026-12-07") == "2027-01-04"


def test_subscribers_since_counts_joined_in_range():
    result = subprocess.run(
        [
            "uv",
            "run",
            "tea-explorers-club",
            "subscribers",
            "--since",
            "2026-10-01",
            "--run-date",
            "2026-11-20",
        ],
        capture_output=True,
        text=True,
    )

    assert result.stdout.strip() == "12"


def test_check_subject_length_excludes_label_and_space():
    issue_text = "Subject: " + ("A" * 50) + "\n"
    assert check_subject(issue_text) == []


def test_check_preview_valid():
    issue_text = "Preview: A short look at this week's newsletter.\n"
    assert check_preview(issue_text) == []


def test_check_preview_too_long():
    issue_text = "Preview: " + ("A" * 91) + "\n"
    assert check_preview(issue_text) == ["line 1, preview: preview is too long (more than 90 characters)"]


def test_check_greeting_present():
    issue_text = "Hi {{first_name}},\n"
    assert check_greeting(issue_text) == []


def test_check_greeting_missing():
    issue_text = "Hi there,\n"
    assert check_greeting(issue_text) == ["line 1, greeting: greeting is missing {{first_name}}"]


def test_check_main_link_one():
    issue_text = "[Read more](https://example.com/newsletter)\n"
    assert check_main_link(issue_text) == []


def test_check_main_link_two():
    issue_text = (
        "[Read more](https://example.com/newsletter)\n"
        "[Visit site](https://example.com/site)\n"
    )
    assert check_main_link(issue_text) == ["line 2, main_link: there must be exactly one main link"]


def test_check_footer_valid():
    issue_text = (
        "Subject: Hello\n"
        "Preview: A short look at this week's newsletter.\n\n"
        "Hi {{first_name}},\n\n"
        "[Read more](https://example.com/newsletter)\n\n"
        "Thanks,\n"
        "Team\n\n"
        "You're getting this because you signed up.\n"
        "Unsubscribe: {{unsubscribe_url}}\n"
    )
    assert check_footer(issue_text) == []


def test_check_issue_text_two_problems():
    issue_text = (
        "Subject: Hello\n"
        "Preview: A short look at this week's newsletter.\n\n"
        "Hi there,\n\n"
        "[Read more](https://example.com/newsletter)\n\n"
        "Thanks,\n"
        "Team\n"
    )
    assert check_issue_text(issue_text) == [
        "line 1, greeting: greeting is missing {{first_name}}",
        "line 9, footer: footer is missing",
    ]


def test_check_command_ok(tmp_path):
    issue_file = tmp_path / "issue.md"
    issue_file.write_text(
        "Subject: Hello\n"
        "Preview: A short look at this week's newsletter.\n\n"
        "Hi {{first_name}},\n\n"
        "[Read more](https://example.com/newsletter)\n\n"
        "Thanks,\n"
        "Team\n\n"
        "You're getting this because you signed up.\n"
        "Unsubscribe: {{unsubscribe_url}}\n",
        encoding="utf-8",
    )

    result = subprocess.run(
        ["uv", "run", "tea-explorers-club", "check", str(issue_file)],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    assert result.stdout.strip() == "OK"


def test_check_command_prints_problems_and_exits_1(tmp_path):
    issue_file = tmp_path / "issue.md"
    issue_file.write_text(
        "Subject: Hello\n"
        "Preview: A short look at this week's newsletter.\n\n"
        "Hi there,\n\n"
        "[Read more](https://example.com/newsletter)\n\n"
        "Thanks,\n"
        "Team\n",
        encoding="utf-8",
    )

    result = subprocess.run(
        ["uv", "run", "tea-explorers-club", "check", str(issue_file)],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 1
    assert result.stdout.splitlines() == [
        "line 1, greeting: greeting is missing {{first_name}}",
        "line 9, footer: footer is missing",
    ]


def test_check_command_strict_stops_at_first_problem(tmp_path):
    issue_file = tmp_path / "issue.md"
    issue_file.write_text(
        "Subject: Hello\n"
        "Preview: A short look at this week's newsletter.\n\n"
        "Hi there,\n\n"
        "[Read more](https://example.com/newsletter)\n\n"
        "Thanks,\n"
        "Team\n",
        encoding="utf-8",
    )

    result = subprocess.run(
        ["uv", "run", "tea-explorers-club", "check", str(issue_file), "--strict"],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 1
    assert result.stdout.splitlines() == [
        "line 1, greeting: greeting is missing {{first_name}}",
    ]


def test_check_missing_file_reports_clear_error():
    env = dict(os.environ)
    env.pop("VIRTUAL_ENV", None)
    result = subprocess.run(
        ["uv", "run", "tea-explorers-club", "check", "does-not-exist.md"],
        capture_output=True,
        text=True,
        env=env,
    )

    assert result.returncode == 2
    assert result.stdout == "file not found: does-not-exist.md\n"
    assert result.stderr == ""


def test_subscriber_full_name():
    subscriber = Subscriber(
        first_name="Ayesha",
        last_name="Khan",
        email="ayesha.khan@example.com",
        group="tea-curious",
        joined_on=date.fromisoformat("2026-09-14"),
        consent="waitlist form",
    )
    assert subscriber.full_name == "Ayesha Khan"


def test_issue_01_has_one_link():
    issue = Issue.from_file("issues/issue-01.md")
    assert issue.links == ["https://kettlebird.example/steep-club"]


def test_personalize_replaces_first_name_only():
    issue = Issue.from_file("issues/issue-01.md")
    personalized = issue.personalize("Ayesha")
    assert "Hi Ayesha," in personalized
    assert "{{unsubscribe_url}}" in personalized


def test_import_new_signups_reports_accepted_and_rejected():
    result = subprocess.run(
        [
            "uv",
            "run",
            "tea-explorers-club",
            "import",
            "data/new-signups.csv",
            "--run-date",
            "2026-11-20",
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 1
    assert result.stdout.splitlines() == [
        "accepted: Maria Lopez",
        "row 2, email: value is not a valid email address",
        "row 3, consent: consent must not be empty",
        "row 4, group: Input should be 'tea-curious', 'gift-buyers' or 'daily-drinkers'",
        "row 5, joined_on: invalid date '21/10/2026'",
        "row 6, email: email must be at @example.com or @resend.dev",
        "row 7, joined_on: joined_on must not be after run date 2026-11-20",
        "accepted: Ines Costa",
    ]


def test_import_new_signups_strict_stops_at_first_problem():
    result = subprocess.run(
        [
            "uv",
            "run",
            "tea-explorers-club",
            "import",
            "data/new-signups.csv",
            "--run-date",
            "2026-11-20",
            "--strict",
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 1
    assert result.stdout.splitlines() == [
        "accepted: Maria Lopez",
        "row 2, email: value is not a valid email address",
    ]


def test_import_missing_file_reports_clear_error():
    env = dict(os.environ)
    env.pop("VIRTUAL_ENV", None)
    result = subprocess.run(
        [
            "uv",
            "run",
            "tea-explorers-club",
            "import",
            "data/does-not-exist.csv",
            "--run-date",
            "2026-11-20",
        ],
        capture_output=True,
        text=True,
        env=env,
    )

    assert result.returncode == 2
    assert result.stdout == "file not found: data/does-not-exist.csv\n"
    assert result.stderr == ""
