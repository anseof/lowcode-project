-- 008_internal_area.sql
-- Phase 3: the Internal Wall Insulation section, built the same way as the external wall (007).
-- One row per internal wall area inspected under an Applicable Internal Wall Insulation
-- measure (for example "Back bedroom").
--
-- Seona's rules (11 Dec 2026, from the paper survey form):
--   * "Area of this internal wall (m²)": whole number, more than 0
--   * core vents, vent covers, mechanical fans: Yes or No, stored as 1 or 0 like the cavity
--
-- The CHECKs are the rules. The triggers repeat the number and length rules with
-- messages a surveyor can read (like 004 to 007), because a CHECK only says
-- "CHECK constraint failed". The same rules are in the internal wall form and app.py:
-- change all three together.

CREATE TABLE internal_area (
    internal_area_id                  INTEGER PRIMARY KEY,
    checklist_measure_id              INTEGER NOT NULL
                                      REFERENCES checklist_measure(checklist_measure_id) ON DELETE RESTRICT,
    area_name                         TEXT    NOT NULL,                             -- e.g. Back bedroom
    internal_insulation_m2            INTEGER NOT NULL
                                      CHECK (internal_insulation_m2 > 0 AND typeof(internal_insulation_m2) = 'integer'),
    internal_core_vents_required      INTEGER NOT NULL CHECK (internal_core_vents_required IN (0, 1)),      -- 0 No, 1 Yes
    internal_vent_covers_required     INTEGER NOT NULL CHECK (internal_vent_covers_required IN (0, 1)),
    internal_mechanical_fans_required INTEGER NOT NULL CHECK (internal_mechanical_fans_required IN (0, 1)),
    internal_insulation_notes         TEXT
);

CREATE TRIGGER internal_area_rules_insert
BEFORE INSERT ON internal_area
BEGIN
    SELECT RAISE(ABORT, 'Area of internal wall must be a whole number of m², more than 0')
        WHERE NEW.internal_insulation_m2 <= 0 OR NEW.internal_insulation_m2 <> CAST(NEW.internal_insulation_m2 AS INTEGER);
    SELECT RAISE(ABORT, 'Area name must be 100 characters or fewer') WHERE length(NEW.area_name) > 100;
    SELECT RAISE(ABORT, 'Notes must be 1000 characters or fewer') WHERE length(NEW.internal_insulation_notes) > 1000;
END;

CREATE TRIGGER internal_area_rules_update
BEFORE UPDATE ON internal_area
BEGIN
    SELECT RAISE(ABORT, 'Area of internal wall must be a whole number of m², more than 0')
        WHERE NEW.internal_insulation_m2 <= 0 OR NEW.internal_insulation_m2 <> CAST(NEW.internal_insulation_m2 AS INTEGER);
    SELECT RAISE(ABORT, 'Area name must be 100 characters or fewer') WHERE length(NEW.area_name) > 100;
    SELECT RAISE(ABORT, 'Notes must be 1000 characters or fewer') WHERE length(NEW.internal_insulation_notes) > 1000;
END;
