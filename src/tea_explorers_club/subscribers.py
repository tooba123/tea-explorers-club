import csv
from datetime import date, timedelta

ALLOWED_DOMAINS = ("@example.com", "@resend.dev")
DATA_FILE = "data/subscribers.csv"


def is_allowed_email(email: str) -> bool:
    for domain in ALLOWED_DOMAINS:
        if email.endswith(domain):
            return True
    return False


def add_subscriber(subscribers: list[str], email: str) -> list[str]:
    if not is_allowed_email(email):
        raise ValueError("Only @example.com and @resend.dev addresses are allowed.")
    subscribers.append(email)
    return subscribers


def load_subscribers(path: str = DATA_FILE) -> list[dict[str, str | None]]:
    with open(path, newline="") as file:
        return list(csv.DictReader(file))


def count_subscribers(subscribers: list[dict[str, str | None]]) -> int:
    return len(subscribers)


def count_by_group(subscribers: list[dict[str, str | None]], group: str) -> int:
    return sum(1 for subscriber in subscribers if subscriber.get("group") == group)


def count_consent(subscribers: list[dict[str, str | None]]) -> int:
    return sum(
        1
        for subscriber in subscribers
        if (subscriber.get("consent") or "").lower() != "waitlist form"
        and subscriber.get("consent")
    )


def subscribers_joined_since_days(
    subscribers: list[dict[str, str | None]], days: int, run_date: date
) -> list[dict[str, str | None]]:
    run_day = run_date
    start_day = run_day - timedelta(days=days)
    joined: list[dict[str, str | None]] = []
    for subscriber in subscribers:
        joined_on_value = subscriber["joined_on"]
        if joined_on_value is None:
            continue
        joined_on = date.fromisoformat(joined_on_value)
        if joined_on >= start_day and joined_on <= run_day:
            joined.append(subscriber)
    return joined


def subscribers_joined_since(
    subscribers: list[dict[str, str | None]], since_date: str, run_date: str
) -> list[dict[str, str | None]]:
    run_day = date.fromisoformat(run_date)
    start_day = date.fromisoformat(since_date)
    joined: list[dict[str, str | None]] = []
    for subscriber in subscribers:
        joined_on_value = subscriber["joined_on"]
        if joined_on_value is None:
            continue
        joined_on = date.fromisoformat(joined_on_value)
        if joined_on >= start_day and joined_on <= run_day:
            joined.append(subscriber)
    return joined
