import json
import os
import subprocess

import httpx
import pytest

from tea_explorers_club.issue import Issue
from tea_explorers_club.sending import is_local_address, send_one

ISSUE_TEXT = (
    "Subject: The Steep Club opens Monday\n"
    "Preview: A short look at this week's newsletter.\n\n"
    "Hi {{first_name}},\n\n"
    "Read this.\n"
)


def make_client(requests: list[httpx.Request]) -> httpx.Client:
    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        if request.method == "POST":
            return httpx.Response(200, json={"id": "0f4b2c1e-8a3d-4f6b-9c7e-2d5a1b8e4c90"})
        return httpx.Response(
            200,
            json={
                "object": "email",
                "id": "0f4b2c1e-8a3d-4f6b-9c7e-2d5a1b8e4c90",
                "status": "delivered",
                "last_event": "email.delivered",
            },
        )

    return httpx.Client(transport=httpx.MockTransport(handler))


def make_client_answering(
    status_code: int, body: dict[str, object], requests: list[httpx.Request]
) -> httpx.Client:
    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(status_code, json=body)

    return httpx.Client(transport=httpx.MockTransport(handler))


def make_client_answering_the_read_back(
    status_code: int, body: dict[str, object], requests: list[httpx.Request]
) -> httpx.Client:
    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        if request.method == "POST":
            return httpx.Response(200, json={"id": "0f4b2c1e-8a3d-4f6b-9c7e-2d5a1b8e4c90"})
        return httpx.Response(status_code, json=body)

    return httpx.Client(transport=httpx.MockTransport(handler))


def make_client_with_nothing_listening(requests: list[httpx.Request]) -> httpx.Client:
    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        raise httpx.ConnectError("Connection refused")

    return httpx.Client(transport=httpx.MockTransport(handler))


def test_send_one_posts_the_email_and_reads_it_back():
    requests: list[httpx.Request] = []
    issue = Issue.from_text(ISSUE_TEXT)

    result = send_one(
        issue, "delivered@resend.dev", "http://localhost:4000", "re_practice", make_client(requests)
    )

    assert result.status_code == 200
    assert result.id == "0f4b2c1e-8a3d-4f6b-9c7e-2d5a1b8e4c90"
    assert result.status == "delivered"

    assert len(requests) == 2
    post, get = requests[0], requests[1]
    assert post.method == "POST"
    assert str(post.url) == "http://localhost:4000/emails"
    assert post.headers["authorization"] == "Bearer re_practice"
    body = json.loads(post.content)
    assert body["from"] == "onboarding@resend.dev"
    assert body["to"] == "delivered@resend.dev"
    assert body["subject"] == "The Steep Club opens Monday"
    assert body["text"] == issue.body
    assert get.method == "GET"
    assert str(get.url) == "http://localhost:4000/emails/0f4b2c1e-8a3d-4f6b-9c7e-2d5a1b8e4c90"


def test_send_one_refuses_an_address_that_is_not_localhost():
    requests: list[httpx.Request] = []
    issue = Issue.from_text(ISSUE_TEXT)

    with pytest.raises(ValueError, match="localhost"):
        send_one(issue, "delivered@resend.dev", "https://api.resend.com", "re_practice", make_client(requests))

    assert requests == []


def test_send_one_refuses_a_real_recipient_before_any_request():
    requests: list[httpx.Request] = []
    issue = Issue.from_text(ISSUE_TEXT)

    with pytest.raises(ValueError, match="real address"):
        send_one(issue, "sara.ali@gmail.com", "http://localhost:4000", "re_practice", make_client(requests))

    assert requests == []


def test_send_one_prints_when_the_server_says_the_email_was_created(capsys):
    requests: list[httpx.Request] = []
    issue = Issue.from_text(ISSUE_TEXT)

    send_one(
        issue, "delivered@resend.dev", "http://localhost:4000", "re_practice", make_client(requests)
    )

    out = capsys.readouterr().out
    assert "the server says the email was created: 0f4b2c1e-8a3d-4f6b-9c7e-2d5a1b8e4c90" in out


def test_send_one_allows_loopback_address():
    requests: list[httpx.Request] = []
    issue = Issue.from_text(ISSUE_TEXT)

    result = send_one(issue, "delivered@resend.dev", "http://127.0.0.1:4000", "re_practice", make_client(requests))

    assert result.status_code == 200
    assert str(requests[0].url) == "http://127.0.0.1:4000/emails"


def test_is_local_address():
    assert is_local_address("http://localhost:4000")
    assert is_local_address("https://localhost:4000")
    assert is_local_address("http://127.0.0.1:4000")


def test_is_not_local_address():
    assert not is_local_address("https://api.resend.com")
    assert not is_local_address("http://localhost.evil.com:4000")


def test_send_one_command_refuses_a_real_recipient(tmp_path):
    issue_file = tmp_path / "issue.md"
    issue_file.write_text(ISSUE_TEXT)

    result = subprocess.run(
        ["uv", "run", "tea-explorers-club", "send-one", str(issue_file), "--to", "sara.ali@gmail.com"],
        capture_output=True,
        text=True,
        env={**os.environ, "RESEND_API_URL": "http://localhost:4000"},
    )

    assert result.returncode == 1
    assert "real address" in result.stdout
    assert "Traceback" not in result.stderr


def test_send_one_command_refuses_a_remote_address(tmp_path):
    issue_file = tmp_path / "issue.md"
    issue_file.write_text(ISSUE_TEXT)

    result = subprocess.run(
        ["uv", "run", "tea-explorers-club", "send-one", str(issue_file), "--to", "delivered@resend.dev"],
        capture_output=True,
        text=True,
        env={**os.environ, "RESEND_API_URL": "https://api.resend.com"},
    )

    assert result.returncode == 1
    assert "localhost" in result.stdout
    assert "Traceback" not in result.stderr


def test_send_one_shows_the_servers_message_for_422():
    requests: list[httpx.Request] = []
    issue = Issue.from_text("Preview: no subject here.\n\nHi {{first_name}},\n\nBody.\n")
    client = make_client_answering(
        422,
        {
            "statusCode": 422,
            "name": "validation_error",
            "message": "Missing required field: subject",
        },
        requests,
    )

    with pytest.raises(
        ValueError, match="the server refused the email: Missing required field: subject"
    ):
        send_one(issue, "delivered@resend.dev", "http://localhost:4000", "re_practice", client)

    assert len(requests) == 1


def test_send_one_says_the_id_is_unknown_for_404():
    requests: list[httpx.Request] = []
    issue = Issue.from_text(ISSUE_TEXT)
    client = make_client_answering_the_read_back(
        404, {"statusCode": 404, "name": "not_found", "message": "Email not found"}, requests
    )

    with pytest.raises(
        ValueError, match="unknown email id: 0f4b2c1e-8a3d-4f6b-9c7e-2d5a1b8e4c90"
    ):
        send_one(issue, "delivered@resend.dev", "http://localhost:4000", "re_practice", client)

    assert len(requests) == 2


def test_send_one_says_the_key_was_rejected_for_401():
    requests: list[httpx.Request] = []
    issue = Issue.from_text(ISSUE_TEXT)
    client = make_client_answering(
        401,
        {"statusCode": 401, "name": "validation_error", "message": "API key is invalid"},
        requests,
    )

    with pytest.raises(ValueError, match="the key was rejected"):
        send_one(issue, "delivered@resend.dev", "http://localhost:4000", "re_practice", client)

    assert len(requests) == 1


def test_send_one_raises_connect_error_when_nothing_answers():
    requests: list[httpx.Request] = []
    issue = Issue.from_text(ISSUE_TEXT)

    with pytest.raises(httpx.ConnectError):
        send_one(
            issue,
            "delivered@resend.dev",
            "http://localhost:4000",
            "re_practice",
            make_client_with_nothing_listening(requests),
        )

    assert len(requests) == 1


def test_send_one_command_says_the_practice_server_is_not_running(tmp_path):
    issue_file = tmp_path / "issue.md"
    issue_file.write_text(ISSUE_TEXT)

    result = subprocess.run(
        ["uv", "run", "tea-explorers-club", "send-one", str(issue_file), "--to", "delivered@resend.dev"],
        capture_output=True,
        text=True,
        env={**os.environ, "RESEND_API_URL": "http://localhost:4999"},
    )

    assert result.returncode == 2
    assert "the practice server is not running" in result.stdout
    assert "npx emulate" in result.stdout
    assert "Traceback" not in result.stderr


def test_send_plan_one_by_one_waits_before_each_request():
    from datetime import date

    from tea_explorers_club.plan import Plan, PlanEntry
    from tea_explorers_club.sending import send_plan

    issue = Issue.from_text(ISSUE_TEXT)
    plan = Plan(
        run_date=date.fromisoformat("2026-12-07"),
        entries=[
            PlanEntry(to=f"person{i}@resend.dev", subject=issue.subject, text=issue.body)
            for i in range(24)
        ],
    )
    request_times: list[float] = []
    post_tos: list[str] = []
    clock = {"now": 0.0}
    sleeps: list[float] = []

    def fake_sleep(seconds: float) -> None:
        sleeps.append(seconds)
        clock["now"] += seconds

    def fake_now() -> float:
        return clock["now"]

    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "POST":
            request_times.append(clock["now"])
            post_tos.append(json.loads(request.content)["to"])
            return httpx.Response(200, json={"id": f"id-{len(request_times)}"})
        return httpx.Response(
            200,
            json={"id": "id-1", "status": "delivered", "last_event": "email.delivered"},
        )

    client = httpx.Client(transport=httpx.MockTransport(handler))

    report = send_plan(
        plan,
        "http://localhost:4000",
        "re_practice",
        client,
        latency=0.3,
        limit=1,
        sleep=fake_sleep,
        now=fake_now,
    )

    assert len(report.results) == 24
    assert [result.status for result in report.results] == ["delivered"] * 24
    assert sleeps == [0.3] * 24
    assert report.total_seconds == pytest.approx(7.2)
    assert request_times == pytest.approx([i * 0.3 for i in range(1, 25)])
    assert post_tos == [f"person{i}@resend.dev" for i in range(24)]


def test_send_plan_at_once_with_limit_keeps_order():
    import threading
    import time
    from datetime import date

    from tea_explorers_club.plan import Plan, PlanEntry
    from tea_explorers_club.sending import send_plan

    issue = Issue.from_text(ISSUE_TEXT)
    plan = Plan(
        run_date=date.fromisoformat("2026-12-07"),
        entries=[
            PlanEntry(to=f"person{i}@resend.dev", subject=issue.subject, text=issue.body)
            for i in range(24)
        ],
    )
    active = {"count": 0, "max": 0}
    lock = threading.Lock()

    def fake_sleep(seconds: float) -> None:
        with lock:
            active["count"] += 1
            if active["count"] > active["max"]:
                active["max"] = active["count"]
        time.sleep(seconds)
        with lock:
            active["count"] -= 1

    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "POST":
            body = json.loads(request.content)
            to = body["to"]
            return httpx.Response(200, json={"id": f"id-{to}"})
        email_id = str(request.url).split("/")[-1]
        return httpx.Response(
            200,
            json={"id": email_id, "status": "delivered", "last_event": "email.delivered"},
        )

    client = httpx.Client(transport=httpx.MockTransport(handler))

    report = send_plan(
        plan,
        "http://localhost:4000",
        "re_practice",
        client,
        latency=0.3,
        limit=5,
        sleep=fake_sleep,
        now=time.monotonic,
    )

    assert len(report.results) == 24
    assert [result.id for result in report.results] == [
        f"id-person{i}@resend.dev" for i in range(24)
    ]
    assert [result.status for result in report.results] == ["delivered"] * 24
    assert active["max"] <= 5
    assert active["max"] >= 2
    assert report.total_seconds == pytest.approx(1.5, abs=0.5)
