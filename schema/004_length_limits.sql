-- 004_length_limits.sql
-- The Week 5 lab checklist says fields with limits need a rule in the database,
-- not only in the code. db.py already checks these lengths (MAX_LENGTH), but
-- anything that writes to the database directly (tools/sql.py, a future
-- automation) would skip db.py.
--
-- SQLite can't add a CHECK rule to a table that already exists, and rebuilding
-- four linked tables is risky. So these are triggers instead: they run before
-- every INSERT and UPDATE and refuse a value that is too long, with a clear
-- message. The limits are the same as MAX_LENGTH in db.py: change both together.

CREATE TRIGGER scheme_property_length_limits_insert
BEFORE INSERT ON scheme_property
BEGIN
    SELECT RAISE(ABORT, 'Property reference must be 20 characters or fewer') WHERE length(NEW.property_reference) > 20;
    SELECT RAISE(ABORT, 'Homeowner name must be 100 characters or fewer') WHERE length(NEW.homeowner_name) > 100;
    SELECT RAISE(ABORT, 'Address must be 200 characters or fewer') WHERE length(NEW.address) > 200;
    SELECT RAISE(ABORT, 'Project manager must be 100 characters or fewer') WHERE length(NEW.project_manager) > 100;
END;

CREATE TRIGGER scheme_property_length_limits_update
BEFORE UPDATE ON scheme_property
BEGIN
    SELECT RAISE(ABORT, 'Property reference must be 20 characters or fewer') WHERE length(NEW.property_reference) > 20;
    SELECT RAISE(ABORT, 'Homeowner name must be 100 characters or fewer') WHERE length(NEW.homeowner_name) > 100;
    SELECT RAISE(ABORT, 'Address must be 200 characters or fewer') WHERE length(NEW.address) > 200;
    SELECT RAISE(ABORT, 'Project manager must be 100 characters or fewer') WHERE length(NEW.project_manager) > 100;
END;

CREATE TRIGGER house_checklist_length_limits_insert
BEFORE INSERT ON house_checklist
BEGIN
    SELECT RAISE(ABORT, 'Comments must be 1000 characters or fewer') WHERE length(NEW.review_comments) > 1000;
END;

CREATE TRIGGER house_checklist_length_limits_update
BEFORE UPDATE ON house_checklist
BEGIN
    SELECT RAISE(ABORT, 'Comments must be 1000 characters or fewer') WHERE length(NEW.review_comments) > 1000;
END;

CREATE TRIGGER attic_insulation_area_length_limits_insert
BEFORE INSERT ON attic_insulation_area
BEGIN
    SELECT RAISE(ABORT, 'Area name must be 100 characters or fewer') WHERE length(NEW.area_name) > 100;
    SELECT RAISE(ABORT, 'Notes must be 1000 characters or fewer') WHERE length(NEW.attic_notes) > 1000;
END;

CREATE TRIGGER attic_insulation_area_length_limits_update
BEFORE UPDATE ON attic_insulation_area
BEGIN
    SELECT RAISE(ABORT, 'Area name must be 100 characters or fewer') WHERE length(NEW.area_name) > 100;
    SELECT RAISE(ABORT, 'Notes must be 1000 characters or fewer') WHERE length(NEW.attic_notes) > 1000;
END;

CREATE TRIGGER photograph_length_limits_insert
BEFORE INSERT ON photograph
BEGIN
    SELECT RAISE(ABORT, 'Area must be 100 characters or fewer') WHERE length(NEW.area_label) > 100;
    SELECT RAISE(ABORT, 'Caption must be 200 characters or fewer') WHERE length(NEW.photo_caption) > 200;
END;

CREATE TRIGGER photograph_length_limits_update
BEFORE UPDATE ON photograph
BEGIN
    SELECT RAISE(ABORT, 'Area must be 100 characters or fewer') WHERE length(NEW.area_label) > 100;
    SELECT RAISE(ABORT, 'Caption must be 200 characters or fewer') WHERE length(NEW.photo_caption) > 200;
END;
