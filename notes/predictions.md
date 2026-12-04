# Tea Explorers Club

## Who it's for

- **The tea-curious** — new to loose-leaf tea and not sure where to start
- **The gift-buyers** — looking for the perfect tea to give someone else
- **The daily-drinkers** — making tea the best part of their everyday routine

## Predictions

- **The tea-curious** will respond best to gentle, jargon-free starting points: what loose-leaf is, which three teas to try first, and simple brewing basics.
- **The gift-buyers** will convert on curated, occasion-based picks (housewarming, thank-you, holidays) with clear price ranges and ready-to-give packaging.
- **The daily-drinkers** will stay for routine-friendly content: quick brewing methods, refill guidance, and small upgrades that make an everyday cup feel special.
- The name **Tea Explorers Club** sets an inviting, low-pressure tone — curiosity over expertise — which should appeal across all three groups.

## Subscriber counts

- **Total subscribers:** 24
- **The tea-curious:** 8
- **The gift-buyers:** 8
- **The daily-drinkers:** 8

These numbers become the first checks.

## Last 30 days

- **Run date:** 20 November 2026
- **Include subscribers who joined on 21 October 2026 (exactly 30 days earlier):** Yes.
- **Total subscribers who joined in the last 30 days:** 7
- **First newsletter sending date:** Monday, 7 December 2026.
- **Following newsletter sending date:** Monday, 4 January 2027.

## Bad date

- **Bad date:** If someone retyped a subscriber's `joined_on` as `2026-02-30`, Mailroom will crash.
- **Last line of error:** `ValueError: day is out of range for month`
- **Function named:** `subscribers_joined_since_days` in `src/tea_explorers_club/core.py` (from `date.fromisoformat(...)`).

## Issue checks — two cases per rule, each with its expected answer

### Subject
- **Valid:** `Subject: ` + 50 A's -> `[]`
- **Too long:** `Subject: ` + 51 A's -> `["1: subject is too long (more than 50 characters)"]` (expected by length rule; exact case may vary)

### Preview
- **Valid:** `Preview: A short look at this week's newsletter.\n` -> `[]`
- **Too long:** `Preview: ` + 91 A's + `\n` -> `["1: preview is too long (more than 90 characters)"]`

### Greeting
- **Present:** `Hi {{first_name}},\n` -> `[]`
- **Missing:** `Hi there,\n` -> `["1: greeting is missing {{first_name}}"]`

### Main link
- **One link:** `[Read more](https://example.com/newsletter)\n` -> `[]`
- **Two links:** two markdown links -> `["2: there must be exactly one main link"]`

### Footer
- **Valid:** last two lines are `You're getting this because you signed up.` and `Unsubscribe: {{unsubscribe_url}}` -> `[]`
- **Missing:** footer lines absent -> problem reported at last line (e.g. `["9: footer is missing"]` in full issue text case)

### Whole issue text
- **Two problems:** missing greeting + missing footer -> `["1: greeting is missing {{first_name}}", "9: footer is missing"]`

## "👍🏽 Thanks for joining" — what is a character?

A “character” can mean different things:

- **Reader sees (grapheme/what looks like one character):** `👍🏽` looks like 1 character to a reader, so the whole subject looks like **20 characters**.
- **Python `len()` counts Unicode code points:** `👍🏽` is 2 code points (`👍` + skin-tone modifier), so Python’s `len("👍🏽 Thanks for joining")` returns **21**.

| Measure | Count |
|---|---:|
| Characters a reader sees | 20 |
| Python `len()` | 21 |

## One file per job

**Prediction:** Tests that import functions directly from `tea_explorers_club.core` will break when those functions move into new modules, because the import paths in the tests will no longer match where the functions live.

**Likely to break (import errors):**
- `test_allows_example_and_resend_addresses` - imports `is_allowed_email` from `core`
- `test_rejects_real_address` - imports `add_subscriber` from `core`
- `test_check_issue_requires_title_and_body` - imports `check_issue` from `core`
- `test_send_practice_builds_messages` - imports `send_practice` from `core`
- `test_total_subscriber_count_is_24` - imports `count_subscribers`, `load_subscribers`
- `test_group_counts_are_eight_each` - imports `count_by_group`, `load_subscribers`
- `test_total_consent_count_is_24` / `test_consent_count_is_one` - imports `count_consent`, `load_subscribers`
- `test_subscribers_joined_in_last_30_days_include_edge` - imports `load_subscribers`, `subscribers_joined_since_days`
- `test_next_send_is_first_monday_of_next_month` - imports `next_send`
- `test_check_subject_length_excludes_label_and_space` - imports `check_subject`
- `test_check_preview_valid` / `test_check_preview_too_long` - imports `check_preview`
- `test_check_greeting_present` / `test_check_greeting_missing` - imports `check_greeting`
- `test_check_main_link_one` / `test_check_main_link_two` - imports `check_main_link`
- `test_check_footer_valid` - imports `check_footer`
- `test_check_issue_text_two_problems` - imports `check_issue_text`

**Likely to still pass (no direct core function imports; use CLI via subprocess):**
- `test_subscribers_since_counts_joined_in_range` - runs `uv run tea-explorers-club ...`
- `test_check_command_ok` - runs CLI
- `test_check_command_prints_problems_and_exits_1` - runs CLI

**Why:** Moving code changes module locations. Python imports fail with `ImportError`/`AttributeError` if a name is not found at the imported path. CLI subprocess tests only depend on the installed command behavior, not internal import paths in tests.

## A date that was really text

- **Crash, or a wrong answer?** Passing the run date as the text `"2026-11-20"` instead of a `date` object might not crash right away in the current code, because `date.fromisoformat(...)` accepts a string. It could give the right answer by accident, or behave unexpectedly if the function/type is later changed. If it does fail, it may crash later where the value is used.
- **Which is worse?** A wrong/silent answer is worse than a crash, because a crash is obvious and stops you; a wrong answer can quietly send/count the wrong subscribers.

## A subscriber is a thing

- **What will `print(subscriber)` show?** Right now a subscriber is a dictionary from `csv.DictReader`, so `print(subscriber)` will show the dict’s key/value pairs, like `{'first_name': 'Ayesha', 'last_name': 'Khan', 'email': 'ayesha.khan@example.com', 'group': 'tea-curious', 'joined_on': '2026-09-14', 'consent': 'waitlist form'}`.

## Marketing sent a messy file

**Shape rules:** email looks like one, group is one of three names (`tea-curious`, `gift-buyers`, `daily-drinkers`), date is a real date, consent is not empty.

| Row | Name | Accept/Reject | Why |
|---:|---|---|---|
| 1 | Maria Lopez | Accept | Valid email shape, allowed group, real date, consent present. |
| 2 | Omar Farooq | Reject | Email is empty / not an email shape. |
| 3 | Lena Weber | Reject | Consent is empty. |
| 4 | Kofi Mensah | Reject | Group `Gift Buyers` is not one of the three allowed names. |
| 5 | Hana Sato | Reject | `21/10/2026` is not a real ISO date. |
| 6 | Sara Ali | Accept | Shape passes; email/domain is a later business rule. |
| 7 | Tom Lee | Accept | Shape passes; joined-after-run-date is a later business rule. |
| 8 | Ines Costa | Accept | Valid email shape, allowed group, real date, consent present. |

**Accepted:** Maria, Sara, Tom, Ines (4)  
**Rejected:** Omar, Lena, Kofi, Hana (4)

## What the model let through

- **Sara's email domain (`sara.ali@gmail.com`, not `@example.com`/`@resend.dev`) — can live inside the model.** Why: it depends only on the `email` field already on the `Subscriber`. A Pydantic field validator can check the domain when the row is validated.
- **Tom joined after the run date (`2027-01-15` after `2026-11-20`) — cannot live inside the model.** Why: it depends on outside context, the `run_date` passed into the command. The `Subscriber` model only knows its own fields like `joined_on`, and the project rule is “never read today's date inside the logic; pass the run date in.” So this check belongs in the import/command flow where both subscriber and run date are available.

## Stop everything vs report and carry on

The problem: in step 3 one bad date stopped everything. A real list has thousands of rows, and the person fixing them wants every problem at once, with its row.

| Problem | Stop everything | Report and carry on | Why |
|---|---|---|---|
| no file | Yes |  | There is nothing to read. You cannot report row problems if the file is missing. |
| wrong columns | Yes |  | The file shape is broken. Row data cannot be trusted/mapped to the right fields. |
| a bad date in one row |  | Yes, with its row | This is one bad row in a readable file. Report which row has the bad date and keep checking the rest. |
| a Gmail address |  | Yes, with its row | This is one bad row/value. Report which row has the disallowed address and keep checking the rest. |
| an issue with two links |  | Yes, with its location | The issue can still be checked. Report the problem (with line/location) so the person can fix it; it does not make the file unreadable. |

## See the send before it happens

- **The run date is text in the file:** `"run_date": "2026-12-07"`, ISO 8601, once at the top of `plan.json`.
- **`{{company_address}}` becomes** `12 Leaf Lane, Portland, OR 97201`.
- **`{{unsubscribe_url}}` becomes** `https://kettlebird.example/unsubscribe`.
- **Both values are the same in all 24 entries.**
- **`plan.json` has 24 entries**, one per subscriber, because `data/subscribers.csv` has 24.
- **Each entry has** `to`, `subject` and `text`.
- **The first entry is** `ayesha.khan@example.com`, with subject `The Steep Club opens Monday`, and its text starts `Hi Ayesha,`.
- **No `{{` is left in any text.**
- **The text is the body only.** It does not contain the `Subject:` or `Preview:` lines.
- **An issue that fails the check writes no plan.**
- **Reading the plan back**, the run date comes back as text, and the model turns `"2026-12-07"` into `date(2026, 12, 7)`.

Predicted shape:

```json
{
  "run_date": "2026-12-07",
  "entries": [
    {
      "to": "ayesha.khan@example.com",
      "subject": "The Steep Club opens Monday",
      "text": "Hi Ayesha,\n\nYou joined our waitlist because..."
    }
  ]
}
```

## One email to the practice server

**The request:** `POST http://localhost:4000/emails`, the key in a header (`Authorization: Bearer re_practice`), and a JSON body holding `from`, `to`, `subject` and `text`.

- **Status code for a good email:** `200`, not `201`. `201 Created` is the textbook answer for making something new, but this server copies Resend, and Resend answers `200 OK` when it accepts an email.
- **What is in the body:** JSON with a single field, `id`, a UUID-style string. Nothing else — no `subject`, no `to`, no `text`, no `status`.
- **The id is the receipt:** it points at the email the server made.
- **Reading the email back:** `GET /emails/<id>` returns the whole email, and the field that says how it is doing is `last_event`, which reads `delivered` on the practice server. "Print its status" means print `last_event`.
- **Unsure:** whether that field is called `last_event` or `status`. Check with `curl` before reading it in code.
- **For the code later:** the `id` comes out of JSON, and JSON from a response is outside data, so it goes through a model.

Predicted answer:

```json
{"id": "0f4b2c1e-8a3d-4f6b-9c7e-2d5a1b8e4c90"}
```

**What it actually answered:**

- **Status `200`.** Right.
- **Body `{"id": "4bc61b1d-80d6-4db4-8a20-2de15580e691"}`** — the id and nothing else. Right.
- **The status is in two fields, not one.** `GET /emails/<id>` answers `"status": "delivered"` and `"last_event": "email.delivered"`. So `status` is the readable one, and `last_event` carries a prefixed name. Half right: the field was there, but I had the wrong one and the wrong value.
- **The `{{first_name}}` stays in the text** on a send-one, because there is no subscriber to fill it.

## A failure is not always a status code

A request can fail in different ways, and each needs a different answer. The practice server never checks the key, so a wrong key works there. The real service answers `401`.

- **No subject:** `422`. The request is well-formed JSON, but a required field is missing, so the server refuses to make the email.
- **An id that does not exist:** `404`. The address is a valid one, but nothing is behind it.
- **The server switched off:** **no status code at all.** Nothing answers, so there is no response to read a number from; the connection itself fails before any HTTP answer exists. So this one cannot be handled the same way as the other two — it has to be caught where the request is made.

## Latency: one by one vs five at a time

- **0.3 seconds per request, 24 emails one by one:** 24 × 0.3 = **7.2 seconds**.
- **Five at a time:** 24 emails in 5 batches (5 + 5 + 5 + 5 + 4). Each batch waits 0.3 seconds because the 5 requests run at the same time, so 5 × 0.3 = **1.5 seconds**.
