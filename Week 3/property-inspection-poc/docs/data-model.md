# Data model: House Checklist App

> Drafted from the interview with Seona. Anything marked **(GUESS: please check)** was not decided in the interview.
> Anything marked **OPEN** still needs an answer before the schema is written.

## The app in one sentence

Surveyors record Pre Works and Post Works inspection checklists for properties in a residential retrofit scheme. Each checklist covers attic insulation, cavity wall insulation (CWI), external wall insulation (EWI) and internal drylining, with photographs of every applicable area. Project managers and administrators use the records for quality assurance and reporting.

## Entities (the things the app stores)

| Entity | One row means... |
|---|---|
| Scheme Property | one house in the retrofit scheme, identified by its Property Reference |
| Surveyor | one person who carries out inspections |
| House Checklist | one inspection of one property, either Pre Works or Post Works |
| Checklist Measure | one measure (attic, CWI, EWI, internal drylining) on one checklist, marked Applicable or Not Applicable (GUESS: please check, see Open questions) |
| Attic Insulation Area | one attic space inspected on a checklist where attic insulation applies |
| CWI Area | one wall area inspected for cavity wall insulation (fields OPEN) |
| EWI Area | one external wall elevation inspected for external wall insulation (fields OPEN) |
| Internal Drylining | planned, not yet defined. Left out of this draft. |
| Photograph | one photograph linked to one area |

## Fields

### Scheme Property

| Field | Type | Required? | Rules (constraints) | Example |
|---|---|---|---|---|
| property_reference | TEXT | yes | PRIMARY KEY, must never repeat | SEAI-0001 (example only) |
| homeowner_name | TEXT | yes | NOT NULL | Mary Murphy |
| address | TEXT | yes | NOT NULL | 12 Main Street, Athlone |
| eircode | TEXT | yes | NOT NULL. Stored without the space and in capitals (`D02AF30`). The app tidies what the admin types, and the check on the Irish Eircode layout is applied when the admin saves (GUESS: please check the exact layout rule) | D02AF30 |
| project_manager | TEXT | no | optional | Ciaran Byrne |
| current_stage | TEXT | yes | NOT NULL, DEFAULT 'Pre Works', CHECK one of: Pre Works, Ready for Works, Works in Progress, Works Completed | Pre Works |

Note: surveyors choose a property from a drop-down list. They never type these details. The admin enters them.

### Surveyor

| Field | Type | Required? | Rules (constraints) | Example |
|---|---|---|---|---|
| surveyor_id | INTEGER | yes | PRIMARY KEY, generated automatically | 1 |
| surveyor_name | TEXT | yes | NOT NULL | Seona Farrell |
| staff_id | TEXT | no | optional. Must not repeat if entered (GUESS: please check) | ST-204 |

### House Checklist

| Field | Type | Required? | Rules (constraints) | Example |
|---|---|---|---|---|
| checklist_id | INTEGER | yes | PRIMARY KEY, generated automatically | 1 |
| property_reference | TEXT | yes | FOREIGN KEY to Scheme Property (property_reference). NOT NULL | SEAI-0001 |
| surveyor_id | INTEGER | yes | FOREIGN KEY to Surveyor (surveyor_id). NOT NULL | 1 |
| inspection_type | TEXT | yes | NOT NULL, CHECK one of: Pre Works, Post Works. Set automatically (GUESS: please check how, see Open questions) | Post Works |
| survey_date | TEXT | yes | NOT NULL, stored as `YYYY-MM-DD`, recorded automatically when the checklist is started | 2026-11-11 |
| status | TEXT | yes | NOT NULL, DEFAULT 'Draft', CHECK one of: Draft, Submitted (GUESS: please check that these are the only two) | Draft |

Business rules to enforce:
- A Post Works checklist can only be started when the property's current_stage is Works Completed.
- A checklist can be saved as Draft with sections incomplete.
- A checklist can only move to Submitted when every applicable area has at least one photograph.

### Checklist Measure (GUESS: please check)

| Field | Type | Required? | Rules (constraints) | Example |
|---|---|---|---|---|
| checklist_measure_id | INTEGER | yes | PRIMARY KEY | 1 |
| checklist_id | INTEGER | yes | FOREIGN KEY to House Checklist (checklist_id) | 1 |
| measure | TEXT | yes | NOT NULL, CHECK one of: Attic Insulation, CWI, EWI, Internal Drylining | Attic Insulation |
| applicability | TEXT | yes | NOT NULL, CHECK one of: Applicable, Not Applicable | Applicable |

Every checklist should have one row for each measure, so a missing row never means "not considered". (GUESS: please check that every measure is recorded on every checklist, including Internal Drylining once it is defined.)

### Attic Insulation Area, CWI Area, EWI Area

Fields are OPEN. The only rules agreed so far are:
- Each area belongs to one House Checklist.
- Each applicable area has at least one Photograph before the checklist is submitted.
- Several areas of the same measure can exist on one checklist (for example three attic spaces).

### Photograph

| Field | Type | Required? | Rules (constraints) | Example |
|---|---|---|---|---|
| photograph_id | INTEGER | yes | PRIMARY KEY | 1 |
| area link | INTEGER | yes | FOREIGN KEY to the area it shows. Each photograph belongs to exactly one area. (OPEN: one link column per area type, or one shared table, see Open questions) | 3 |
| file_location | TEXT | yes | NOT NULL. Where the image file is kept (GUESS: please check) | photos/SEAI-0001/attic-3.jpg |

Note: a photograph is linked to an area, not directly to the checklist, so each photo shows which space it evidences.

## Relationships

- One Scheme Property has many House Checklists. Each House Checklist belongs to exactly one Scheme Property.
- One Surveyor carries out many House Checklists. Each House Checklist has exactly one Surveyor.
- One House Checklist has one Checklist Measure for each measure (GUESS: please check).
- One House Checklist has many areas (Attic Insulation, CWI and EWI). Each area belongs to exactly one House Checklist.
- One area has one or more Photographs. Each Photograph belongs to exactly one area.
- Open: whether one Scheme Property can have more than one Pre Works checklist, or more than one Post Works checklist (OPEN).

## The delete rule (my decision, with my reason)

If someone deletes a Scheme Property that still has House Checklists:

- [x] **RESTRICT**: block the delete. The Scheme Property stays until its House Checklists are dealt with.
- [ ] **CASCADE**: delete the House Checklists too, silently.
- [ ] **SET NULL**: keep the House Checklists but empty their link.

**I chose:** RESTRICT

**Because:** The House Checklists hold important inspection records, including measurements, surveyor findings and photographic evidence of each property's condition before and after retrofit works. Deleting a property and everything attached to it could permanently lose information needed for quality assurance, reporting or resolving issues later. Project managers, surveyors and administrators would be concerned if these records were accidentally deleted. Keeping the checklists without a link to the property would also make it hard to tell which property an inspection related to. Instead, properties that are no longer part of the active programme can be marked Inactive or Archived, which keeps the inspection history.

(GUESS: please check) The same RESTRICT rule is assumed for House Checklist to Surveyor, and for areas and photographs to their parent checklist or area.

## Diagram

Internal Drylining is left out until it is defined.

```mermaid
erDiagram
    SCHEME_PROPERTY ||--o{ HOUSE_CHECKLIST : "has"
    SURVEYOR ||--o{ HOUSE_CHECKLIST : "carries out"
    HOUSE_CHECKLIST ||--o{ CHECKLIST_MEASURE : "records applicability for"
    HOUSE_CHECKLIST ||--o{ ATTIC_INSULATION_AREA : "contains"
    HOUSE_CHECKLIST ||--o{ CWI_AREA : "contains"
    HOUSE_CHECKLIST ||--o{ EWI_AREA : "contains"
    ATTIC_INSULATION_AREA ||--o{ PHOTOGRAPH : "evidenced by"
    CWI_AREA ||--o{ PHOTOGRAPH : "evidenced by"
    EWI_AREA ||--o{ PHOTOGRAPH : "evidenced by"
    SCHEME_PROPERTY {
        text property_reference PK
        text homeowner_name
        text address
        text eircode
        text project_manager
        text current_stage
    }
    SURVEYOR {
        int surveyor_id PK
        text surveyor_name
        text staff_id
    }
    HOUSE_CHECKLIST {
        int checklist_id PK
        text property_reference FK
        int surveyor_id FK
        text inspection_type
        text survey_date
        text status
    }
    CHECKLIST_MEASURE {
        int checklist_measure_id PK
        int checklist_id FK
        text measure
        text applicability
    }
    ATTIC_INSULATION_AREA {
        int area_id PK
        int checklist_id FK
    }
    CWI_AREA {
        int area_id PK
        int checklist_id FK
    }
    EWI_AREA {
        int area_id PK
        int checklist_id FK
    }
    PHOTOGRAPH {
        int photograph_id PK
        text file_location
    }
```

## Open questions for the next interview

1. How is Inspection Type decided automatically? Is it based on the property's current_stage, or on how many checklists already exist?
2. Can a property have more than one Pre Works checklist, or more than one Post Works checklist?
3. What details does each Attic Insulation, CWI and EWI area need (for example depth, condition, number of visible joists)?
4. Should the Photograph link to each area type with its own column, or should there be one shared area table?
5. What exactly is the Eircode layout check (the letters and numbers allowed)?
6. Are Checklist Measure rows created automatically for all four measures when a checklist starts?
7. What is Internal Drylining, and which fields does it need?

## What I changed after testing

| Date | What I changed | Why (what testing showed me) |
|---|---|---|
| (not yet tested) | | |
