from tea_explorers_club.checks import check_issue
from tea_explorers_club.issue import Issue
from tea_explorers_club.subscribers import Subscriber, is_allowed_email


def send_practice(issue: Issue | dict[str, str], subscribers: list[Subscriber] | list[str]) -> list[str]:
    if not check_issue(issue):
        raise ValueError("Issue needs a title and a body.")
    messages: list[str] = []
    issue_title = issue["title"] if isinstance(issue, dict) else issue.subject
    for subscriber in subscribers:
        email = subscriber if isinstance(subscriber, str) else subscriber.email
        if not is_allowed_email(email):
            raise ValueError("Refusing to send to a real address: " + email)
        messages.append("Practice copy of '" + issue_title + "' sent to " + email)
    return messages
