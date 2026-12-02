import csv
from datetime import date, timedelta
from typing import Literal

from pydantic import BaseModel, EmailStr, ValidationError, field_validator

ALLOWED_DOMAINS = ("@example.com", "@resend.dev")
DATA_FILE = "data/subscribers.csv"


class Subscriber(BaseModel):
    first_name: str
    last_name: str
    email: EmailStr
    group: Literal["tea-curious", "gift-buyers", "daily-drinkers"]
    joined_on: date
    consent: str

    @field_validator("email")
    @classmethod
    def email_must_be_allowed_domain(cls, value: EmailStr) -> EmailStr:
        if not is_allowed_email(str(value)):
            raise ValueError("email must be at @example.com or @resend.dev")
        return value

    @field_validator("consent")
    @classmethod
    def consent_not_empty(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("consent must not be empty")
        return value

    @property
    def full_name(self) -> str:
        return self.first_name + " " + self.last_name


def is_allowed_email(email: str) -> bool:
    for domain in ALLOWED_DOMAINS:
        if email.endswith(domain):
            return True
    return False


def add_subscriber(subscribers: list[Subscriber], subscriber: Subscriber) -> list[Subscriber]:
    if not is_allowed_email(subscriber.email):
        raise ValueError("Only @example.com and @resend.dev addresses are allowed.")
    subscribers.append(subscriber)
    return subscribers


def load_subscribers(path: str = DATA_FILE) -> list[Subscriber]:
    subscribers: list[Subscriber] = []
    with open(path, newline="") as file:
        reader = csv.DictReader(file)
        for row in reader:
            subscribers.append(Subscriber.model_validate(row))
    return subscribers


def count_subscribers(subscribers: list[Subscriber]) -> int:
    return len(subscribers)


def count_by_group(subscribers: list[Subscriber], group: str) -> int:
    return sum(1 for subscriber in subscribers if subscriber.group == group)


def count_consent(subscribers: list[Subscriber]) -> int:
    return sum(
        1
        for subscriber in subscribers
        if subscriber.consent.lower() != "waitlist form" and subscriber.consent
    )


def subscribers_joined_since_days(
    subscribers: list[Subscriber], days: int, run_date: date
) -> list[Subscriber]:
    start_day = run_date - timedelta(days=days)
    joined: list[Subscriber] = []
    for subscriber in subscribers:
        joined_on = subscriber.joined_on
        if joined_on >= start_day and joined_on <= run_date:
            joined.append(subscriber)
    return joined


def subscribers_joined_since(
    subscribers: list[Subscriber], since_date: str, run_date: str
) -> list[Subscriber]:
    run_day = date.fromisoformat(run_date)
    start_day = date.fromisoformat(since_date)
    joined: list[Subscriber] = []
    for subscriber in subscribers:
        joined_on = subscriber.joined_on
        if joined_on >= start_day and joined_on <= run_day:
            joined.append(subscriber)
    return joined


def _format_import_error(
    row_number: int, field: str, item: dict[str, object], row: dict[str, str | None]
) -> str:
    msg = str(item.get("msg", "invalid value"))
    err_type = str(item.get("type", ""))
    if err_type.startswith("date"):
        raw = row.get(field, "")
        return f"row {row_number}, {field}: invalid date '{raw}'"
    if msg.startswith("Value error, "):
        msg = msg.removeprefix("Value error, ")
    if field == "email" and msg.startswith("value is not a valid email address:"):
        msg = "value is not a valid email address"
    return f"row {row_number}, {field}: {msg}"


def import_signups(path: str, run_date: str | None = None, strict: bool = False) -> list[str]:
    lines: list[str] = []
    run_day = date.fromisoformat(run_date) if run_date is not None else None
    with open(path, newline="") as file:
        reader = csv.DictReader(file)
        for row_number, row in enumerate(reader, start=1):
            name = f"{row.get('first_name', '')} {row.get('last_name', '')}".strip()
            try:
                subscriber = Subscriber.model_validate(row)
                if run_day is not None and subscriber.joined_on > run_day:
                    lines.append(
                        f"row {row_number}, joined_on: joined_on must not be after run date {run_date}"
                    )
                    if strict:
                        return lines
                else:
                    lines.append(f"accepted: {name}")
            except ValidationError as error:
                for item in error.errors():
                    field = str(item["loc"][0]) if item.get("loc") else "row"
                    lines.append(_format_import_error(row_number, field, dict(item), row))
                    if strict:
                        return lines
    return lines
