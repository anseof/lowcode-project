-- 007_ewi_area.sql
-- Phase 3: the External Wall Insulation section, built the same way as the cavity wall (006).
-- One row per external wall area inspected under an Applicable External Wall Insulation
-- measure (for example "Front elevation").
--
-- This is a new table. It doesn't touch ewi_approval (migration 002, the CA1 webhook).
--
-- Seona's rules (10 Dec 2026, from the paper survey form):
--   * "Area of external wall (m²)": whole number, more than 0
--   * existing wall finish: Pebbledash, Render, Brick, Stone or Other
--   * if Other, the finish must be described
--   * core vents required: Yes or No, stored as 1 or 0 like the attic and cavity
--
-- The CHECKs are the rules. The triggers repeat the number, Other and length rules with
-- messages a surveyor can read (like 004, 005 and 006), because a CHECK only says
-- "CHECK constraint failed". The same rules are in the EWI form and app.py:
-- change all three together.

CREATE TABLE ewi_area (
    ewi_area_id                    INTEGER PRIMARY KEY,
    checklist_measure_id           INTEGER NOT NULL
                                   REFERENCES checklist_measure(checklist_measure_id) ON DELETE RESTRICT,
    area_name                      TEXT    NOT NULL,                                -- e.g. Front elevation
    external_insulation_m2         INTEGER NOT NULL
                                   CHECK (external_insulation_m2 > 0 AND typeof(external_insulation_m2) = 'integer'),
    existing_external_wall_finish  TEXT    NOT NULL
                                   CHECK (existing_external_wall_finish IN ('Pebbledash', 'Render', 'Brick', 'Stone', 'Other')),
    other_external_wall_finish     TEXT,                                            -- only when the finish is Other
    external_core_vents_required   INTEGER NOT NULL CHECK (external_core_vents_required IN (0, 1)),  -- 0 No, 1 Yes
    external_insulation_notes      TEXT,
    CHECK (existing_external_wall_finish <> 'Other'
           OR (other_external_wall_finish IS NOT NULL AND trim(other_external_wall_finish) <> ''))
);

CREATE TRIGGER ewi_area_rules_insert
BEFORE INSERT ON ewi_area
BEGIN
    SELECT RAISE(ABORT, 'Area of external wall must be a whole number of m², more than 0')
        WHERE NEW.external_insulation_m2 <= 0 OR NEW.external_insulation_m2 <> CAST(NEW.external_insulation_m2 AS INTEGER);
    SELECT RAISE(ABORT, 'Describe the wall finish when you pick Other')
        WHERE NEW.existing_external_wall_finish = 'Other'
          AND (NEW.other_external_wall_finish IS NULL OR trim(NEW.other_external_wall_finish) = '');
    SELECT RAISE(ABORT, 'Area name must be 100 characters or fewer') WHERE length(NEW.area_name) > 100;
    SELECT RAISE(ABORT, 'Other wall finish must be 100 characters or fewer') WHERE length(NEW.other_external_wall_finish) > 100;
    SELECT RAISE(ABORT, 'Notes must be 1000 characters or fewer') WHERE length(NEW.external_insulation_notes) > 1000;
END;

CREATE TRIGGER ewi_area_rules_update
BEFORE UPDATE ON ewi_area
BEGIN
    SELECT RAISE(ABORT, 'Area of external wall must be a whole number of m², more than 0')
        WHERE NEW.external_insulation_m2 <= 0 OR NEW.external_insulation_m2 <> CAST(NEW.external_insulation_m2 AS INTEGER);
    SELECT RAISE(ABORT, 'Describe the wall finish when you pick Other')
        WHERE NEW.existing_external_wall_finish = 'Other'
          AND (NEW.other_external_wall_finish IS NULL OR trim(NEW.other_external_wall_finish) = '');
    SELECT RAISE(ABORT, 'Area name must be 100 characters or fewer') WHERE length(NEW.area_name) > 100;
    SELECT RAISE(ABORT, 'Other wall finish must be 100 characters or fewer') WHERE length(NEW.other_external_wall_finish) > 100;
    SELECT RAISE(ABORT, 'Notes must be 1000 characters or fewer') WHERE length(NEW.external_insulation_notes) > 1000;
END;
