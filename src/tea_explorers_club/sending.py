from tea_explorers_club.checks import check_issue
from tea_explorers_club.subscribers import is_allowed_email


def send_practice(issue: dict[str, str], subscribers: list[str]) -> list[str]:
    if not check_issue(issue):
        raise ValueError("Issue needs a title and a body.")
    messages: list[str] = []
    for email in subscribers:
        if not is_allowed_email(email):
            raise ValueError("Refusing to send to a real address: " + email)
        messages.append("Practice copy of '" + issue["title"] + "' sent to " + email)
    return messages
