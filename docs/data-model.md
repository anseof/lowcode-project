# Data model: House Checklist App

> Revised 5 December 2026 from the 12 November ERD agreed with Dr Lemon (`House_Checklist_ERD_Revised_Lecturer_12Nov2026.pdf`, page 1, "proposed college scope") and the decisions below.
> The app is modelled on a real residential retrofit inspection process. All data in it is invented: no real homeowners, addresses, Eircodes or client photos.

## The app in one sentence

Surveyors record Pre Works and Post Works inspection checklists for properties in a residential retrofit scheme, with measurements and photographs for each insulation measure, and a Project Manager reviews each checklist and approves it or sends it back.

## Build order

1. **Phase 1 (build and test end to end first):** users and login, Scheme Property, House Checklist with the review workflow, Checklist Measure, Attic Insulation Area, Photograph.
2. **Phase 2 (same pattern as attic):** Cavity Wall Insulation Area.
3. **Phase 3 (if time allows):** External Wall Insulation Area, Internal Wall Insulation / Drylining Area.

Two measures done well beats four half-done.

## Entities (the things the app stores)

| Entity | One row means... | Phase |
|---|---|---|
| App User | one person who logs in, either a Surveyor or a Project Manager | 1 |
| Scheme Property | one house in the retrofit scheme, identified by its Property Reference | 1 |
| House Checklist | one inspection of one property, either Pre Works or Post Works | 1 |
| Checklist Measure | one of the four measures on one checklist, marked Applicable or Not Applicable | 1 |
| Attic Insulation Area | one attic space inspected under an applicable attic measure | 1 |
| Photograph | one photo evidencing one applicable measure on a checklist | 1 |
| CWI Area | one wall area inspected under an applicable cavity wall measure | 2 |
| EWI Area | one external elevation inspected under an applicable EWI measure | 3 |
| Internal Insulation Area | one internal wall area for internal insulation / drylining | 3 |

## Fields

### App User (Phase 1)

| Field | Type | Required? | Rules (constraints) | Example |
|---|---|---|---|---|
| user_id | INTEGER | yes | PRIMARY KEY, generated automatically | 1 |
| user_name | TEXT | yes | NOT NULL | Aoife Test |
| email | TEXT | yes | NOT NULL, UNIQUE. Used to log in | surveyor1@example.ie |
| password_hash | TEXT | yes | NOT NULL. Only the hash is stored, never the password | (hash) |
| staff_id | TEXT | no | UNIQUE if entered | ST-204 |
| role | TEXT | yes | NOT NULL, CHECK one of: Surveyor, Project Manager | Surveyor |

The Project Manager is also the admin: they add properties and move a property's stage on.

### Scheme Property (Phase 1)

| Field | Type | Required? | Rules (constraints) | Example |
|---|---|---|---|---|
| property_reference | TEXT | yes | PRIMARY KEY, must never repeat | HC-0001 |
| homeowner_name | TEXT | yes | NOT NULL (invented names only) | Mary Testperson |
| address | TEXT | yes | NOT NULL | 12 Sample Street, Athlone |
| eircode | TEXT | yes | NOT NULL. Stored in capitals without the space. Standard layout: a 3-character routing key (a letter and two digits, or D6W) then 4 letters/digits. The app tidies what the PM types and checks the layout on save | N37AB12 |
| project_manager | TEXT | no | optional | Ciaran Byrne |
| current_stage | TEXT | yes | NOT NULL, DEFAULT 'Pre Works', CHECK one of: Pre Works, Ready for Works, Works in Progress, Works Completed | Pre Works |
| is_archived | INTEGER | yes | NOT NULL, DEFAULT 0, CHECK 0 or 1. Lets a property leave the active programme without deleting its history (see the delete rule) | 0 |

Surveyors choose a property from a drop-down list. Only the Project Manager enters or edits property details and moves `current_stage` on.

### House Checklist (Phase 1)

| Field | Type | Required? | Rules (constraints) | Example |
|---|---|---|---|---|
| checklist_id | INTEGER | yes | PRIMARY KEY, generated automatically | 1 |
| property_reference | TEXT | yes | NOT NULL, FOREIGN KEY to Scheme Property | HC-0001 |
| surveyor_id | INTEGER | yes | NOT NULL, FOREIGN KEY to App User | 1 |
| reviewer_id | INTEGER | no | FOREIGN KEY to App User. Set when a Project Manager approves or returns it | 2 |
| inspection_type | TEXT | yes | NOT NULL, CHECK one of: Pre Works, Post Works. Set by the app from the property's stage, never typed | Pre Works |
| survey_date | TEXT | yes | NOT NULL, `YYYY-MM-DD`, recorded automatically when the checklist is started | 2026-11-11 |
| status | TEXT | yes | NOT NULL, DEFAULT 'Draft', CHECK one of: Draft, Submitted, Approved, Returned | Draft |
| review_comments | TEXT | no | Required when status is Returned (CHECK) | Photo of attic hatch missing |

Table-level rules:
- UNIQUE (property_reference, inspection_type): one Pre Works and one Post Works checklist per property.
- CHECK: if status is Returned, review_comments is not empty.
- CHECK: if status is Approved or Returned, reviewer_id is not NULL.

### Checklist Measure (Phase 1)

| Field | Type | Required? | Rules (constraints) | Example |
|---|---|---|---|---|
| checklist_measure_id | INTEGER | yes | PRIMARY KEY | 1 |
| checklist_id | INTEGER | yes | NOT NULL, FOREIGN KEY to House Checklist | 1 |
| measure | TEXT | yes | NOT NULL, CHECK one of: Attic Insulation, Cavity Wall Insulation, External Wall Insulation, Internal Wall Insulation | Attic Insulation |
| applicability | TEXT | yes | NOT NULL, DEFAULT 'Not Assessed', CHECK one of: Not Assessed, Applicable, Not Applicable | Applicable |

Table-level rule: UNIQUE (checklist_id, measure). All four rows are created automatically when a checklist is started, so a missing row never means "not considered".

### Attic Insulation Area (Phase 1)

| Field | Type | Required? | Rules (constraints) | Example |
|---|---|---|---|---|
| attic_area_id | INTEGER | yes | PRIMARY KEY | 1 |
| checklist_measure_id | INTEGER | yes | NOT NULL, FOREIGN KEY to Checklist Measure | 1 |
| area_name | TEXT | yes | NOT NULL | Main attic |
| attic_insulation_m2 | REAL | yes | NOT NULL, CHECK > 0; whole number, 10 or more (005). Shown as "Area of this attic (m²)" | 48 |
| existing_attic_depth_mm | INTEGER | yes | NOT NULL, CHECK >= 0; whole number (005) | 100 |
| roof_vents_required | INTEGER | yes | NOT NULL, CHECK 0 or 1 (No/Yes) | 1 |
| soffit_vents_required | INTEGER | yes | NOT NULL, CHECK 0 or 1 | 0 |
| sloping_ceiling_insulation_m2 | REAL | no | CHECK >= 0 if entered; whole number (005). Shown as "Sloping ceiling area" | 6 |
| tiles_to_be_lifted | INTEGER | yes | NOT NULL, CHECK 0 or 1 | 0 |
| flat_roof_insulation_m2 | REAL | no | CHECK >= 0 if entered; whole number (005). Shown as "Flat roof area" | |
| attic_hatch_to_be_cut | INTEGER | yes | NOT NULL, CHECK 0 or 1 | 1 |
| attic_notes | TEXT | no | | Hatch too small for access |

### Photograph (Phase 1)

| Field | Type | Required? | Rules (constraints) | Example |
|---|---|---|---|---|
| photograph_id | INTEGER | yes | PRIMARY KEY | 1 |
| checklist_measure_id | INTEGER | yes | NOT NULL, FOREIGN KEY to Checklist Measure | 1 |
| file_location | TEXT | yes | NOT NULL, UNIQUE. Path of the stored image file | photos/HC-0001/1/attic-1.jpg |
| area_label | TEXT | no | which area the photo shows. Area or caption is required (rule 9) | Main attic |
| photo_caption | TEXT | no | Area or caption is required (rule 9) | Existing insulation depth |
| uploaded_at | TEXT | yes | NOT NULL, ISO timestamp set automatically | 2026-11-11T10:42:00Z |

Photos link to the measure, not to a single area. A photo names its area through `area_label`. Since Week 6, every attic area needs at least one photo labelled with its name before submit (rule 5). Cavity wall, external wall and internal wall areas follow the same rule.

### CWI Area (Phase 2, same pattern as attic; table `cwi_area`, migration 006)

| Field | Type | Required? | Rules (constraints) | Example |
|---|---|---|---|---|
| cwi_area_id | INTEGER | yes | PRIMARY KEY | 1 |
| checklist_measure_id | INTEGER | yes | NOT NULL, FOREIGN KEY to Checklist Measure (RESTRICT) | 2 |
| area_name | TEXT | yes | NOT NULL, 100 characters or fewer | Front elevation |
| cavity_insulation_m2 | INTEGER | yes | NOT NULL, whole number, more than 0. Shown as "Area of this cavity wall (m²)" | 35 |
| cavity_depth_mm | INTEGER | yes | NOT NULL, whole number, 0 or more | 50 |
| cavity_core_vents_required | INTEGER | yes | NOT NULL, CHECK 0 or 1 (No/Yes) | 1 |
| cavity_vent_covers_required | INTEGER | yes | NOT NULL, CHECK 0 or 1 | 0 |
| cavity_mechanical_fans_required | INTEGER | yes | NOT NULL, CHECK 0 or 1 | 0 |
| cavity_notes | TEXT | no | 1000 characters or fewer | Rear wall rendered |

The three questions are Yes or No, stored as 1 or 0 like the attic's (the paper form also has N/A, but I kept it the same as attic). Because this is a new table, the rules are CHECKs in the table itself; triggers repeat the number and length rules with messages a surveyor can read.

### EWI Area (Phase 3, same pattern as cavity; table `ewi_area`, migration 007)

| Field | Type | Required? | Rules (constraints) | Example |
|---|---|---|---|---|
| ewi_area_id | INTEGER | yes | PRIMARY KEY | 1 |
| checklist_measure_id | INTEGER | yes | NOT NULL, FOREIGN KEY to Checklist Measure (RESTRICT) | 3 |
| area_name | TEXT | yes | NOT NULL, 100 characters or fewer | Front elevation |
| external_insulation_m2 | INTEGER | yes | NOT NULL, whole number, more than 0. Shown as "Area of this external wall (m²)" | 60 |
| existing_external_wall_finish | TEXT | yes | NOT NULL, CHECK one of: Pebbledash, Render, Brick, Stone, Other | Pebbledash |
| other_external_wall_finish | TEXT | when finish is Other | CHECK: required when the finish is Other; 100 characters or fewer. Cleared if the finish is changed away from Other | Timber cladding |
| external_core_vents_required | INTEGER | yes | NOT NULL, CHECK 0 or 1 (No/Yes) | 1 |
| external_insulation_notes | TEXT | no | 1000 characters or fewer | Satellite dish on gable |

Core vents is Yes or No, stored as 1 or 0 like the attic and cavity. This is a new table, separate from `ewi_approval` (migration 002, the CA1 webhook), which is unchanged.

### Internal Insulation Area (Phase 3, same pattern as cavity; table `internal_area`, migration 008)

| Field | Type | Required? | Rules (constraints) | Example |
|---|---|---|---|---|
| internal_area_id | INTEGER | yes | PRIMARY KEY | 1 |
| checklist_measure_id | INTEGER | yes | NOT NULL, FOREIGN KEY to Checklist Measure (RESTRICT) | 4 |
| area_name | TEXT | yes | NOT NULL, 100 characters or fewer | Back bedroom |
| internal_insulation_m2 | INTEGER | yes | NOT NULL, whole number, more than 0. Shown as "Area of this internal wall (m²)" | 20 |
| internal_core_vents_required | INTEGER | yes | NOT NULL, CHECK 0 or 1 (No/Yes) | 1 |
| internal_vent_covers_required | INTEGER | yes | NOT NULL, CHECK 0 or 1 | 0 |
| internal_mechanical_fans_required | INTEGER | yes | NOT NULL, CHECK 0 or 1 | 1 |
| internal_insulation_notes | TEXT | no | 1000 characters or fewer | Damp patch by window |

The three questions are Yes or No, stored as 1 or 0 like the cavity's. The area was planned as REAL; it's a whole number like the other walls (my decision, 11 Dec).

## Business rules (enforced in the app, each with a test)

1. **Inspection type comes from the property's stage.** Stage Pre Works gives a Pre Works checklist. Stage Works Completed gives a Post Works checklist. At Ready for Works or Works in Progress, starting a checklist is refused.
2. Only a Project Manager can add a property or move its stage on.
3. Only a Surveyor can start, edit and submit a checklist, and only while it is Draft or Returned.
4. A checklist can be saved as Draft with sections incomplete.
5. **Submit** (Draft or Returned to Submitted) is refused unless every measure is marked Applicable or Not Applicable, every Applicable measure has at least one photograph, an Applicable Attic Insulation, Cavity Wall Insulation, External Wall Insulation or Internal Wall Insulation has at least one area, and every attic, cavity wall, external wall and internal wall area has at least one photo labelled with its name (the attic checks were added during Week 6, cavity and external wall on 10 Dec, internal wall on 11 Dec). While a checklist is Draft or Returned, the surveyor can delete a wrong photo.
6. Areas can only be added under a measure that is Applicable, and only of the matching type (attic areas under Attic Insulation, cavity wall areas under Cavity Wall Insulation, external wall areas under External Wall Insulation, internal wall areas under Internal Wall Insulation).
7. Only a Project Manager can **Approve** or **Return** a Submitted checklist. Returning needs a comment. A Returned checklist goes back to the surveyor to fix and resubmit, not a new checklist.
8. An Approved checklist cannot be edited.
9. Every photo needs an Area or a Caption (or both), so it says what it shows. A photo with both blank is refused (added in the Week 6 redesign).
10. An attic, cavity wall, external wall or internal wall area can't be removed while any photo is labelled with its name: delete those photos first. Renaming an area renames the label on its photos too (added after testing the Week 6 redesign).

## Relationships

- One Scheme Property has zero to many House Checklists (at most one of each inspection type). Each House Checklist belongs to exactly one property.
- One App User (Surveyor) carries out zero to many House Checklists. Each checklist has exactly one surveyor.
- One App User (Project Manager) reviews zero to many House Checklists. Each checklist has zero or one reviewer.
- One House Checklist has exactly four Checklist Measures, one per measure.
- One Checklist Measure has zero to many areas of its own type, and zero to many Photographs.

## The delete rule (my decision, with my reason)

If someone deletes a Scheme Property that still has House Checklists:

- [x] **RESTRICT**: block the delete. The Scheme Property stays until its House Checklists are dealt with.
- [ ] **CASCADE**: delete the House Checklists too, silently.
- [ ] **SET NULL**: keep the House Checklists but empty their link.

**I chose:** RESTRICT

**Because:** The House Checklists hold important inspection records, including measurements, surveyor findings and photographic evidence of each property's condition before and after retrofit works. Deleting a property and everything attached to it could permanently lose information needed for quality assurance, reporting or resolving issues later. Project managers, surveyors and administrators would be concerned if these records were accidentally deleted. Keeping the checklists without a link to the property would also make it hard to tell which property an inspection related to. Instead, properties that are no longer part of the active programme can be marked Inactive or Archived, which keeps the inspection history.

The same RESTRICT rule applies to App User → House Checklist, House Checklist → Checklist Measure, and Checklist Measure → areas and photographs.

## Diagram

```mermaid
erDiagram
    APP_USER ||--o{ HOUSE_CHECKLIST : "carries out"
    APP_USER |o--o{ HOUSE_CHECKLIST : "reviews"
    SCHEME_PROPERTY ||--o{ HOUSE_CHECKLIST : "has"
    HOUSE_CHECKLIST ||--|{ CHECKLIST_MEASURE : "records"
    CHECKLIST_MEASURE ||--o{ ATTIC_INSULATION_AREA : "has"
    CHECKLIST_MEASURE ||--o{ PHOTOGRAPH : "evidenced by"
    CHECKLIST_MEASURE ||--o{ CWI_AREA : "has (phase 2)"
    CHECKLIST_MEASURE ||--o{ EWI_AREA : "has (phase 3)"
    CHECKLIST_MEASURE ||--o{ INTERNAL_INSULATION_AREA : "has (phase 3)"
    APP_USER {
        int user_id PK
        text user_name
        text email
        text password_hash
        text staff_id
        text role
    }
    SCHEME_PROPERTY {
        text property_reference PK
        text homeowner_name
        text address
        text eircode
        text project_manager
        text current_stage
        int is_archived
    }
    HOUSE_CHECKLIST {
        int checklist_id PK
        text property_reference FK
        int surveyor_id FK
        int reviewer_id FK
        text inspection_type
        text survey_date
        text status
        text review_comments
    }
    CHECKLIST_MEASURE {
        int checklist_measure_id PK
        int checklist_id FK
        text measure
        text applicability
    }
    ATTIC_INSULATION_AREA {
        int attic_area_id PK
        int checklist_measure_id FK
        text area_name
        real attic_insulation_m2
        int existing_attic_depth_mm
        int roof_vents_required
        int soffit_vents_required
        real sloping_ceiling_insulation_m2
        int tiles_to_be_lifted
        real flat_roof_insulation_m2
        int attic_hatch_to_be_cut
        text attic_notes
    }
    PHOTOGRAPH {
        int photograph_id PK
        int checklist_measure_id FK
        text file_location
        text area_label
        text photo_caption
        text uploaded_at
    }
    CWI_AREA {
        int cwi_area_id PK
        int checklist_measure_id FK
        text area_name
        int cavity_insulation_m2
        int cavity_depth_mm
        int cavity_core_vents_required
        int cavity_vent_covers_required
        int cavity_mechanical_fans_required
        text cavity_notes
    }
    EWI_AREA {
        int ewi_area_id PK
        int checklist_measure_id FK
        text area_name
        int external_insulation_m2
        text existing_external_wall_finish
        text other_external_wall_finish
        int external_core_vents_required
        text external_insulation_notes
    }
    INTERNAL_INSULATION_AREA {
        int internal_area_id PK
        int checklist_measure_id FK
        text area_name
        int internal_insulation_m2
        int internal_core_vents_required
        int internal_vent_covers_required
        int internal_mechanical_fans_required
        text internal_insulation_notes
    }
```

## Decisions made (5 December 2026)

| Question | Decision |
|---|---|
| How is Inspection Type set? | From the property's current stage (business rule 1) |
| Who moves the stage on? | The Project Manager, by hand |
| More than one Pre or Post Works checklist per property? | No. One of each; a Returned checklist is fixed and resubmitted |
| Eircode check | Standard layout, stored in capitals without the space |
| Checklist Measure rows | All four created automatically when a checklist starts |
| Yes/No fields | Stored as 0/1 |
| External wall finish | Pebbledash, Render, Brick, Stone or Other (Other needs a description) |
| Users and roles | Surveyor and Project Manager; the users table is the login |
| Review workflow | Draft → Submitted → Approved, or Returned → resubmitted |
| Photos | Linked to the measure; at least one per Applicable measure before submit |
| Data | Invented only, modelled on a real process |

## Design decisions and trade-offs

**Area tables hang off Checklist Measure, not House Checklist.** An attic area belongs to the attic measure, so the chain is Property → Checklist → Measure → Area, and every table has exactly one parent. This also means an area can't exist under a measure marked Not Applicable without the app noticing.

**Photographs belong to Checklist Measure, with a text label for the area (built).** My original ERD had an "Area Reference" on each photo, but that would have to point into any one of four area tables, and a foreign key can only point at one table. So a photo links to its measure by a real foreign key, and `area_label` is short free text naming the area. This matches the rule of at least one photo per applicable measure, with area-level photos optional.

**The alternative I didn't build: one Insulation Area table.** I could have merged the four area tables into a single Insulation Area table holding measure, area name, m² and notes, with the measure-specific fields (attic depth, cavity depth, wall finish and so on) as optional columns. A photo could then point at an exact area with a proper foreign key. The cost is a wide table where most columns are empty on any given row, and NOT NULL rules that can't be applied to measure-specific fields without CHECKs that depend on the measure. I chose separate tables plus a text label because the required fields per measure stay enforced by the database. With hindsight, if area-level photo evidence turns out to matter for quality assurance, the merged table would be the better design. Testing in Week 6 showed the cost: removing an area left its photo labelled with an area that no longer existed, so the app now has to guard that link by hand (rule 10).

## Out of scope

Page 2 of the ERD ("wider scope"): General Checklist, Heat Pump, Rooms, Radiators, Mechanical Fans, Ventilation, Surveyor Notes/Actions. Not built for the course.

## What I changed after testing

| Date | What I changed | Why (what testing showed me) |
|---|---|---|
| 2026-12-05 | Photographs link to the measure, with an optional text label for the area, instead of one required photo per area (my answer in the interview) | A photo can only have one proper link (foreign key), and areas live in four different tables. The lecturer's ERD feedback asked for at least one photo per applicable measure |
| 2026-12-05 | The separate Surveyor table became App User, with a role of Surveyor or Project Manager | Lecturer guidance: the surveyor table doubles as the login, and a Project Manager approves or returns checklists |
| 2026-12-05 | Status gained Approved and Returned (the interview draft had only Draft and Submitted), plus reviewer and review comments | The Project Manager's review needs to be recorded, and a returned checklist needs to say what to fix |
| 2026-12-05 | Inspection Type is set from the property's Current Stage, and a property has at most one Pre and one Post Works checklist | The draft left open how Inspection Type is decided. This stops a surveyor picking the wrong type |
| 2026-12-05 | Added `is_archived` to Scheme Property; Internal Drylining became Internal Wall Insulation (Phase 3) | Archiving is how a property leaves the programme without breaking my RESTRICT rule. Drylining fields weren't defined yet |
| 2026-12-07 | Nothing changed in the schema after the 76 constraint and rule tests passed | Testing showed the database rejects an Eircode typed with a space, so the app has to tidy it before saving, which it does |
| 2026-12-09 | Submit now needs at least one attic area when Attic Insulation is Applicable, and a surveyor can delete a photo while the checklist is Draft or Returned | My Week 6 review: I submitted a checklist with a photo and no attic area, and a wrong photo couldn't be removed (it also stopped the measure going back to Not Applicable) |
| 2026-12-10 | Attic area, sloping ceiling and flat roof areas are whole m², and the attic area must be 10 m² or more; depth is whole mm (migration 005, triggers). Labels now say "Area" not "insulation" | Re-scoring the Week 6 redesign: the form said "Attic insulation (m²)" when it's the area of the attic being measured, and allowed decimals and tiny areas that aren't real on site |
| 2026-12-09 | Submit now needs a photo of every attic area, matched by the photo's Area (rule 5) | Testing the Week 6 redesign: an extension is really another attic, so one photo for the whole attic measure wasn't enough evidence |
| 2026-12-09 | An area can't be removed while photos are labelled with it, and renaming an area updates its photos' labels (rule 10) | Testing the Week 6 redesign: I removed an extension and its photo stayed, labelled with an area that no longer existed |
| 2026-12-10 | Area labels on the attic, cavity and external wall forms now say "this" ("Area of this attic (m²)" and so on), with "Only the attic/wall named above" in the hint, and the example area names start with "e.g." | Trying the external wall form: the label could be read as the whole house's wall or attic, and the grey example looked like a value already filled in |
| 2026-12-10 | Added the External Wall Insulation section (migration 007): area name, "Area of external wall (m²)" (whole number, more than 0), existing wall finish (Pebbledash, Render, Brick, Stone or Other, with a description for Other), core vents as Yes or No, and notes. Same rules as attic and cavity: at least one area when Applicable, a photo of each area, no removing an area with photos | Phase 3 of the build order. The questions come from the paper survey form, as planned in this file |
| 2026-12-11 | Added the Internal Wall Insulation section (migration 008): area name, "Area of this internal wall (m²)" (whole number, more than 0), core vents / vent covers / mechanical fans as Yes or No, and notes. Same rules as attic, cavity and external wall: at least one area when Applicable, a photo of each area, no removing an area with photos | Phase 3 of the build order, which finishes all four measures. The questions come from the paper survey form, as planned in this file |
| 2026-12-10 | Added the Cavity Wall Insulation section (migration 006): area name, "Area of cavity wall (m²)" (whole number, more than 0), cavity depth (whole mm, 0 allowed), core vents / vent covers / mechanical fans as Yes or No, and notes. Same rules as attic: at least one area when Applicable, a photo of each area, no removing an area with photos | Phase 2 of the build order. The questions come from the paper survey form. The paper also has N/A on the Yes/No questions, but I kept Yes/No to match the attic |
| 2026-12-09 | Every photo needs an Area or a Caption (rule 9) | My Week 6 review: with both left blank, a photo has nothing under it to say what it shows |

## Bad insert tests (tools/sql.py)

| # | What I tried | My prediction | What happened | Why |
|---|---|---|---|---|
| 1 | Checklist for HC-9999 (no such property), no --fk | Rejected: FOREIGN KEY failed | OK, 1 row added | SQLite has foreign keys off by default, so a plain connection doesn't check them. The app's get_connection() turns them on. I deleted the junk row afterwards. |
| 2 | Same kind of checklist for HC-9998, with --fk | Rejected: FOREIGN KEY failed | Rejected: FOREIGN KEY constraint failed, no row added | With foreign keys switched on, SQLite checks that HC-9998 exists in Scheme Property. It doesn't, so the row is refused. Same insert, different result: the connection setting decides it. |
| 3 | Property HC-0099 with Eircode 'N37 AB12' (with a space), no --fk | Rejected: CHECK failed | Rejected: CHECK constraint failed on eircode | The CHECK rule wants 7 characters, capitals, no space. Unlike foreign keys, CHECK rules always apply, even on a plain connection. In the app this wouldn't happen: add_property() removes the space and capitalises before saving, so a surveyor can type it either way. |
check_db.py: nothing to fix, 4 warnings. I looked at each:
- Attic area, no UNIQUE: kept as is. Two areas on one measure sharing a name is odd but not wrong enough to block.
- EWI approval, no CHECK: kept as is. The webhook checks every value before saving, and the data comes from Make, not from someone typing.
- Photograph, no CHECK: kept as is. The app already limits uploads to JPG/PNG under 10 MB.
- Scheme property, no UNIQUE: changed. Every Irish address has its own Eircode, so the same Eircode twice means the same house was entered twice. Added a UNIQUE rule on eircode in migration 003.
Restart test (8 Dec): started Post Works on HC-0004, stopped the app with Ctrl+C, started it again. The checklist was still there, so the data is saved in app.db, not held in memory.