import json
import os

from datetime import date

from pydantic import BaseModel

from tea_explorers_club.checks import MAX_SUBJECT_LENGTH
from tea_explorers_club.issue import Issue
from tea_explorers_club.subscribers import Subscriber

COMPANY_ADDRESS = "12 Leaf Lane, Portland, OR 97201"
UNSUBSCRIBE_URL = "https://kettlebird.example/unsubscribe"


class PlanEntry(BaseModel):
    to: str
    subject: str
    text: str


class Plan(BaseModel):
    run_date: date
    entries: list[PlanEntry]


def fill_text(issue: Issue, subscriber: Subscriber) -> str:
    text = issue.body.replace("{{first_name}}", subscriber.first_name)
    text = text.replace("{{company_address}}", COMPANY_ADDRESS)
    return text.replace("{{unsubscribe_url}}", UNSUBSCRIBE_URL)


def build_plan(issue: Issue, subscribers: list[Subscriber], run_date: date) -> Plan:
    entries: list[PlanEntry] = []
    for subscriber in subscribers:
        entries.append(
            PlanEntry(
                to=str(subscriber.email),
                subject=issue.subject,
                text=fill_text(issue, subscriber),
            )
        )
    return Plan(run_date=run_date, entries=entries)


def read_plan(path: str) -> Plan:
    with open(path, encoding="utf-8") as file:
        data = json.load(file)
    return Plan.model_validate(data)


def check_plan(plan: Plan) -> list[str]:
    problems: list[str] = []
    for index, entry in enumerate(plan.entries, start=1):
        if len(entry.subject) > MAX_SUBJECT_LENGTH:
            problems.append(
                f"entry {index}, subject: subject is too long (more than {MAX_SUBJECT_LENGTH} characters)"
            )
    return problems


def write_plan(plan: Plan, path: str) -> None:
    folder = os.path.dirname(path)
    if folder != "":
        os.makedirs(folder, exist_ok=True)
    entries: list[dict[str, str]] = []
    for entry in plan.entries:
        entries.append({"to": entry.to, "subject": entry.subject, "text": entry.text})
    data: dict[str, object] = {
        "run_date": plan.run_date.isoformat(),
        "entries": entries,
    }
    with open(path, "w", encoding="utf-8") as file:
        file.write(json.dumps(data, indent=2) + "\n")
