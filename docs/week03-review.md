# Week 3: AI Code Review

Reviewed by:
- ChatGPT (GPT-6), 2026-11-09. I gave it the scaffold as a zip and the specification.
- Claude Opus 5.5, 2026-12-08, working from the code in the repo.

Both are different models from Claude Haiku 5.5, which generated the scaffold.

Code reviewed: the unmodified scaffold on branch `feature/property-inspection`, commit `28b7464` "Generate property inspection app scaffold from spec using Claude Haiku 5.5", folder `Week 3/property-inspection-poc/`.

Prompt used (from the Session 3 brief):

```text
Review this Flask application for correctness, structure and security. List concrete problems with file and line. Do not rewrite it.
```

## Findings

The reviewer suggested every column. I checked each finding against the code (the "How to check" column says how) and confirmed or corrected "Is it real?" and "Action".

| # | File:line | What it says is wrong | How to check | Is it real? | Action |
|---|---|---|---|---|---|
| 1 | app.py:27 | `app.run(debug=True)`. The debugger lets anyone who can reach the app run Python code on the machine | Read the line; Flask's docs say never use debug mode in production | yes, once deployed (on my laptop only I can reach it) | Fixed in the new app: `app.run(debug=False)` |
| 2 | app.py:9-13 | No `SECRET_KEY` set | Search for SECRET_KEY: there is none. But this app has no login, sessions or flash messages, so nothing uses it | no, not for this app | None here. The new app has a login, so it reads `SECRET_KEY` from the environment |
| 3 | templates (all forms) | No CSRF protection on POST forms | ChatGPT's point: while the app runs on my laptop, any website I visit could make my browser post a form to it (127.0.0.1:5000). No login is needed for that | yes, a small risk while it runs locally, and a bigger one once it's deployed with logins | Left for Week 8 security: CSRF tokens on every form in the new app |
| 4 | app.py:18-19, db.py:5-21 | The schema is built with `CREATE TABLE IF NOT EXISTS` on every start. Changing a table later does nothing to an existing database | Add a column to SCHEMA, restart: the old database doesn't get it | yes | Fixed in the new app: numbered migrations in `schema/` applied by `tools/migrate.py` (Week 5) |
| 5 | app.py:11 | The database file is created inside the code folder | Run it: `inspections.db` appears next to `app.py` | partly: `.gitignore` has `*.db`, so it never reaches GitHub | Leaving it. The new app does the same (`app.db`), and it's ignored |
| 6 | app.py:23 | `app = create_app()` runs when the file is imported, so just importing it (e.g. in a test) creates a database | Import it in Python and look for the file | yes | Fixed in the new app: tests use a temporary database |
| 7 | db.py:14 | The foreign key has no `ON DELETE` rule | Read the line. SQLite then blocks the delete (like RESTRICT), and there is no delete route anyway | no harm here, but the choice wasn't made on purpose | New app: RESTRICT chosen and written down in the data model |
| 8 | validation.py:20, routes.py:26-30 | Duplicate reference: it checks first and inserts second, so two people saving at once could both pass the check | Read routes.py:28: the database's UNIQUE rule catches it and shows the same message | no, the reviewer missed that the IntegrityError is caught | None |
| 9 | routes.py:60-68 | Status can be changed from complete back to draft by anyone, with no rule | Try it in the app | yes, but the spec had no users or workflow | Replaced in the new app by the Draft, Submitted, Approved or Returned workflow with roles |
| 10 | validation.py:5-7, templates | Text fields have length limits (reference 20, address 200, notes 1000) and the form shows them | Read the lines | not a problem. This is something the scaffold did well | **The new app is missing this.** Fix 1 below |
| 11 | routes.py:25, 30, 45 | A rejected form is returned with HTTP 400, not 200 | Read the lines | not a problem, also done well | **The new app returns 200 for a rejected form.** Fix 2 below |
| 12 | requirements.txt:1 | `Flask==3.0.3` is pinned to an older version | Compare with the latest Flask 3.1 | minor | New app uses `Flask>=3.1,<4` |
| 13 | db.py:15 | `inspection_date DATE`: SQLite has no date type, so anything could be stored | Read the line. validation.py:40 checks the date first | minor | New app: dates are TEXT with a YYYY-MM-DD CHECK |

The brief's checklist: SQL built by string concatenation, none (every query in queries.py uses `?`). Secret key hardcoded or missing, missing but unused (finding 2). No input length checks, present (finding 10). `debug=True`, yes (finding 1).

## Comparing the two reviews

The table above is the Claude Opus review. ChatGPT's review (9 Nov) listed 8 findings. I checked each against the scaffold code, and all 8 are real.

**Both found:** debug=True (Opus 1, ChatGPT 1), no CSRF protection (3 / 2), the database created as soon as app.py is imported (6 / 5), the old Flask version (12 / 8).

**Only ChatGPT found:**
- The database doesn't enforce the length limits, empty values or dates. It tested this and got a 201-character address and the date "not a date" into the table. Opus only noted the date column (13). True: db.py lines 6-20 have no CHECK rules.
- The date check accepts other formats such as `20261109` and `2026-W46-1`, and saves them as typed. True: validation.py line 40 uses `date.fromisoformat()`, which accepts these, and the typed text is what gets saved.
- "Newest first" means newest entered, not latest inspection date. True (queries.py line 40), and the README says so, so it was a choice, not a bug.
- The form boxes have no `maxlength`, although the labels state the limits. True. Opus saw the limits but missed this; my Fix 1 adds `maxlength` in the new app.
- Flask 3.1.3 (Feb 2026) fixed a security problem (CVE-2026-27205). True, but it concerns sessions, which the scaffold doesn't use.

**Only Opus found:** no migrations, so table changes never reach an old database (4); the foreign key has no delete rule (7); status can go from complete back to draft (9); rejected forms correctly return 400 (11).

**Where each was wrong:**
- ChatGPT rated debug mode and CSRF "High". For an app only running on my laptop, that's too high.
- Opus said CSRF didn't matter without a login. ChatGPT was right that it does (row 3 now corrected).
- Opus's finding 8 was wrong (see below). ChatGPT got this right: it said duplicate references are handled.

**What I learned:** the two reviews overlapped on the obvious problems, but each caught things the other missed. ChatGPT tested the database directly, which found more. A second reviewer is worth the time.

## What I fixed, and why

1. **Length limits on text fields (finding 10, commit a02e1df).** The Haiku scaffold limited every text field, but my new app didn't, so someone could paste pages of text into an address or note. I added limits (for example address 200, notes 1,000) with a clear message, plus `maxlength` on the form boxes.
2. **Rejected forms return 400 (finding 11, commit 88e764c).** My new app showed the error but answered "200 OK", which tells tests and automations that everything worked. It now answers 400, and tests check it.

## What I am knowingly leaving, and why

- **CSRF protection (Opus 3, ChatGPT 2).** A small risk while the app only runs on my laptop, a real one once it's deployed with logins. I will add CSRF tokens in the Week 8 security work.
- **The database file in the project folder (Opus 5).** `.gitignore` keeps `*.db` out of GitHub, so no data is published.

## What the reviewers got wrong

- **Opus finding 8 was wrong.** It said two people could save the same reference at once, but `routes.py` line 28 already catches the database's UNIQUE error. It missed a safety net that was already there. ChatGPT got this right.
- **Opus finding 2 doesn't apply here.** A missing SECRET_KEY only matters if the app uses sessions or logins, and the scaffold has neither.
- **Opus was wrong about CSRF (finding 3).** It said no login means no risk. ChatGPT showed that's not true (see row 3).
- **ChatGPT overstated the risks.** It rated debug mode and CSRF "High". For an app that only runs on my own laptop, Medium or Low would be fairer. Opus made the same point about debug mode (finding 1).
- **Two Opus "findings" were things the scaffold did well (10 and 11).** Checking them showed my newer app was weaker in those places.

## Why the fixes are in the new app, not the scaffold

The Haiku scaffold was a first proof of concept. After the Session 5 data model it was replaced by the House Checklist app, so I made the fixes where the code lives now. The review still checks what the AI generated unaided: that commit (`28b7464`) is kept on `feature/property-inspection` as evidence.
