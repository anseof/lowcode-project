# AI-usage log: House Checklist

This log is a graded part of CA2. It feeds the AI Fluency declaration (Delegation, Description, Discernment, Diligence). Add an entry every time AI does something meaningful for your project, including the times it got things wrong. Paste prompts **exactly** as you typed them.

## Tools I used

| Tool | Version or plan | What I used it for |
|---|---|---|
| Claude (claude.ai project, Claude Code) | Opus 5.5 | Reviewing my data model, schema, db.py, tests |
| [add any others] | | |

## Log entries

### Entry 1: Data model interview (kit prompt 01)

- **Date:** [date of the chat, on or before 2026-12-02]
- **Tool:** [tool and model]
- **Task (why I used AI here):** turning my paper sketch into a first draft of `docs/data-model.md`. I wanted the AI to ask the questions, not make the design decisions.
- **Prompt (verbatim):**

  ```text
  You are helping me design the data model for my app. I am not a professional developer.
  Read AGENTS.md first.

  My app: This app helps surveyors record and manage house checklists for properties undergoing residential retrofit works. For my college project, I am considering limiting the checklist to attic insulation, cavity wall insulation (CWI), external wall insulation (EWI) and internal drylining. I want photographs to be required for each insulation measure that applies to a property.
  My paper sketch has these things in it: Scheme Property, House Checklist, Attic Insulation Area, CWI Area (cavity wall insulation), EWI Area (external wall insulation), Internal Drylining (planned; questions still to be defined) and Photograph (planned). One Scheme Property can have several House Checklists. Each House Checklist can contain area records for applicable insulation measures; some measures can have multiple areas, and a measure may be marked Not Applicable. Photographs should be linked to the relevant measure, but I have not yet decided whether each separate area also needs its own photograph.

  Interview me about my data. Rules:
  - Ask ONE question at a time and wait for my answer.
  - Use plain English, no jargon. If you must use a database word, explain it in brackets.
  - Ask about: what each thing is, which details are required, what must never be duplicated,
    which values are only allowed from a fixed list or within limits, how the things connect,
    and what should happen to connected records when something is deleted.
  - Do NOT write any code, SQL or schema.
  - Do NOT decide anything for me. If I am unsure, give me the options and what each means.
  - Stop after about 10 questions.

  When the interview is finished, draft docs/data-model.md using the template already in that
  file. Fill in the tables, the relationships, the delete rule section (with MY reason in my
  words) and a Mermaid erDiagram. Mark anything you guessed with "(GUESS: please check)".
  Then list any decision you made that I did not specify.
  ```

- **What it produced:** ten questions, one at a time, then a draft `docs/data-model.md` with seven open questions and "(GUESS: please check)" marks. Committed on `feature/data-model` (now kept only as a backup).
- **Decision:** Modified
- **Why:** the interview kept the decisions with me: Property Reference as the unique key, required fields, Eircode stored as `D02AF30` and tidied automatically, the admin (not the surveyor) entering properties, recording every measure as Applicable or Not Applicable so a missing record never means "forgot", and RESTRICT with archiving instead of deleting. When I gave an answer about the drop-down list instead of the Eircode question, it reworded the question rather than deciding for me. I later changed the draft (see entry 2 and "What I changed after testing" in the data model).
- **What I checked:** read the draft against my sketch and my answers; resolved the open questions with the lecturer's ERD feedback on 12 November and in the 5 December review.
- **Decisions the AI made that I did not specify:**
  - Checklist Measure as its own table, one row per measure per checklist. Keep: it's how "record every measure" works.
  - Status only Draft and Submitted. Changed: added Approved and Returned for the Project Manager's review.
  - Staff ID optional but unique when entered. Keep.
  - Photograph stores a file location as text. Keep: the image files live in a folder, the database only says where.
  - RESTRICT on every other link, not just property to checklist. Keep: same reason as my property rule.
  - Placeholder example values (e.g. `SEAI-0001`). Changed to `HC-0001`.
  - Eircode tidied on the admin's save, exact layout rule left open. Changed: I chose the standard layout check.
- **Commit:** `Document House Checklist App requirements and data model draft` (feature/data-model)

---

### Entry 2: Data model review and success criteria

- **Date:** 2026-12-05
- **Tool:** Claude (Opus 5.5)
- **Task (why I used AI here):** [Seona: why you used AI to review the draft data model]
- **Prompt (verbatim):** [paste]
- **What it produced:** revised `docs/data-model.md`, `docs/success-criteria.md`, root `.gitignore`
- **Decision:** [Accepted / Modified / Rejected]
- **Why:** [ ]
- **What I checked:** [ ]
- **Decisions the AI made that I did not specify:** [ ]
- **Commit:** [ ]

---

### Entry 3: Generate the initial schema (kit prompt 02)

- **Date:** 2026-12-05
- **Tool:** Claude (Opus 5.5)
- **Task (why I used AI here):** turning my finished `docs/data-model.md` into SQL. I had decided the tables, rules and the delete rule myself.
- **Prompt (verbatim):** [paste what you asked; the agent worked from kit prompt `prompts/02-schema.md`]
- **What it produced:** `schema/001_initial.sql` with the six Phase 1 tables (app_user, scheme_property, house_checklist, checklist_measure, attic_insulation_area, photograph). RESTRICT on every foreign key.
- **Decision:** [Accepted / Modified / Rejected, after checking field by field]
- **Why:** [ ]
- **What I checked:** [read it against docs/data-model.md field by field; ran `python tools/migrate.py app.db`; tried bad inserts with `tools/sql.py`]
- **Decisions the AI made that I did not specify:**
  - Only Phase 1 tables in 001. Cavity wall goes in a new `002_...sql` when I build it, EWI and internal in later files.
  - Table names in lower case with underscores (`app_user`, `scheme_property`...).
  - A database CHECK on the Eircode layout as well as the app's check.
  - `survey_date` defaults to today and must look like YYYY-MM-DD. `uploaded_at` defaults to the current time (UTC).
  - A Returned checklist's comment can't be blank or just spaces.
- **Commit:** [ ]

---

### Entry 4: Data layer (kit prompt 03, without the Flask part)

- **Date:** 2026-12-05
- **Tool:** Claude (Opus 5.5)
- **Task (why I used AI here):** writing `db.py`: one `get_connection()` with `PRAGMA foreign_keys = ON`, parameterised queries, and the business rules from my data model.
- **Prompt (verbatim):** [paste]
- **What it produced:** `db.py` with functions for users, properties, checklists, measures, attic areas, photos and the review workflow. Business rules raise `RuleError` with a message for the user; a blocked delete raises `InUseError`; "not found" returns None or False.
- **Decision:** [ ]
- **Why:** [ ]
- **What I checked:** [ran `python tools/check_db.py app.db --src .`; ran the tests]
- **Decisions the AI made that I did not specify:**
  - The rules about who can do what are checked in `db.py`: each function takes the id of the user doing it.
  - Only the surveyor who started a checklist can change or submit it, not any surveyor.
  - A measure can't be switched from Applicable to Not Applicable while it still has areas or photos.
  - Photos can only be added to a measure marked Applicable.
  - Archived properties are hidden from the drop-down list and can't get a new checklist.
  - Approving replaces the review comment with the PM's optional approval comment.
  - `db.py` stores a password hash it is given; hashing happens in the web layer later.
  - Not wired into Flask yet: there is no app at the repo root on this branch.
- **Commit:** [ ]

---

### Entry 5: Prove-it tests (kit prompt 04)

- **Date:** 2026-12-05
- **Tool:** Claude (Opus 5.5)
- **Task (why I used AI here):** one test per database rule and per business rule, each trying bad data.
- **Prompt (verbatim):** [paste]
- **What it produced:** `tests/test_constraints.py` (UNIQUE, CHECK, NOT NULL, foreign keys, RESTRICT, not found, persistence) and `tests/test_business_rules.py` (rules 1 to 8), sharing set-up in `tests/support.py`. 76 tests.
- **Decision:** [ ]
- **Why:** [ ]
- **What I checked:** [ran `python -m unittest -v`]
- **Decisions the AI made that I did not specify:** tests are split into two files (database rules, business rules) instead of one; one test documents that foreign keys are ignored without the PRAGMA.
- **Commit:** [ ]

---

### Entry 6: First version of the web app (kit prompt 03, Flask part)

- **Date:** 2026-12-07
- **Tool:** Claude (Opus 5.5)
- **Task (why I used AI here):** building the Flask pages on top of `db.py`, so the app can be used and demoed, and so Week 6 has an interface to evaluate.
- **Prompt (verbatim):** [paste]
- **What it produced:** `app.py`, `templates/`, `seed.py`, `requirements.txt`, `README.md`, `tests/test_web.py`, and three read functions added to `db.py`.
- **Decision:** [ ]
- **Why:** [ ]
- **What I checked:** [ran it, logged in as each role, did the attic journey, restart test, ran the tests]
- **Decisions the AI made that I did not specify:**
  - Logins use a signed cookie (Flask session). `SECRET_KEY` comes from the environment; without it a random key is made at start-up, so everyone is logged out when the app restarts.
  - Passwords hashed with Werkzeug's `generate_password_hash`.
  - Demo accounts `surveyor1@example.ie` and `pm1@example.ie`; `seed.py` asks for their password instead of storing it.
  - Photos saved in `instance/photos/` (kept out of Git), JPG or PNG only, up to 10 MB, under a random file name the app makes up.
  - A wrong role gets a "Not allowed" page (403).
  - The home page lists every property with its Pre and Post Works checklist; the PM also sees "Waiting for your review".
  - Plain HTML with a little CSS, kept simple on purpose so Week 6 can redesign it.
  - No CSRF protection on forms yet (for the Week 8 security work).
- **Commit:** [ ]

---

## Template for new entries

Copy the block below for each entry.

---

### Entry [N]: [short title]

- **Date:** [YYYY-MM-DD]
- **Tool:** [tool and model, if shown]
- **Task (why I used AI here):** [what you delegated, and why you chose AI for it]
- **Prompt (verbatim):**

  ```text
  [paste the exact prompt]
  ```

- **What it produced:** [files changed or created, in one or two lines]
- **Decision:** Accepted / Modified / Rejected
- **Why:** [what made you accept, change or throw it away]
- **What I checked:** [how you verified it: read it field by field, ran tools/check_db.py, ran the tests, restarted the app ...]
- **Decisions the AI made that I did not specify:** [paste the answer to prompt 05, or "none"]
- **Commit:** [the commit message or hash where this landed]

---
