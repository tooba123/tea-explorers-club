# Tea Explorers Club

Tea Explorers Club is a small command-line tool for one newsletter: **Tea Explorers Club**.

It helps you:
- keep track of subscribers
- check a newsletter issue for common problems
- make a safe "plan" of who should get the issue
- send practice emails to a **test mail server** on your own computer (not to real people)

## What you need

- **Python 3.12 or newer**
- **uv** (this project uses `uv` for installing and running everything)

## Setup (one time)

Open a terminal in this project folder and run:

```bash
uv sync
```

This installs the project and the tools it needs.

## Important safety rules

This project is for practice, so it has safety guards built in:

- **No real email addresses.** Use addresses ending with `@example.com`.
- **Practice sends only go to a test server on your computer.** The send address must be `localhost` (not a real mail service).
- The mail server key and address come from your environment:
  - `RESEND_API_URL` (defaults to `http://localhost:4000`)
  - `RESEND_API_KEY` (defaults to `re_practice`)

If you try to send to a real address or a non-local server, the tool will stop and show an error.

## How to run the tool

Every command starts with:

```bash
uv run tea-explorers-club
```

### 1) See subscriber numbers

```bash
uv run tea-explorers-club subscribers
```

This shows the total number of subscribers, how many gave consent, and how many are in each group.

You can also see who joined recently:

```bash
uv run tea-explorers-club subscribers --since 2026-11-01
uv run tea-explorers-club subscribers --since-days 30 --run-date 2026-12-07
```

(`--run-date` tells the tool what "today" is, so results stay predictable.)

### 2) See the next send date

```bash
uv run tea-explorers-club next-send --run-date 2026-12-04
```

This prints the next scheduled send date (a Friday).

### 3) Check an issue file

An "issue" is the newsletter you want to send (a text/markdown file with a subject, preview, and body).

```bash
uv run tea-explorers-club check issues/issue-01.md
```

- If everything is OK, it prints `OK`.
- If something is wrong, it prints each problem.
- Add `--strict` for extra checks:

```bash
uv run tea-explorers-club check issues/issue-01.md --strict
```

### 4) Import new signups from a CSV file

```bash
uv run tea-explorers-club import data/new-signups.csv --run-date 2026-12-07
```

This reads the signup rows and reports what happened for each row. If there is a problem, it tells you the row number.

Use `--strict` to be stricter about the data:

```bash
uv run tea-explorers-club import data/new-signups.csv --run-date 2026-12-07 --strict
```

### 5) Make a send plan (dry run)

A "plan" is a safe preview of the emails that would be sent. It does **not** send anything.

```bash
uv run tea-explorers-club send issues/issue-01.md --dry-run --run-date 2026-12-07
```

This checks the issue, builds a plan, and saves it to `outbox/plan.json`.

### 6) Send from a plan (to the local practice server)

First, start the practice mail server in another terminal:

```bash
npx emulate@0.12.3 start --service resend
```

Then send the plan:

```bash
uv run tea-explorers-club send --from-plan --latency 0.3
```

Useful options:
- `--latency 0.3` waits 0.3 seconds before each send (helps you see timing).
- `--limit 5` sends up to 5 at a time (faster, but still controlled).

Example (send 5 at a time):

```bash
uv run tea-explorers-club send --from-plan --latency 0.3 --limit 5
```

When it finishes, it prints how many entries were sent and how long it took.

### 7) Send one practice email

```bash
uv run tea-explorers-club send-one issues/issue-01.md --to person@example.com
```

This sends a single practice copy of the issue to one `@example.com` (or `@resend.dev`) address.

## How to see the emails the practice server received

While the practice server is running, you can list the emails it got:

```bash
curl -s http://localhost:4000/emails
```

## Run the tests

To make sure everything is working:

```bash
uv run pytest
```

If you are changing code, run this after every change. All tests should pass before you commit.
