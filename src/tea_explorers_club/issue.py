from dataclasses import dataclass


@dataclass
class Issue:
    subject: str
    preview: str
    body: str
    links: list[str]
    text: str

    @classmethod
    def from_file(cls, path: str) -> "Issue":
        with open(path, encoding="utf-8") as file:
            text = file.read()
        return cls.from_text(text)

    @classmethod
    def from_text(cls, text: str) -> "Issue":
        subject = ""
        preview = ""
        body_lines: list[str] = []
        lines = text.splitlines()
        in_body = False
        for line in lines:
            if not in_body and line.startswith("Subject:"):
                subject = line[len("Subject: ") :]
                continue
            if not in_body and line.startswith("Preview:"):
                preview = line[len("Preview:") :].lstrip()
                continue
            if not in_body and line == "":
                if subject != "" or preview != "":
                    in_body = True
                continue
            if in_body:
                body_lines.append(line)
        body = "\n".join(body_lines)
        if body != "" and text.endswith("\n"):
            body = body + "\n"
        links = find_links(text)
        return cls(subject=subject, preview=preview, body=body, links=links, text=text)

    def personalize(self, first_name: str) -> str:
        return self.text.replace("{{first_name}}", first_name)


def find_links(text: str) -> list[str]:
    links: list[str] = []
    for line in text.splitlines():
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
                links.append(url)
            j = end + 1
    return links
