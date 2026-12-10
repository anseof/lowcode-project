-- 005_attic_whole_numbers.sql
-- Week 6 re-score: on site, attic areas are measured in whole square metres and
-- depths in whole millimetres. An attic area under 10 m² isn't a real attic
-- (Seona's rule). The two optional areas (sloping ceiling, flat roof) are whole
-- numbers from 0 up.
--
-- Like 004, these are triggers, because SQLite can't change the CHECK rules on a
-- table that already exists. The CHECKs from 001 (> 0, >= 0) still apply too.
-- The same rules are in the attic form and in app.py: change all three together.
-- Rows saved before this migration are not re-checked.

CREATE TRIGGER attic_area_whole_numbers_insert
BEFORE INSERT ON attic_insulation_area
BEGIN
    SELECT RAISE(ABORT, 'Area of the attic must be a whole number of m², 10 or more')
        WHERE NEW.attic_insulation_m2 < 10 OR NEW.attic_insulation_m2 <> CAST(NEW.attic_insulation_m2 AS INTEGER);
    SELECT RAISE(ABORT, 'Existing insulation depth must be a whole number of mm, 0 or more')
        WHERE NEW.existing_attic_depth_mm <> CAST(NEW.existing_attic_depth_mm AS INTEGER);
    SELECT RAISE(ABORT, 'Sloping ceiling area must be a whole number of m², 0 or more')
        WHERE NEW.sloping_ceiling_insulation_m2 <> CAST(NEW.sloping_ceiling_insulation_m2 AS INTEGER);
    SELECT RAISE(ABORT, 'Flat roof area must be a whole number of m², 0 or more')
        WHERE NEW.flat_roof_insulation_m2 <> CAST(NEW.flat_roof_insulation_m2 AS INTEGER);
END;

CREATE TRIGGER attic_area_whole_numbers_update
BEFORE UPDATE ON attic_insulation_area
BEGIN
    SELECT RAISE(ABORT, 'Area of the attic must be a whole number of m², 10 or more')
        WHERE NEW.attic_insulation_m2 < 10 OR NEW.attic_insulation_m2 <> CAST(NEW.attic_insulation_m2 AS INTEGER);
    SELECT RAISE(ABORT, 'Existing insulation depth must be a whole number of mm, 0 or more')
        WHERE NEW.existing_attic_depth_mm <> CAST(NEW.existing_attic_depth_mm AS INTEGER);
    SELECT RAISE(ABORT, 'Sloping ceiling area must be a whole number of m², 0 or more')
        WHERE NEW.sloping_ceiling_insulation_m2 <> CAST(NEW.sloping_ceiling_insulation_m2 AS INTEGER);
    SELECT RAISE(ABORT, 'Flat roof area must be a whole number of m², 0 or more')
        WHERE NEW.flat_roof_insulation_m2 <> CAST(NEW.flat_roof_insulation_m2 AS INTEGER);
END;
