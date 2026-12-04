import json
import os
import sys
from datetime import date

import httpx
from pydantic import ValidationError

from tea_explorers_club.checks import check_issue_text
from tea_explorers_club.dates import next_send
from tea_explorers_club.issue import Issue
from tea_explorers_club.plan import build_plan, check_plan, read_plan, write_plan
from tea_explorers_club.sending import send_one, send_plan, send_practice
from tea_explorers_club.subscribers import (
    Subscriber,
    add_subscriber,
    count_by_group,
    count_consent,
    count_subscribers,
    import_signups,
    load_subscribers,
    subscribers_joined_since,
    subscribers_joined_since_days,
)


def send_dry_run(
    issue_path: str, run_date: date, out_path: str = "outbox/plan.json"
) -> int:
    try:
        issue = Issue.from_file(issue_path)
    except FileNotFoundError:
        print(f"file not found: {issue_path}")
        return 2
    problems = check_issue_text(issue.text)
    if problems:
        for problem in problems:
            print(problem)
        return 1
    plan = build_plan(issue, load_subscribers(), run_date)
    write_plan(plan, out_path)
    print(f"wrote {out_path} with {len(plan.entries)} entries")
    return 0


def send_from_plan(
    plan_path: str = "outbox/plan.json",
    latency: float | None = None,
    limit: int = 1,
) -> int:
    try:
        plan = read_plan(plan_path)
    except FileNotFoundError:
        print(f"file not found: {plan_path}")
        return 2
    except (json.JSONDecodeError, ValidationError):
        print(f"not a valid plan: {plan_path}")
        return 2
    problems = check_plan(plan)
    if problems:
        for problem in problems:
            print(problem)
        return 1
    if latency is None:
        print("OK")
        return 0
    address = os.environ.get("RESEND_API_URL", "http://localhost:4000")
    key = os.environ.get("RESEND_API_KEY", "re_practice")
    with httpx.Client(timeout=10.0) as client:
        try:
            report = send_plan(plan, address, key, client, latency=latency, limit=limit)
        except httpx.ConnectError:
            print(
                "the practice server is not running; start it with "
                "npx emulate@0.12.3 start --service resend"
            )
            return 2
        except ValueError as error:
            print(error)
            return 1
    print(f"sent {len(report.results)} entries in {report.total_seconds:g}s")
    return 0


def send_one_command(issue_path: str, to: str) -> int:
    try:
        issue = Issue.from_file(issue_path)
    except FileNotFoundError:
        print(f"file not found: {issue_path}")
        return 2
    address = os.environ.get("RESEND_API_URL", "http://localhost:4000")
    key = os.environ.get("RESEND_API_KEY", "re_practice")
    with httpx.Client(timeout=10.0) as client:
        try:
            result = send_one(issue, to, address, key, client)
        except httpx.ConnectError:
            print(
                "the practice server is not running; start it with "
                "npx emulate@0.12.3 start --service resend"
            )
            return 2
        except ValueError as error:
            print(error)
            return 1
    print(f"status {result.status_code}, id {result.id}")
    print(f"email status {result.status}")
    return 0


def main() -> None:
    run_date = date.today().isoformat()
    if "--run-date" in sys.argv:
        index = sys.argv.index("--run-date")
        run_date = sys.argv[index + 1]

    if "subscribers" in sys.argv:
        subscribers = load_subscribers()
        if "--since-days" in sys.argv:
            index = sys.argv.index("--since-days")
            days = int(sys.argv[index + 1])
            joined = subscribers_joined_since_days(
                subscribers, days, date.fromisoformat(run_date)
            )
            print(len(joined))
            return
        if "--since" in sys.argv:
            index = sys.argv.index("--since")
            since_date = sys.argv[index + 1]
            joined = subscribers_joined_since(subscribers, since_date, run_date)
            print(len(joined))
            return
        print("total", count_subscribers(subscribers))
        print("consent", count_consent(subscribers))
        for group in ("tea-curious", "gift-buyers", "daily-drinkers"):
            print(group, count_by_group(subscribers, group))
        return

    if "next-send" in sys.argv:
        print(next_send(run_date))
        return

    if "check" in sys.argv:
        index = sys.argv.index("check")
        issue_path = sys.argv[index + 1]
        strict = "--strict" in sys.argv
        try:
            issue = Issue.from_file(issue_path)
        except FileNotFoundError:
            print(f"file not found: {issue_path}")
            raise SystemExit(2)
        problems = check_issue_text(issue.text, strict)
        if problems:
            for problem in problems:
                print(problem)
            raise SystemExit(1)
        print("OK")
        return

    if "import" in sys.argv:
        index = sys.argv.index("import")
        file_path = sys.argv[index + 1]
        import_run_date = None
        if "--run-date" in sys.argv:
            run_date_index = sys.argv.index("--run-date")
            import_run_date = sys.argv[run_date_index + 1]
        strict = "--strict" in sys.argv
        try:
            lines = import_signups(file_path, import_run_date, strict)
        except FileNotFoundError:
            print(f"file not found: {file_path}")
            raise SystemExit(2)
        for line in lines:
            print(line)
        if any(line.startswith("row ") or line.startswith("Error:") for line in lines):
            raise SystemExit(1)
        return

    if "send-one" in sys.argv:
        index = sys.argv.index("send-one")
        if len(sys.argv) <= index + 1 or sys.argv[index + 1].startswith("--"):
            print("send-one needs an issue file")
            raise SystemExit(1)
        if "--to" not in sys.argv:
            print("send-one needs --to <address>")
            raise SystemExit(1)
        to = sys.argv[sys.argv.index("--to") + 1]
        code = send_one_command(sys.argv[index + 1], to)
        if code != 0:
            raise SystemExit(code)
        return

    if "send" in sys.argv:
        if "--from-plan" in sys.argv:
            latency = None
            if "--latency" in sys.argv:
                latency = float(sys.argv[sys.argv.index("--latency") + 1])
            limit = 1
            if "--limit" in sys.argv:
                limit = int(sys.argv[sys.argv.index("--limit") + 1])
            code = send_from_plan(latency=latency, limit=limit)
            if code != 0:
                raise SystemExit(code)
            return
        index = sys.argv.index("send")
        issue_path = sys.argv[index + 1]
        if "--dry-run" not in sys.argv:
            print("sending is not built yet; use --dry-run")
            raise SystemExit(2)
        code = send_dry_run(issue_path, date.fromisoformat(run_date))
        if code != 0:
            raise SystemExit(code)
        return

    subscribers: list[Subscriber] = []
    add_subscriber(
        subscribers,
        Subscriber(
            first_name="Reader",
            last_name="Example",
            email="reader@example.com",
            group="tea-curious",
            joined_on=date.fromisoformat("2026-11-20"),
            consent="yes",
        ),
    )
    add_subscriber(
        subscribers,
        Subscriber(
            first_name="Gift",
            last_name="Buyer",
            email="giftbuyer@example.com",
            group="gift-buyers",
            joined_on=date.fromisoformat("2026-11-20"),
            consent="yes",
        ),
    )
    issue = Issue.from_text(
        "Subject: Welcome to Tea Explorers Club\n"
        "Preview: Your first cup starts here.\n\n"
        "Hi {{first_name}},\n\n"
        "Your first cup starts here.\n\n"
        "You're getting this because you signed up.\n"
        "Unsubscribe: {{unsubscribe_url}}\n"
    )
    for message in send_practice(issue, subscribers):
        print(message)
