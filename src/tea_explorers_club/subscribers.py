import csv

ALLOWED_DOMAINS = ("@example.com", "@resend.dev")
DATA_FILE = "data/subscribers.csv"


def is_allowed_email(email):
    for domain in ALLOWED_DOMAINS:
        if email.endswith(domain):
            return True
    return False


def add_subscriber(subscribers, email):
    if not is_allowed_email(email):
        raise ValueError("Only @example.com and @resend.dev addresses are allowed.")
    subscribers.append(email)
    return subscribers


def load_subscribers(path=DATA_FILE):
    with open(path, newline="") as file:
        return list(csv.DictReader(file))


def count_subscribers(subscribers):
    return len(subscribers)


def count_by_group(subscribers, group):
    return sum(1 for subscriber in subscribers if subscriber.get("group") == group)


def count_consent(subscribers):
    return sum(
        1
        for subscriber in subscribers
        if subscriber.get("consent") and subscriber.get("consent").lower() != "waitlist form"
    )


def subscribers_joined_since_days(subscribers, days, run_date):
    from datetime import date, timedelta

    run_day = date.fromisoformat(run_date)
    start_day = run_day - timedelta(days=days)
    joined = []
    for subscriber in subscribers:
        joined_on = date.fromisoformat(subscriber["joined_on"])
        if joined_on >= start_day and joined_on <= run_day:
            joined.append(subscriber)
    return joined


def subscribers_joined_since(subscribers, since_date, run_date):
    from datetime import date

    run_day = date.fromisoformat(run_date)
    start_day = date.fromisoformat(since_date)
    joined = []
    for subscriber in subscribers:
        joined_on = date.fromisoformat(subscriber["joined_on"])
        if joined_on >= start_day and joined_on <= run_day:
            joined.append(subscriber)
    return joined
