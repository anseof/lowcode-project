# Success criteria: House Checklist App

> Written 5 December 2026, before building. These are the criteria I set at the start; the final write-up says which were met.
> The app is modelled on a real residential retrofit inspection process and uses invented data only.

## Must have (the app is a success if all of these are true)

1. **Login and two roles.** A Surveyor and a Project Manager can log in with their own accounts. Each sees only the actions for their role. Passwords are stored hashed.
2. **Properties.** A Project Manager can add a property (with a valid Eircode) and move its stage on. A Surveyor cannot.
3. **Starting a checklist.** A Surveyor can start a checklist on a property. The app sets Pre Works or Post Works from the property's stage, and refuses when the stage is Ready for Works or Works in Progress. A property can't have two checklists of the same type.
4. **Attic, end to end.** On a checklist, the Surveyor marks each measure Applicable or Not Applicable. Under an Applicable attic measure they can add one or more attic areas with all required fields, and upload photos.
5. **Submit rule.** Submitting is refused until every measure is marked, and every Applicable measure has at least one photo. Drafts can be saved incomplete.
6. **Review workflow.** A Project Manager can Approve a submitted checklist, or Return it with a comment. A Returned checklist can be fixed and resubmitted. An Approved one can't be edited.
7. **Data is safe.** Data survives a restart. The database rejects bad data (missing required fields, invalid status, duplicate checklist, negative measurements), and the foreign keys are on.
8. **Tests.** A pytest suite covers every business rule above and every database constraint. It passes.
9. **Invented data only.** The seed data and photos are made up. No real homeowner names, addresses, Eircodes or client photos.
10. **Course pipeline.** The app is lint clean (Ruff), Bandit has no unresolved HIGH findings, it runs in Docker and it is live on a public HTTPS URL.

## Should have

11. Cavity Wall Insulation built the same way as attic, with areas, photos and tests.
12. A Project Manager dashboard lists checklists waiting for review.

## Could have (only if time allows)

13. External Wall Insulation and Internal Wall Insulation / Drylining measures.
14. A printable summary of an approved checklist.

## Out of scope

- Everything on page 2 of the ERD (General Checklist, Heat Pump, Rooms, Radiators, Fans, Ventilation).
- Real client data, email notifications, and offline use on site.

## How I will check

| # | Evidence |
|---|---|
| 1–7 | A test for each rule in `tests/`, plus a live demo at the public URL |
| 8 | `pytest` output |
| 9 | `app/seed.py` and the photo files, reviewed by hand |
| 10 | `ruff check .`, `security/` before/after scans, `docker compose up`, the URL in README.md |
