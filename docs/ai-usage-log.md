# AI-usage log: House Checklist

This log is a graded part of CA2. It feeds the AI Fluency declaration (Delegation, Description, Discernment, Diligence). Add an entry every time AI does something meaningful for your project, including the times it got things wrong. Paste prompts **exactly** as you typed them.

## Tools I used

| Tool | Version or plan | What I used it for |
|---|---|---|
| Claude (claude.ai project, Claude Code) | Opus 5.5 | Reviewing my data model, schema, db.py, tests |
| [add any others] | | |

## Log entries

### Entry 1: Data model review and success criteria

- **Date:** 2026-12-05
- **Tool:** Claude (Opus 5.5)
- **Task (why I used AI here):** [Seona: fill in from the git audit / data model chat]
- **Prompt (verbatim):** [paste]
- **What it produced:** revised `docs/data-model.md`, `docs/success-criteria.md`, root `.gitignore`
- **Decision:** [Accepted / Modified / Rejected]
- **Why:** [ ]
- **What I checked:** [ ]
- **Decisions the AI made that I did not specify:** [ ]
- **Commit:** [ ]

---

### Entry 2: Generate the initial schema (kit prompt 02)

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

### Entry 3: Data layer (kit prompt 03, without the Flask part)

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

### Entry 4: Prove-it tests (kit prompt 04)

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
