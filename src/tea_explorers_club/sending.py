import time
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit

import httpx
from pydantic import BaseModel

from tea_explorers_club.checks import check_issue
from tea_explorers_club.issue import Issue
from tea_explorers_club.plan import Plan, PlanEntry
from tea_explorers_club.subscribers import Subscriber, is_allowed_email

FROM_ADDRESS = "onboarding@resend.dev"
LOCAL_HOSTS = ("localhost", "127.0.0.1", "::1")


class SendAnswer(BaseModel):
    id: str


class SentEmail(BaseModel):
    id: str
    last_event: str | None = None
    status: str | None = None


class ApiError(BaseModel):
    name: str
    message: str


class SendResult(BaseModel):
    status_code: int
    id: str
    status: str


def is_local_address(address: str) -> bool:
    return urlsplit(address).hostname in LOCAL_HOSTS


def server_message(response: httpx.Response) -> str:
    try:
        return ApiError.model_validate(response.json()).message
    except ValueError:
        return "no message"


def check_answer(response: httpx.Response, email_id: str = "") -> None:
    if response.status_code == 200:
        return
    if response.status_code == 401:
        raise ValueError("the key was rejected: check RESEND_API_KEY")
    if response.status_code == 404:
        raise ValueError("unknown email id: " + email_id)
    raise ValueError("the server refused the email: " + server_message(response))


def send_one(
    issue: Issue, to: str, address: str, key: str, client: httpx.Client
) -> SendResult:
    if not is_local_address(address):
        raise ValueError(
            "Refusing to send: the address must be localhost, not " + address
        )
    if not is_allowed_email(to):
        raise ValueError("Refusing to send to a real address: " + to)
    base = address.rstrip("/")
    headers = {"Authorization": "Bearer " + key}
    body = {
        "from": FROM_ADDRESS,
        "to": to,
        "subject": issue.subject,
        "text": issue.body,
    }
    response = client.post(base + "/emails", headers=headers, json=body)
    check_answer(response)
    answer = SendAnswer.model_validate(response.json())
    print("the server says the email was created: " + answer.id)
    fetch = client.get(base + "/emails/" + answer.id, headers=headers)
    check_answer(fetch, answer.id)
    email = SentEmail.model_validate(fetch.json())
    status = email.status or email.last_event or "unknown"
    return SendResult(status_code=response.status_code, id=email.id, status=status)


def send_practice(
    issue: Issue | dict[str, str], subscribers: list[Subscriber] | list[str]
) -> list[str]:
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


class PlanSendReport(BaseModel):
    results: list[SendResult]
    total_seconds: float


def send_plan(
    plan: Plan,
    address: str,
    key: str,
    client: httpx.Client,
    latency: float = 0.0,
    limit: int = 1,
    sleep=time.sleep,
    now=time.monotonic,
) -> PlanSendReport:
    start = now()

    def send_entry(entry: PlanEntry) -> SendResult:
        sleep(latency)
        issue = Issue(subject=entry.subject, preview="", body=entry.text, links=[], text="")
        return send_one(issue, entry.to, address, key, client)

    if limit <= 1:
        results: list[SendResult] = []
        for entry in plan.entries:
            results.append(send_entry(entry))
    else:
        with ThreadPoolExecutor(max_workers=limit) as pool:
            results = list(pool.map(send_entry, plan.entries))
    return PlanSendReport(results=results, total_seconds=now() - start)
