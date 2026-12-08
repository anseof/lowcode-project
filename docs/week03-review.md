# Week 3: AI Code Review

Reviewed by: Claude Opus 5.5 (a different model from Claude Haiku 5.5, which generated the scaffold)    Date: 2026-12-08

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
| 3 | templates (all forms) | No CSRF protection on POST forms | There is no login, so there is no logged-in user to trick | no, not for this app | Becomes real in the new app (it has logins). Left for Week 8 security |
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

## What I fixed, and why

1. **Length limits on text fields (finding 10, commit a02e1df).** The Haiku scaffold limited every text field, but my new app didn't, so someone could paste pages of text into an address or note. I added limits (for example address 200, notes 1,000) with a clear message, plus `maxlength` on the form boxes.
2. **Rejected forms return 400 (finding 11, commit 88e764c).** My new app showed the error but answered "200 OK", which tells tests and automations that everything worked. It now answers 400, and tests check it.

## What I am knowingly leaving, and why

- **CSRF protection (finding 3).** It matters now that my app has logins. I'm leaving it for the Week 8 security work.
- **The database file in the project folder (finding 5).** `.gitignore` keeps `*.db` out of GitHub, so no data is published.

## What the reviewer got wrong

- **Finding 8 was wrong.** It said two people could save the same reference at once, but `routes.py` line 28 already catches the database's UNIQUE error. It missed a safety net that was already there.
- **Finding 1 was overstated.** `debug=True` is only dangerous once the app is reachable by others. Flask's server only listens on my own laptop.
- **Findings 2 and 3** are real problems in general, but not for an app with no login. A reviewer that doesn't consider context flags things that don't apply.
- **Two "findings" were things the scaffold did well (10 and 11).** Checking them showed my newer app was weaker in those places.

## Why the fixes are in the new app, not the scaffold

The Haiku scaffold was a first proof of concept. After the Session 5 data model it was replaced by the House Checklist app, so I made the fixes where the code lives now. The review still checks what the AI generated unaided: that commit (`28b7464`) is kept on `feature/property-inspection` as evidence.
