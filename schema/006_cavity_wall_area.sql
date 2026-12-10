-- 006_cavity_wall_area.sql
-- Phase 2: the Cavity Wall Insulation section, built the same way as the attic.
-- One row per wall area inspected under an Applicable Cavity Wall Insulation measure
-- (for example "Front elevation").
--
-- Seona's rules (10 Dec 2026, from the paper survey form):
--   * "Area of cavity wall (m²)": whole number, more than 0
--   * cavity depth (mm): whole number, 0 or more
--   * core vents, vent covers, mechanical fans: Yes or No, stored as 1 or 0 like the attic
--
-- The CHECKs are the rules. The triggers repeat the number and length rules with
-- messages a surveyor can read (like 004 and 005), because a CHECK only says
-- "CHECK constraint failed". The same rules are in the cavity form and app.py:
-- change all three together.

CREATE TABLE cwi_area (
    cwi_area_id                     INTEGER PRIMARY KEY,
    checklist_measure_id            INTEGER NOT NULL
                                    REFERENCES checklist_measure(checklist_measure_id) ON DELETE RESTRICT,
    area_name                       TEXT    NOT NULL,                               -- e.g. Front elevation
    cavity_insulation_m2            INTEGER NOT NULL
                                    CHECK (cavity_insulation_m2 > 0 AND typeof(cavity_insulation_m2) = 'integer'),
    cavity_depth_mm                 INTEGER NOT NULL
                                    CHECK (cavity_depth_mm >= 0 AND typeof(cavity_depth_mm) = 'integer'),
    cavity_core_vents_required      INTEGER NOT NULL CHECK (cavity_core_vents_required IN (0, 1)),       -- 0 No, 1 Yes
    cavity_vent_covers_required     INTEGER NOT NULL CHECK (cavity_vent_covers_required IN (0, 1)),
    cavity_mechanical_fans_required INTEGER NOT NULL CHECK (cavity_mechanical_fans_required IN (0, 1)),
    cavity_notes                    TEXT
);

CREATE TRIGGER cwi_area_rules_insert
BEFORE INSERT ON cwi_area
BEGIN
    SELECT RAISE(ABORT, 'Area of cavity wall must be a whole number of m², more than 0')
        WHERE NEW.cavity_insulation_m2 <= 0 OR NEW.cavity_insulation_m2 <> CAST(NEW.cavity_insulation_m2 AS INTEGER);
    SELECT RAISE(ABORT, 'Cavity depth must be a whole number of mm, 0 or more')
        WHERE NEW.cavity_depth_mm < 0 OR NEW.cavity_depth_mm <> CAST(NEW.cavity_depth_mm AS INTEGER);
    SELECT RAISE(ABORT, 'Area name must be 100 characters or fewer') WHERE length(NEW.area_name) > 100;
    SELECT RAISE(ABORT, 'Notes must be 1000 characters or fewer') WHERE length(NEW.cavity_notes) > 1000;
END;

CREATE TRIGGER cwi_area_rules_update
BEFORE UPDATE ON cwi_area
BEGIN
    SELECT RAISE(ABORT, 'Area of cavity wall must be a whole number of m², more than 0')
        WHERE NEW.cavity_insulation_m2 <= 0 OR NEW.cavity_insulation_m2 <> CAST(NEW.cavity_insulation_m2 AS INTEGER);
    SELECT RAISE(ABORT, 'Cavity depth must be a whole number of mm, 0 or more')
        WHERE NEW.cavity_depth_mm < 0 OR NEW.cavity_depth_mm <> CAST(NEW.cavity_depth_mm AS INTEGER);
    SELECT RAISE(ABORT, 'Area name must be 100 characters or fewer') WHERE length(NEW.area_name) > 100;
    SELECT RAISE(ABORT, 'Notes must be 1000 characters or fewer') WHERE length(NEW.cavity_notes) > 1000;
END;
