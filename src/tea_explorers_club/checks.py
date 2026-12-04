from tea_explorers_club.issue import Issue, find_links

MAX_SUBJECT_LENGTH = 50
MAX_PREVIEW_LENGTH = 90


def check_issue(issue: Issue | dict[str, str]) -> bool:
    if isinstance(issue, dict):
        if "title" not in issue or "body" not in issue:
            return False
        if issue["title"] == "" or issue["body"] == "":
            return False
        return True
    if issue.subject == "" or issue.body == "":
        return False
    return True


def check_subject(issue_text: str) -> list[str]:
    for i, line in enumerate(issue_text.splitlines(), start=1):
        if line.startswith("Subject:"):
            raw = line[len("Subject: ") :]
            if raw.strip() == "":
                return [f"line {i}, subject: subject is empty"]
            if len(raw) > MAX_SUBJECT_LENGTH:
                return [
                    f"line {i}, subject: subject is too long (more than {MAX_SUBJECT_LENGTH} characters)"
                ]
            return []
    return ["line 1, subject: subject is missing"]


def check_preview(issue_text: str) -> list[str]:
    for i, line in enumerate(issue_text.splitlines(), start=1):
        if line.startswith("Preview:"):
            raw = line[len("Preview:") :]
            if raw.strip() == "":
                return [f"line {i}, preview: preview is empty"]
            if len(raw) > MAX_PREVIEW_LENGTH:
                return [
                    f"line {i}, preview: preview is too long (more than {MAX_PREVIEW_LENGTH} characters)"
                ]
            return []
    return ["line 1, preview: preview is missing"]


def check_greeting(issue_text: str) -> list[str]:
    for i, line in enumerate(issue_text.splitlines(), start=1):
        if "{{first_name}}" in line:
            return []
    return ["line 1, greeting: greeting is missing {{first_name}}"]


def check_main_link(issue_text: str) -> list[str]:
    links: list[tuple[int, str]] = []
    for i, line in enumerate(issue_text.splitlines(), start=1):
        j = 0
        while j < len(line):
            start = line.find("[", j)
            if start == -1:
                break
            middle = line.find("](", start)
            if middle == -1:
                j = start + 1
                continue
            end = line.find(")", middle)
            if end == -1:
                j = start + 1
                continue
            url = line[middle + 2 : end]
            if url.startswith("https://") or url.startswith("http://"):
                links.append((i, line[start : end + 1]))
            j = end + 1
    if len(links) == 1:
        return []
    if len(links) == 0:
        return ["line 1, main_link: there must be exactly one main link"]
    return [f"line {links[1][0]}, main_link: there must be exactly one main link"]


def check_footer(issue_text: str) -> list[str]:
    lines = issue_text.splitlines()
    if len(lines) < 2:
        return [f"line {len(lines) if lines else 1}, footer: footer is missing"]
    last = lines[-1]
    before_last = lines[-2]
    if (
        before_last.startswith("You're getting this because")
        and "Unsubscribe: {{unsubscribe_url}}" in last
    ):
        return []
    return [f"line {len(lines)}, footer: footer is missing"]


def check_issue_text(issue_text: str, strict: bool = False) -> list[str]:
    problems: list[str] = []
    for check in (check_subject, check_preview, check_greeting, check_main_link, check_footer):
        problems.extend(check(issue_text))
        if strict and problems:
            return problems
    return problems


def check_issue_object(issue: Issue) -> list[str]:
    return check_issue_text(issue.text)
