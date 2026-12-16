# AI-usage log: House Checklist

This log is a graded part of CA2. It feeds the AI Fluency declaration (Delegation, Description, Discernment, Diligence). Add an entry every time AI does something meaningful for your project, including the times it got things wrong. Paste prompts **exactly** as you typed them.

## Tools I used

| Tool | Version or plan | What I used it for |
|---|---|---|
| Claude (claude.ai project, Claude Code) | Opus 5.5 | Data model review, schema, db.py, tests, the Flask app, the webhook, and the Week 3 review |
| Claude Haiku 5.5 (Claude Code) | Haiku 5.5 | Generating the first property inspection app scaffold from my spec (Week 3) |
| ChatGPT | GPT-6 | Reviewing the Week 3 scaffold for correctness, structure and security (9 Nov) |
| Google Gemini | Free version | Generating the Flask "hello world" app (Week 1, October) |

## Log entries

### Entry 1: Data model interview (kit prompt 01)

- **Date:** 2026-11-11
- **Tool:** Claude (claude.ai chat)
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
- **Task (why I used AI here):** I had a draft data model from the interview and the revised ERD (after speaking with Matt). I wanted a second pair of eyes to check it against the ERD and the Matt's guidance, and to help me write success criteria before building, as the brief asks.
- **Prompt (verbatim):** (this sums up several messages in one chat) "Read my draft data-model.md and the lecturer's revised ERD (House_Checklist_ERD_Revised_Lecturer_12Nov2026.pdf, page 1 only). Check the tables, fields and rules match, and add the lecturer's guidance: the surveyor table is also the login, and a Project Manager approves or sends back checklists. Then draft success criteria for the app. Also write a .gitignore that keeps the course materials out of my public repo."
- **What it produced:** revised `docs/data-model.md`, `docs/success-criteria.md`, root `.gitignore`
- **Decision:** Modified
- **Why:** The structure matched the ERD, but I made the call on how the inspection type is set: it comes from the property's stage (Pre Works stage gives a Pre Works checklist, Works Completed gives Post Works), and an admin moves the stage on by hand.
- **What I checked:** Read the data model against the ERD table by table, and checked the success criteria covered the attic journey end to end.
- **Decisions the AI made that I did not specify:** Eircodes stored in capitals with no space; RESTRICT on every delete (properties are archived, not deleted); four measures created automatically when a checklist starts.
- **Commit:** a32d89b "Add House Checklist data model, success criteria and AI-usage log"

---

### Entry 3: Generate the initial schema (kit prompt 02)

- **Date:** 2026-12-05
- **Tool:** Claude (Opus 5.5)
- **Task (why I used AI here):** turning my finished `docs/data-model.md` into SQL. I had decided the tables, rules and the delete rule myself.
- **Prompt (verbatim):** (this sums up my request; the agent worked from the kit prompt `prompts/02-schema.md`) "Follow prompts/02-schema.md. Write schema/001_initial.sql from my docs/data-model.md, Phase 1 tables only, with RESTRICT on every foreign key as my delete rule says."
- **What it produced:** `schema/001_initial.sql` with the six Phase 1 tables (app_user, scheme_property, house_checklist, checklist_measure, attic_insulation_area, photograph). RESTRICT on every foreign key.
- **Decision:** Accepted, after checking it field by field
- **Why:** Every table, field and rule matched my data model. The data model has more in it (later phases, notes), which is expected because the schema is Phase 1 only.
- **What I checked:** read it against docs/data-model.md field by field; ran `python tools/migrate.py app.db`; tried bad inserts with `tools/sql.py`; ran tools/check_db.py, and later added a UNIQUE rule on Eircode (003) and length limits (004) after its warnings.
- **Decisions the AI made that I did not specify:**
   - Only Phase 1 tables in 001. Cavity wall, EWI and internal insulation go in later numbered files (002 turned out to be the EWI webhook).
  - Table names in lower case with underscores (`app_user`, `scheme_property`...).
  - A database CHECK on the Eircode layout as well as the app's check.
  - `survey_date` defaults to today and must look like YYYY-MM-DD. `uploaded_at` defaults to the current time (UTC).
  - A Returned checklist's comment can't be blank or just spaces.
- **Commit:** 3fca2c5 "Add initial schema from data model (delete rule: RESTRICT)"

---

### Entry 4: Data layer (kit prompt 03, without the Flask part)

- **Date:** 2026-12-05
- **Tool:** Claude (Opus 5.5)
- **Task (why I used AI here):** writing `db.py`: one `get_connection()` with `PRAGMA foreign_keys = ON`, parameterised queries, and the business rules from my data model.
- **Prompt (verbatim):** (this sums up my request; the agent worked from the kit 'prompt 03-data-layer.md') "Follow prompt 03, but only the data layer for now, no Flask. Write db.py from my data model and schema: one get_connection() with foreign keys on, ? placeholders only, and the business rules from docs/data-model.md."
- **What it produced:** `db.py` with functions for users, properties, checklists, measures, attic areas, photos and the review workflow. Business rules raise `RuleError` with a message for the user; a blocked delete raises `InUseError`; "not found" returns None or False.
- **Decision:** Accepted
- **Why:** It followed the AGENTS.md rules (one connection function, no SQL built from strings) and every business rule in my data model has a function and a test. I agreed with the extra decisions it made below.
- **What I checked:** ran `python tools/check_db.py app.db --src .`; ran the tests
- **Decisions the AI made that I did not specify:**
  - The rules about who can do what are checked in `db.py`: each function takes the id of the user doing it.
  - Only the surveyor who started a checklist can change or submit it, not any surveyor.
  - A measure can't be switched from Applicable to Not Applicable while it still has areas or photos.
  - Photos can only be added to a measure marked Applicable.
  - Archived properties are hidden from the drop-down list and can't get a new checklist.
  - Approving replaces the review comment with the PM's optional approval comment.
  - `db.py` stores a password hash it is given; hashing happens in the web layer later.
  - Not wired into Flask yet: there is no app at the repo root on this branch.
- **Commit:** 44f69e5 "Add db.py data layer (PRAGMA on, parameterised queries, business rules)"

---

### Entry 5: Prove-it tests (kit prompt 04)

- **Date:** 2026-12-05
- **Tool:** Claude (Opus 5.5)
- **Task (why I used AI here):** one test per database rule and per business rule, each trying bad data.
- **Prompt (verbatim):** (this sums up my request; the agent worked from the kit prompt `prompts/04-prove-it-tests.md`) "Follow prompt 04. Write tests that try bad data against every rule in my schema and every business rule in docs/data-model.md, plus a test that data survives reopening the file."
- **What it produced:** `tests/test_constraints.py` (UNIQUE, CHECK, NOT NULL, foreign keys, RESTRICT, not found, persistence) and `tests/test_business_rules.py` (rules 1 to 8), sharing set-up in `tests/support.py`. 76 tests.
- **Decision:** Accepted
- **Why:** Each rule in my data model has a test that tries to break it, and all 76 passed. Since then the suite has grown to 113 as I added rules (Eircode, length limits, the web pages and the webhook).
- **What I checked:** ran `python -m unittest -v`, read the test names against my list of rules
- **Commit:** b883270 "Add constraint and business rule tests (76 tests)"

---

### Entry 6: First version of the web app (kit prompt 03, Flask part)

- **Date:** 2026-12-07
- **Tool:** Claude (Opus 5.5)
- **Task (why I used AI here):** building the Flask pages on top of `db.py`, so the app can be used and demoed, and so Week 6 has an interface to evaluate.
- **Prompt (verbatim):** (this sums up my request; the agent worked from the kit prompt `prompts/03-data-layer.md` and my docs) "Build a simple Flask app on top of db.py so I can use and demo it: log in as a surveyor or project manager, start a checklist, mark measures, add attic areas and photos, submit, and approve or return. Keep the design plain because I'll redesign it in Week 6."
- **What it produced:** `app.py`, `templates/`, `seed.py`, `requirements.txt`, `README.md`, `tests/test_web.py`, and three read functions added to `db.py`.
- **Decision:** Accepted for now. The layout will change in the Week 6 redesign.
- **Why:** The whole attic journey works for both roles and the tests pass, but I don't like how it looks, so I took "before" screenshots for Week 6.
- **What I checked:** ran it, logged in as each role, did the attic journey, restart test, ran the tests
- **Decisions the AI made that I did not specify:**
  - Logins use a signed cookie (Flask session). `SECRET_KEY` comes from the environment; without it a random key is made at start-up, so everyone is logged out when the app restarts.
  - Passwords hashed with Werkzeug's `generate_password_hash`.
  - Demo accounts `surveyor1@example.ie` and `pm1@example.ie`; `seed.py` asks for their password instead of storing it.
  - Photos saved in `instance/photos/` (kept out of Git), JPG or PNG only, up to 10 MB, under a random file name the app makes up.
  - A wrong role gets a "Not allowed" page (403).
  - The home page lists every property with its Pre and Post Works checklist; the PM also sees "Waiting for your review".
  - Plain HTML with a little CSS, kept simple on purpose so Week 6 can redesign it.
  - No CSRF protection on forms yet (for the Week 8 security work).
- **Commit:** d49379e "Add House Checklist Flask app (login, roles, attic journey, review)"

---

### Entry 7: Independent review of the Week 3 scaffold

- **Date:** 2026-11-09
- **Tool:** ChatGPT (GPT-6)
- **Task (why I used AI here):** The Week 3 brief asks for the AI-generated scaffold to be reviewed by a different model. Haiku wrote it, so I used ChatGPT to review it.
- **Prompt (verbatim):** I attached the scaffold as a zip and the specification, and wrote:

  ```text
  Review this Flask application for correctness, structure and security. List concrete problems with file and line. Do not rewrite it.
  ```

- **What it produced:** 8 findings with file, line and severity, a list of what was done well, and a priority order. No files changed.
- **Decision:** Accepted all 8 findings after checking, but lowered the severity of two.
- **Why:** Every finding was real when I checked it against the code. Rating debug mode and CSRF "High" was too much for an app that only runs on my laptop.
- **What I checked:** Each finding against commit 28b7464, line by line. Compared it with the later Claude Opus review in `docs/week03-review.md`.
- **Decisions the AI made that I did not specify:** It chose the severity levels and the priority order itself.
- **Commit:** [added later, with this log update]

---

### Entry 8: UNIQUE rule on Eircode

- **Date:** 2026-12-08
- **Tool:** Claude (Opus 5.5)
- **Task (why I used AI here):** `tools/check_db.py` warned that scheme_property had no UNIQUE rule. I decided the Eircode should be unique, because every Irish address has its own Eircode, so the same one twice means the same house was entered twice. I used AI to write the migration, the friendly error and the test.
- **Prompt (verbatim):**

  ```text
  Add a UNIQUE rule on eircode in scheme_property as a new migration, schema/003_unique_eircode.sql. In db.py, make add_property raise a RuleError with a clear message if the Eircode is already used, so the form shows it instead of crashing. Add a test for it. Don't change anything else.
  ```

- **What it produced:** `schema/003_unique_eircode.sql` (a UNIQUE index on eircode), a change to `add_property` in `db.py`, and one new test in `tests/test_business_rules.py`.
- **Decision:** Accepted
- **Why:** It did exactly what I asked and nothing else.
- **What I checked:** ran `python tools/migrate.py app.db` (003 applied), ran the tests (109 OK), ran `tools/check_db.py` (now shows "UNIQUE: eircode").
- **Decisions the AI made that I did not specify:** the error message names the Eircode and says to check the house isn't already in the scheme; the new test types the Eircode as "n37 ab12" to prove a copy written differently is still caught.
- **Commit:** 72ce87e "Add UNIQUE rule on Eircode after check_db warning"

---

### Entry 9: Length limits in the database

- **Date:** 2026-12-09
- **Tool:** Claude (Opus 5.5)
- **Task (why I used AI here):** The Week 5 lab checklist says fields with limits need a rule in the database. My length limits were only in `db.py`, so anything writing to the database directly would skip them. ChatGPT's Week 3 review pointed out the same gap in the scaffold.
- **Prompt (verbatim):**

  ```text
  The Week 5 lab checklist says fields with limits need a CHECK rule, but my text length limits are only in db.py (MAX_LENGTH). Add them to the database as a new migration, schema/004_length_limits.sql, using the same limits as db.py. Add tests that prove the database rejects a value that's too long even when it bypasses db.py. Make sure it works on my existing app.db. Don't change anything else, and tell me before you write anything if SQLite makes this awkward.
  ```

- **What it produced:** `schema/004_length_limits.sql` (triggers on four tables that refuse too-long text on insert and update) and four new tests in `tests/test_constraints.py`.
- **Decision:** Modified
- **Why:** The AI stopped and told me SQLite can't add a CHECK rule to a table that already exists. It gave me three options: triggers, rebuilding the tables, or leaving it. I chose triggers because they work on my existing database with the least risk. The downside is that check_db.py doesn't count them as CHECK rules.
- **What I checked:** the new tests fail without 004 and pass with it; ran `python tools/migrate.py app.db` (004 applied); ran the tests (113 OK); a 201-character address was refused with "Address must be 200 characters or fewer".
- **Decisions the AI made that I did not specify:** both insert and update are covered; the error messages use the same wording as the app; one test checks that db.py and the database list the same fields, so the two can't drift apart.
- **Commit:** a991c78 "Enforce text length limits in the database with triggers"

---

### Entry 10: Fix the submit rule and add photo delete (Week 6 review)

- **Date:** 2026-12-09
- **Tool:** Claude (Opus 5.5)
- **Task (why I used AI here):** My Week 6 heuristic review found two problems that need code, not just new templates: a checklist could be submitted with an Applicable attic and no attic area, and a wrong photo couldn't be deleted (which also locked the measure as Applicable). I fixed them before the redesign so the new templates have a delete to show.
- **Prompt (verbatim):**

  ```text
  Fix two problems from my Week 6 review. 1) Submitting a checklist must fail if Attic Insulation is Applicable but has no attic area, with a clear message; add this to the submit rule in db.py and to docs/data-model.md. 2) Let the surveyor delete a photo while the checklist is Draft or Returned: a db.py function, a route, a Delete button under each photo, and the image file removed too. Add tests for both. Don't change the page layout; that's for the redesign.
  ```

- **What it produced:** a new check in `submit_checklist` and a new `delete_photograph` in `db.py`; a `POST /photos/<id>/delete` route in `app.py`; a "Delete photo" button in `templates/checklist.html`; rule 5 and a "What I changed after testing" row in `docs/data-model.md`; 8 new tests.
- **Decision:** Accepted
- **Why:** It fixed both problems without changing the layout, and the new submit test fails on the old code and passes on the new.
- **What I checked:** ran the tests (121 OK); in the app, returned HC-0004 as the PM, then as the surveyor deleted its photo and uploaded a replacement.
- **Decisions the AI made that I did not specify:** the photo check runs before the attic area check, so a checklist missing both asks for the photo first; only the surveyor who started the checklist can delete its photos (a PM gets "not allowed"); the area check only covers attic for now, with a note that cavity, EWI and internal get the same check when they're built.
- **Commit:** 4398ed5 "Require an attic area before submit; let surveyors delete a photo (Week 6 review)"

---

### Entry 11: Draft the UI specification (Week 6)

- **Date:** 2026-12-09
- **Tool:** Claude (Opus 5.5)
- **Task (why I used AI here):** turning the Week 6 brief's example spec and my own ideas from the heuristic review into one checkable list, before asking for new templates. I'd already decided what to change, so I wanted help with the wording and with spotting which changes need code as well as templates.
- **Prompt (verbatim):**

  ```text
  Draft the UI specification for section 2 of docs/week06-ui-review.md. Start from the Week 6 brief's list, then add my ideas from section 1 of the review. Keep it short and specific enough that someone could check each line. Show it to me before saving.
  ```

- **What it produced:** section 2 of `docs/week06-ui-review.md`: 10 lines from the brief and 11 from my review, with the lines that need `app.py` or `db.py` changes marked *(code)*.
- **Decision:** Accepted
- **Why:** every idea from section 1 is in it, each line can be checked with a yes or no, and it adds "keep every route and form field name" from the brief's Step 3.
- **What I checked:** read it line by line against the brief's list and my "Ideas for the UI specification" before it was saved.
- **Decisions the AI made that I did not specify:** messages start with "Done:" or "Problem:" so they don't rely on colour; picking the photo's area from a list only covers Attic Insulation for now; a photo preview replaces my "bigger file name" option, and it needs a few lines of JavaScript; "colour for status and main action" was folded into the status pill and primary action lines; the area-or-caption rule is checked by the app, not just the form.
- **Commit:** 81cd37a "Week 6 UI specification and AI log Entry 11"

---

### Entry 12: Redesign the templates with Tailwind (Week 6)

- **Date:** 2026-12-09
- **Tool:** Claude (Opus 5.5)
- **Task (why I used AI here):** rewriting all the templates in Tailwind CSS from my UI specification (brief Step 3), plus the spec lines that need code. Restyling seven templates by hand would take far longer, and the spec gave the AI a checklist to work to.
- **Prompt (verbatim):**

  ```text
  Rewrite my Flask templates using Tailwind CSS, following the UI specification in section 2 of docs/week06-ui-review.md. Mobile-first and responsive. Use semantic HTML5 landmarks. Every form input must have an associated label. Status must be indicated by text as well as colour. Keep all existing routes and form field names unchanged. Also make the changes marked (code), with tests. Leave the help text as placeholders for me to write. Show me what you'll change before saving.
  ```

  Follow-ups after testing it: "yes i want that" (pick the area already when there's only one) and "make the "Add another photo" change." (fold the photo form away once a photo is added).

- **What it produced:** all 7 templates rewritten, and a new `templates/_ui.html` with the shared styles, status pill and help placeholders. In `app.py`: marking attic Applicable opens the area form, next-step messages, property shown on the attic form. In `db.py`: rule 9, a photo needs an Area or a Caption (also in `docs/data-model.md`). 11 new tests (132 in total), and a caption added to 10 older test steps that added a photo without one.
- **Decision:** Modified
- **Why:** it matched the spec and kept every route and field name, but testing it showed two things I wanted better: the Area drop-down started on "(none)" with only one area, and the full photo form stayed open after the first photo.
- **What I checked:** ran the tests on my machine; as a surveyor on HC-0004, marked attic Applicable, added an area and a photo, and checked the messages, the photo preview, the drop-down and "Add another photo".
- **Decisions the AI made that I did not specify:** Tailwind loads from a CDN (to swap for a built CSS file before the live site); shared styles in one file, `_ui.html`; "Add property" moved from the top bar to a blue button on the properties page; attic areas and properties are cards on every screen size; the selected Applicable button is dark grey with a ✓ so it doesn't compete with the blue Submit; Archive, Remove and Delete are red outlines; the photo form no longer keeps old values when the page is refreshed.
- **Commit:** 7d15665 "Tailwind redesign from the Week 6 UI spec, with AI log Entry 12"

---

### Entry 13: Follow-up changes while testing and re-scoring the redesign (Week 6)

- **Date:** 2026-12-09 and 2026-12-10
- **Tool:** Claude (Opus 5.5)
- **Task (why I used AI here):** fixing what I found while doing the accessibility checks and re-scoring the heuristics on the new design, and drafting sections 3 to 6 of the review from my results. I tested each change in the app before moving on.
- **Prompt (verbatim):** these came up in conversation rather than one prompt. My requests, in order, quoted exactly as I typed them in the chat, spelling included:

  ```text
  maybe it could be a slighlty biger boundry witdh?
  ok help me with the help text
  ok please do that   [block removing an area that has photos]
  yes i think it should have a photo as it is another attic really
  should the wording change if no photos for any area
  I don't think we should allow a surveyor to make changes after submit, but maybe should have a quesion when they press submit asking if they are happy to subkit?
  yes change it.   [rename the PM's "Move" button]
  Just noticed that it says Attic Insulation and then M2 in brackets - really I should be saying there - Area of the Attic rather than Attic Insulation. Also needs to be a value greater than 9 and a whole number. for existing depth also whole number and 0 is an option
  again they should be Area rather than insulation and whole number and 0 is an option
  do you think maybe it could let the user know after they have typed rather than waiting to find out when try to submit?
  ```

- **What it produced:** a thicker focus outline and darker hint text (`_ui.html`); my help text for each measure; business rule 10 (an area with photos can't be removed) and a stricter rule 5 (every attic area needs its own photo) in `db.py`; a confirm step before submit; "Change stage" button; migration 005 for whole-number areas, with new labels and rules shown under the boxes; a red border on a wrong value; sections 3 to 6 of `docs/week06-ui-review.md`; `data-model.md` updated. 141 tests.
- **Decision:** Modified
- **Why:** I asked for most of these myself after testing. I turned down two of the AI's suggestions: the PM marking which measures are planned (the surveyor keeps deciding), and help text on measuring depth (surveyors already know).
- **What I checked:** keyboard, contrast, landmarks, labels and 200% zoom on the new design; tried each change in the app (removing an area with a photo, submitting with an area missing its photo, a 9 and a 48.5 in the attic area, the red border); ran the tests; re-scored all ten heuristics myself.
- **Decisions the AI made that I did not specify:** renaming an area also renames its photos' labels; the submit message names every area missing a photo at once; the submit check is a fold-out panel, not a pop-up; the whole-number rules are database triggers as well as form rules; the rule text sits under each number box; the "got worse" point about the CDN needing internet in section 6 (I agreed with it).
- **Commit:** 96a9277 "Week 6 re-score (44/50) and AI log Entry 13" (the changes themselves: 6b92797, eea902b, 6861494, 240cbde, f907703, c3cffdb)

---

### Entry 14: Add the Cavity Wall Insulation section (Phase 2)

- **Date:** 2026-12-10
- **Tool:** Claude (Opus 5.5)
- **Task (why I used AI here):** building the cavity section the same way as the attic (database migration, forms, rules, tests). I gave it the questions from the paper survey form and decided the rules first.
- **Prompt (verbatim):**

  ```text
  Add the Cavity Wall Insulation section to the checklist, built the same way as the attic section, on branch feature/cavity. Each cavity area has: area name, "Area of cavity wall (m²)", cavity depth (mm), and three questions with Yes / No / N/A answers: core vents required, vent covers required, mechanical fans required, plus notes. Area and depth are whole numbers. Area must be more than 0, depth can be 0. Use a migration for the database rules. Same rules as attic: an Applicable cavity measure needs at least one area before submit, every area needs its own photo, and an area with photos can't be removed. Add help text and rule hints like the attic form, update data-model.md, and add tests.

  I mean did attic only have yes or no or did it also have n/a? if only yes or no then we should do the same for cavity

  Add a short help line at the top of the cavity wall area form and the attic area form explaining why the surveyor fills in an area: a house might have only one wall or attic type, but it can have more than one, especially with extensions, so each part is recorded as its own area with its own photo. Show me the wording before you save it.
  ```

- **What it produced:** migration 006 (new `cwi_area` table), cavity functions in `db.py`, cavity pages in `app.py`, new `templates/cavity_form.html`, cavity areas on the checklist page, a help line at the top of the attic and cavity forms, `data-model.md` updated, 20 new tests (161 in total).
- **Decision:** Modified
- **Why:** I changed the Yes / No / N/A answers to Yes / No to match the attic, and asked for a help line explaining why areas are recorded.
- **What I checked:** ran migration 006 on my app.db; ran the tests on my computer (161 OK); tried the cavity form in the app; checked the help text contrast (10.34).
- **Decisions the AI made that I did not specify:** the example area name "Front elevation"; the rule hints "Whole number, more than 0." and "Whole number, 0 or more."; marking cavity Applicable opens its form straight away, like attic; the database rules are CHECKs in the new table plus triggers for readable messages.
- **Commit:** 4169878 "Add Cavity Wall Insulation section and AI log Entry 14"

---

### Entry 15: Add the External Wall Insulation section (Phase 2)

- **Date:** 2026-12-10
- **Tool:** Claude (Opus 5.5)
- **Task (why I used AI here):** building the external wall section the same way as cavity (database migration, form, rules, tests). I agreed the questions, the number rule and the submit rules first.
- **Prompt (verbatim):**

  ```text
  Build the External Wall Insulation section the same way as the cavity section.
  Each external wall area has: area name, "Area of external wall (m²)", existing wall finish (Pebbledash, Render, Brick, Stone or Other), a description if Other, core vents required Yes/No stored as 1/0, and optional notes.
  Area is a whole number, more than 0, in a new migration 007 with readable messages like 006.
  Same three rules as attic and cavity: Applicable EWI needs at least one area to submit, every area needs its own photo, and an area with photos can't be removed.
  Use the cavity help line at the top of the form. Don't change the EWI approval webhook.
  Update the checklist page, docs/data-model.md and add tests.

  i think for all areas (attic, cavity etc) when the prompt text is given, we should add e.g. in front of it. and when we say something like this "Area of external wall (m²)" we should make it clear that we only mean for the wall or attic area that is mentioned above
  ```

- **What it produced:** migration 007 (new `ewi_area` table), external wall functions in `db.py`, external wall pages in `app.py`, new `templates/ewi_form.html`, external wall areas on the checklist page, `data-model.md` updated, 24 new tests (185 in total). After my second prompt: "e.g." in the example area names and "Area of this attic / cavity wall / external wall (m²)" labels with "Only the ... named above" hints on all three forms.
- **Decision:** Modified
- **Why:** I asked for "e.g." on the example names and for the area labels to make clear they mean only the area named above.
- **What I checked:** ran migration 007 on my app.db; ran the tests on my computer (185 OK); tried the external wall form in the app; checked the new labels and "e.g." text on 11 Dec.
- **Decisions the AI made that I did not specify:** if Other is changed to another finish, the Other description is thrown away; the finish is a set of radio buttons; the example area name "Front elevation"; the database rules are CHECKs in the new table plus triggers for readable messages.
- **Commit:** af12ba3 "Add External Wall Insulation section and AI log Entry 15"

---

### Entry 16: Add the Internal Wall Insulation section (Phase 3)

- **Date:** 2026-12-11
- **Tool:** Claude (Opus 5.5)
- **Task (why I used AI here):** building the internal wall section the same way as the external wall (database migration, form, rules, tests). I agreed the questions, the number rule and the submit rules first.
- **Prompt (verbatim):**

  ```text
  Build the Internal Wall Insulation section the same way as the external wall section.
  Each internal wall area has: area name (e.g. Back bedroom), "Area of this internal wall (m²)", core vents required, vent covers required and mechanical fans required (each Yes/No stored as 1/0), and optional notes.
  Area is a whole number, more than 0, in a new migration 008 with readable messages like 007.
  Same three rules as attic, cavity and external wall: Applicable internal needs at least one area to submit, every area needs its own photo, and an area with photos can't be removed.
  Use the cavity help line at the top of the form and the "Only the wall named above" hint under the area.
  Update the checklist page, docs/data-model.md and add tests.
  ```

- **What it produced:** migration 008 (new `internal_area` table), internal wall functions in `db.py`, internal wall pages in `app.py`, new `templates/internal_form.html`, internal wall areas on the checklist page, `data-model.md` updated, 20 new tests (205 in total).
- **Decision:** Accepted
- **Why:** it matched what I agreed: the same questions, number rule and submit rules as the other walls.
- **What I checked:** ran migration 008 on my app.db; ran the tests on my computer (205 OK); tried the internal wall form in the app; tried to submit without a photo of the area and it was refused, naming the area.
- **Decisions the AI made that I did not specify:** removed the "Area details for this measure come in a later version" message from the checklist page, since all four measures now have forms; changed one older test that relied on internal wall having no form; the database rules are CHECKs in the new table plus triggers for readable messages.
- **Commit:** b79eaef "Add Internal Wall Insulation section and AI log Entry 16"

---

### Entry 17: Review the interface and visual design (Week 8)

- **Date:** 2026-12-11
- **Tool:** OpenAI ChatGPT (GPT-6.2)
- **Task (why I used AI here):** a review of the House Checklist app's user interface, visual design and mobile usability, with recommendations in a Markdown file. I gave it my navy and teal brand colours, then a ZIP of the templates, app.py, db.py and requirements.txt (Claude built the ZIP from my repo; it left out the database, photos and credentials).
- **Prompt (verbatim):**

  ```text
  Thinking about my college app - how could I make it more visually appealing?

  Here are our brand colours. I want to use these

  It’s probably best if I give you some files – what specifically do you need

  Here's the ZIP with app.py, db.py, requirements.txt and all 11 templates, folder layout kept. There's no static/ folder because Tailwind loads from a CDN link in base.html and the app has no images or icons. No credentials are in the files. Please review based on the above and make some suggestions. Don't do anything but create a md file with your suggestions

  Could you give me a zip file with visuals of what you think the app would look like.
  ```

- **What it produced:** docs/week08-ui-review-chatgpt.md: a colour palette built on navy #0F276B and teal #0FAC8D, advice for each screen, readiness states that follow the submit rules, a six-phase plan and checks to run before merging. No app files were changed. Then a ZIP of mock-up screens (7 phone, 1 desktop) as PNGs and HTML; the PNGs are kept in docs/week08-mockups/.
- **Decision:** Accepted
- **Why:** it keeps the routes, field names, rules and workflow as they are, and phase 5 covers my parked "what's left to do" idea. I'm using the mock-ups as a visual guide only: they change my agreed help text and add things I didn't ask for (a separate photo page, a search box, a "Review checklist" button), so I'm not copying those.
- **What I checked:** asked Claude (Opus 5.5) to check it against my code. The submit rules it describes match db.submit_checklist, and its contrast figures are right (teal on white 2.87:1 fails, navy on white 13.8:1), so buttons stay navy and teal is only for accents.
- **Decisions the AI made that I did not specify:** extra colours beyond my two brand colours (pale navy, pale teal, page background, text greys); the order of the six phases; suggesting a feature/ui-redesign branch.
- **Commit:** 215063f "Add ChatGPT UI review and AI log Entry 17"

---

### Entry 18: UI redesign Phase 1: brand colours, header and login (Week 8)

- **Date:** 2026-12-11
- **Tool:** Claude (Opus 5.5)
- **Task (why I used AI here):** applying Phase 1 of the ChatGPT UI review (Entry 17): my brand colours, a navy header and a new login page, without changing how the app works.
- **Prompt (verbatim):**

  ```text
  Start Phase 1 of the ChatGPT UI review on feature/ui-redesign.
  Add the navy #0F276B and teal #0FAC8D brand colours (plus the review's pale and text colours) in one place, and update the shared styles in _ui.html to use them: navy buttons with white text, teal only for accents.
  Give base.html a compact navy header with the app name, keeping the account name, role and Log out.
  Restyle login.html as a centred card with "Retrofit property inspections" under the name.
  Don't change routes, field names, rules or wording. Run the tests and show me before and after screenshots.
  ```

- **What it produced:** brand colours defined once in templates/base.html; navy buttons, links and headings and a pale teal chosen button in templates/_ui.html; navy header with a teal line; centred login card in templates/login.html. Before and after screenshots in docs/portfolio/img/.
- **Decision:** Accepted
- **Why:** it matched my prompt and the colours pass contrast checks. The other pages still have their old grey and blue classes, which come in Phases 2 and 3.
- **What I checked:** the tests (205 OK); restarted the app and looked at the login, properties and checklist pages; compared the before and after screenshots at phone and desktop width.
- **Decisions the AI made that I did not specify:** a darker navy (#0A1B4D) for hover; colour names such as brand-navy and brand-teal; a white focus ring on the navy header; the Log out button outlined in white; a teal line on top of the login card.
- **Commit:** 5fdad5f "UI redesign Phase 1: brand colours, navy header, login card, mock-ups and AI log Entry 18"

---

### Entry 19: UI redesign Phase 2: property cards (Week 8)

- **Date:** 2026-12-16
- **Tool:** Claude (Opus 5.5)
- **Task (why I used AI here):** applying Phase 2 of the ChatGPT UI review: restyling the property cards with my brand colours and making the checklist status links look clickable.
- **Prompt (verbatim):**

  ```text
  Start Phase 2 of the ChatGPT UI review on feature/ui-redesign.
  Restyle the property cards in index.html using the Phase 1 brand colours: reference in navy, address and Eircode below, the stage on its own line, then a thin divider above the Pre Works / Post Works row.
  Make the checklist status links look clickable (a › after the status, like the mock-up) without making the whole card a link.
  Swap the remaining old grey and blue classes in index.html, property_form.html and error.html for the brand ones.
  Keep the PM "Waiting for your review" section, Add property, Change stage and Archive exactly as they work now. No search box.
  Don't change routes, field names, rules or wording. Run the tests and show me before and after screenshots.
  ```

- **What it produced:** templates/index.html (navy reference, Eircode under the address, stage on its own line, divider above Pre Works / Post Works, "Draft ›" style links); templates/_ui.html (the status pill can add a ›); templates/property_form.html (brand grey). error.html had no old colours. Before and after screenshots in docs/portfolio/img/.
- **Decision:** Modified
- **Why:** while checking it I saw the submit line on the checklist page listed all four area types, which suggests a house needs every insulation type. I changed it to say only Applicable measures need sections and photos. I also decided to rename "area" to "section" for the part of the house, so "area" only means the m² figure (next step).
- **What I checked:** the tests (205 OK); restarted the app and looked at the properties page as surveyor and PM; compared before and after screenshots at phone and desktop width.
- **Decisions the AI made that I did not specify:** changed _ui.html for the ›; the › is hidden from screen readers (they already hear "open Pre Works checklist"); stage value in bold navy; pale navy divider; pills darken slightly on hover; suggested the word "section".
- **Commit:** ab95309 "UI redesign Phase 2: property cards, submit line for Applicable only, and AI log Entry 19"

---

### Entry 20: Rename "area" to "section" (Week 8)

- **Date:** 2026-12-16
- **Tool:** Claude (Opus 5.5)
- **Task (why I used AI here):** "area" meant two things on the same form: a part of the house (Main attic) and the m² figure. I decided to call the part of the house a "section" and keep "area" for the m² only. The word appears in many places, so I asked the AI to change them all and update the tests.
- **Prompt (verbatim):**

  ```text
  Rename "area" to "section" everywhere the user sees it, when it means a part of the house (e.g. Main attic, Back bedroom): the four forms, the checklist page, the photo dropdown, the help text, flash messages and error messages.
  Keep "area" only for the m² measurement, e.g. "Area of this section (m²)".
  Don't change the database, table names, field names or routes. Update the tests that check those messages, and show me every changed sentence before and after so I can check the wording.
  ```

- **What it produced:** new wording in templates/_ui.html, the four area forms, templates/checklist.html, app.py (green messages) and db.py (red messages and field names in length messages); 14 test checks updated in tests/test_web.py and tests/test_business_rules.py; a before and after list of every changed sentence.
- **Decision:** Accepted
- **Why:** the before and after list read well, and the m² labels still say "area".
- **What I checked:** read the before and after list; the tests (205 OK); restarted the app and looked at the forms and the checklist page.
- **Decisions the AI made that I did not specify:** the m² label is now the same on all four forms ("Area of this section (m²)"); "a Section" instead of "an Area" in the photo message; code comments and docs/data-model.md left alone; the database's own back-up messages still say "Area name" because changing them needs a new migration.
- **Commit:** 74c3fbb "Rename area to section in everything the user sees, and AI log Entry 20"

---

### Entry 21: UI redesign Phase 3: section forms and summaries (Week 8)

- **Date:** 2026-12-16
- **Tool:** Claude (Opus 5.5)
- **Task (why I used AI here):** applying Phase 3 of the ChatGPT UI review: grouping the four section forms into boxes, one style for every Yes/No answer, and easier-to-read section summaries on the checklist page.
- **Prompt (verbatim):**

  ```text
  Start Phase 3 of the ChatGPT UI review on feature/ui-redesign.
  On the four section forms (attic, cavity wall, external wall, internal wall), group the fields into white boxes with navy headings: "Section and measurements", "Ventilation" (attic: "Ventilation and associated works"), the existing wall finish on the external wall form, and "Notes (optional)".
  Make the Yes/No questions and the external wall finish choices one shared style: pale teal with a navy border when picked, white with a grey border when not, keeping the real radio buttons.
  On the checklist page, make the section summaries easier to read: the m² and mm figures bigger in navy, and the Yes/No answers as small labelled rows. Keep Edit and Remove as they are.
  Swap the remaining old grey and blue classes in those five templates for the brand ones.
  Don't change routes, field names, rules or wording, and don't pre-pick any answers. Run the tests and show me before and after screenshots.
  ```

- **What it produced:** shared box, answer style, Yes/No question and summary pieces in templates/_ui.html; the four section forms grouped into "Section and measurements", "Ventilation" (attic: "Ventilation and associated works"), "Existing wall finish" and "Notes (optional)" boxes; big navy m² and mm figures and Yes/No rows in the section summaries in templates/checklist.html; no old grey or blue colours left in those five templates. Before and after screenshots in docs/portfolio/img/.
- **Decision:** Accepted
- **Why:** it matched my prompt, nothing is pre-picked, and the field names and wording are unchanged.
- **What I checked:** ran the tests on my computer (205 OK); restarted the app and looked at the checklist page and the section forms; compared before and after screenshots.
- **Decisions the AI made that I did not specify:** shared pieces in _ui.html so the Yes/No code is written once; wall finish choices 3 per row instead of 5 on wider screens; help line in a pale navy panel and the page title no longer in a white card; photo upload and Submit confirm box in brand colours. It also spotted that the attic edit form shows "55.0" instead of "55" (not changed).
- **Commit:** 1c4d7dd "UI redesign Phase 3: section forms in boxes, shared Yes/No style, clearer summaries, and AI log Entry 21"

---

### Entry 22: UI redesign Phase 4: collapsible measures and clearer wording (Week 8)

- **Date:** 2026-12-16
- **Tool:** Claude (Opus 5.5)
- **Task (why I used AI here):** applying Phase 4 of the ChatGPT UI review: each measure on the checklist page as a box that opens and closes, and going back to the same measure after saving. Then rewording three messages I found clunky while testing it.
- **Prompt 1 (verbatim):**

  ```text
  Phase 4: make each measure on the checklist page a collapsible box (details/summary) that shows the measure name and its Applicable/Not Applicable answer when closed. After saving or removing a section, uploading or deleting a photo, or changing applicability, take me back to that same measure, opened, instead of the top of the page.
  ```

- **Prompt 2 (sent with screenshots of the four messages; typos corrected):**

  ```text
  Clunky wording about adding a photo.  I'm not sure if I like the word "now" as shown in image. Maybe change to say that they should request the PM to return the completed survey to them if there are changes they really need to make. Otherwise the PM will decide.
  ```

  Claude suggested new wording for each; I replied "That's all ok."
- **What it produced:** each measure in templates/checklist.html is now a box (details/summary) showing the measure name and its answer; app.py sends you back to that measure, opened, after saving, removing, uploading, deleting or changing applicability; the Done/Problem message shows inside that measure; Back and Cancel on the four section forms go to the measure too. New wording: "Each [attic / cavity wall / external wall / internal wall] section needs its own photo. Missing a photo: ... When you add a photo, pick its section in the Section box." (db.py); "(now: ...)" removed; Submit confirm now says "After this, only the Project Manager can send it back for changes. If you need to change something, ask them to return it to you." 4 new tests (209).
- **Decision:** Accepted
- **Why:** it matched my prompt, and I agreed the new wording before it was changed.
- **What I checked:** ran the tests on my computer (209 OK); ran the app and tried saving, removing and adding photos; read the new messages.
- **Decisions the AI made that I did not specify:** which measures start open (surveyor: any not marked yet; Project Manager: every Applicable one); moving the Done/Problem message into the opened measure so it isn't out of sight at the top; the answer as a small coloured label on each box (Not Assessed amber) with a ▾ arrow; removing the separate "Applicability:" line on the Project Manager's view because the box heading shows it. It also found that saving the attic edit form without changing anything is refused, because the area shows as "48.0" (not changed yet).
- **Commit:** cb5cc87 "UI redesign Phase 4: collapsible measures, back to the same measure after saving, clearer wording, and AI log Entry 22"

---

### Entry 23: Fix the attic edit form refusing unchanged numbers (Week 8)

- **Date:** 2026-12-16
- **Tool:** Claude (Opus 5.5)
- **Task (why I used AI here):** fixing a bug Claude found while testing Phase 4: the attic edit form showed the area as "48.0", so saving it without changing anything was refused as not a whole number.
- **Prompt (verbatim, a reply to Claude offering to fix the bug):**

  ```text
  yes fix that bug
  ```

- **What it produced:** app.py: the four section edit forms now fill in their numbers with a new form_from_record() helper, which shows a whole number without the .0. One new test that fails before the fix and passes after (210).
- **Decision:** Accepted
- **Why:** it fixes the bug without changing the database or the whole-number rule.
- **What I checked:** ran the tests on my computer (210 OK); opened an attic section's Edit page, checked the area showed without .0, and saved it unchanged.
- **Decisions the AI made that I did not specify:** used the same helper for all four section edit forms, not only the attic one (only the attic stores its areas as decimals, so the others look the same as before).
- **Commit:** 9ab6baa "Fix attic edit form refusing unchanged whole numbers, and AI log Entry 23"

---

### Entry 24: UI redesign Phase 5: what's left to do, and a status on each measure (Week 8)

- **Date:** 2026-12-16
- **Tool:** Claude (Opus 5.5)
- **Task (why I used AI here):** this applies Phase 5 of the ChatGPT UI review, which is also my parked idea from Week 6: a list of what's still stopping the submit, and the confirm box only once nothing is missing. It had to follow the submit rules exactly.
- **Prompt (verbatim; Claude suggested it and I pasted it back unchanged):**

  ```text
  Phase 5: on the checklist page, add a "What's left to do" list above Submit that names everything still stopping the submit (measures not marked yet, Applicable measures with no sections, sections with no photo of their own, Applicable measures with no photo), each with a link that opens that measure. Only show the Submit confirm box once nothing is left. Also show a status on each measure heading: Not marked yet, Something missing, or Ready. The list must follow exactly the same rules as submit_checklist, so make submit_checklist use the same check instead of keeping two copies. Add tests.
  ```

- **What it produced:** db.py has a new whats_left() that lists everything still stopping the submit. submit_checklist now uses it and keeps its old messages word for word. In templates/checklist.html there's a "What's left to do" list above Submit, and each line links to and opens its measure. Once the list is empty the page shows "Ready to submit" and the confirm box. There's a new readiness label in _ui.html (Not marked yet / Something missing / Ready). I added 10 new tests, including one that checks the list and Submit agree in six different states, and changed one old test (the confirm box test now uses a complete checklist). 220 tests in total.
- **Decision:** Accepted
- **Why:** it does what I asked, and because there's now only one copy of the rules, the list can't disagree with the Submit button.
- **What I checked:** I ran the tests on my computer (220 OK), then ran the app and looked at the list, the links and the statuses.
- **Decisions the AI made that I did not specify:** the statuses only show to the surveyor while they can still edit, so the Project Manager's view is unchanged. "Not marked yet" replaces the amber "Not Assessed" label rather than showing both. The list follows the order of the measures on the page, and inside each measure it goes mark, then section, then photos. The colours are green with a ✓ for Ready, red for Something missing, and amber for Not marked yet. An Applicable measure with no section and no photo shows two lines (add a section, add a photo), because those are two separate submit rules.
- **Commit:** (filled in after the commit)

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
