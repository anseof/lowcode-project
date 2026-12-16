"""Data layer for the House Checklist app.

Every part of the app that needs the database goes through get_connection(),
so foreign keys are switched on for EVERY connection, in one place.

Rules this file follows (see AGENTS.md):
  * only ? placeholders in SQL, never f-strings, .format, % or +
  * "not found" returns None (or False) so the web layer can send a 404
  * nothing is kept in Python lists between requests: the database is the memory

The database enforces the field rules (schema/001_initial.sql). This file
enforces the business rules in docs/data-model.md that need more than one row
to check: who may do what, the stage -> inspection type rule, the submit rule
and the review workflow. A broken business rule raises RuleError with a
message that can be shown to the user as it is.
"""
import os
import re
import sqlite3
from contextlib import closing

# The database file. Set DATABASE_PATH to use a different file (tests pass db_path).
DB_PATH = os.environ.get("DATABASE_PATH", "app.db")

SURVEYOR = "Surveyor"
PROJECT_MANAGER = "Project Manager"

STAGES = ("Pre Works", "Ready for Works", "Works in Progress", "Works Completed")
MEASURES = (
    "Attic Insulation",
    "Cavity Wall Insulation",
    "External Wall Insulation",
    "Internal Wall Insulation",
)

# Business rule 1: which inspection a property's stage allows.
INSPECTION_FOR_STAGE = {"Pre Works": "Pre Works", "Works Completed": "Post Works"}

# Statuses in which the surveyor may still change a checklist (business rule 3).
EDITABLE = ("Draft", "Returned")

EIRCODE_PATTERN = re.compile(r"^(?:[A-Z][0-9]{2}|D6W)[A-Z0-9]{4}$")

ATTIC_FIELDS = (
    "area_name",
    "attic_insulation_m2",
    "existing_attic_depth_mm",
    "roof_vents_required",
    "soffit_vents_required",
    "sloping_ceiling_insulation_m2",
    "tiles_to_be_lifted",
    "flat_roof_insulation_m2",
    "attic_hatch_to_be_cut",
    "attic_notes",
)

# Phase 2 (migration 006): the cavity wall questions from the paper survey form.
CWI_FIELDS = (
    "area_name",
    "cavity_insulation_m2",
    "cavity_depth_mm",
    "cavity_core_vents_required",
    "cavity_vent_covers_required",
    "cavity_mechanical_fans_required",
    "cavity_notes",
)

# Phase 3 (migration 007): the external wall questions from the paper survey form.
EWI_FIELDS = (
    "area_name",
    "external_insulation_m2",
    "existing_external_wall_finish",
    "other_external_wall_finish",
    "external_core_vents_required",
    "external_insulation_notes",
)
EWI_FINISHES = ("Pebbledash", "Render", "Brick", "Stone", "Other")

# Phase 3 (migration 008): the internal wall questions from the paper survey form.
INTERNAL_FIELDS = (
    "area_name",
    "internal_insulation_m2",
    "internal_core_vents_required",
    "internal_vent_covers_required",
    "internal_mechanical_fans_required",
    "internal_insulation_notes",
)


# Longest text the app accepts in each field (Week 3 review, finding 10).
MAX_LENGTH = {
    "property_reference": 20,
    "homeowner_name": 100,
    "address": 200,
    "project_manager": 100,
    "area_name": 100,
    "attic_notes": 1000,
    "cavity_notes": 1000,
    "other_external_wall_finish": 100,
    "external_insulation_notes": 1000,
    "internal_insulation_notes": 1000,
    "area_label": 100,
    "photo_caption": 200,
    "review_comments": 1000,
}

FIELD_LABELS = {
    "property_reference": "Property reference",
    "homeowner_name": "Homeowner name",
    "address": "Address",
    "project_manager": "Project manager",
    "area_name": "Section name",
    "attic_notes": "Notes",
    "cavity_notes": "Notes",
    "other_external_wall_finish": "Other wall finish",
    "external_insulation_notes": "Notes",
    "internal_insulation_notes": "Notes",
    "area_label": "Section",
    "photo_caption": "Caption",
    "review_comments": "Comments",
}


class RuleError(Exception):
    """A business rule said no. The message is safe to show to the user."""


class InUseError(Exception):
    """A delete was blocked because other rows still depend on this one (RESTRICT)."""


def get_connection(db_path=None):
    conn = sqlite3.connect(db_path or DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")  # SQLite ignores foreign keys without this
    return conn


def _one(row):
    return dict(row) if row is not None else None


def check_lengths(**values):
    """Raise RuleError if any text value is longer than MAX_LENGTH allows."""
    for field, value in values.items():
        limit = MAX_LENGTH[field]
        if isinstance(value, str) and len(value) > limit:
            raise RuleError(f"{FIELD_LABELS[field]} must be {limit} characters or fewer.")


def _require_role(conn, user_id, role, action):
    row = conn.execute("SELECT role FROM app_user WHERE user_id = ?", (user_id,)).fetchone()
    if row is None or row["role"] != role:
        raise RuleError(f"Only a {role} can {action}.")


def _checklist_for_measure(conn, checklist_measure_id):
    return conn.execute(
        "SELECT m.measure, m.applicability, c.checklist_id, c.surveyor_id, c.status "
        "FROM checklist_measure AS m JOIN house_checklist AS c ON c.checklist_id = m.checklist_id "
        "WHERE m.checklist_measure_id = ?",
        (checklist_measure_id,),
    ).fetchone()


def _require_editable(row, surveyor_id):
    """Business rules 3 and 8: only the checklist's surveyor, only while Draft or Returned."""
    if row["surveyor_id"] != surveyor_id:
        raise RuleError("Only the surveyor who started this checklist can change it.")
    if row["status"] not in EDITABLE:
        raise RuleError(f"This checklist is {row['status']}, so it can't be changed.")


# ---------------------------------------------------------------- users

def add_user(user_name, email, password_hash, role, staff_id=None, db_path=None):
    """password_hash must already be hashed (the web layer hashes the password)."""
    with closing(get_connection(db_path)) as conn, conn:
        cursor = conn.execute(
            "INSERT INTO app_user (user_name, email, password_hash, staff_id, role) "
            "VALUES (?, ?, ?, ?, ?)",
            (user_name, email, password_hash, staff_id, role),
        )
        return cursor.lastrowid


def get_user(user_id, db_path=None):
    with closing(get_connection(db_path)) as conn:
        return _one(conn.execute("SELECT * FROM app_user WHERE user_id = ?", (user_id,)).fetchone())


def get_user_by_email(email, db_path=None):
    with closing(get_connection(db_path)) as conn:
        return _one(conn.execute("SELECT * FROM app_user WHERE email = ?", (email,)).fetchone())


# ---------------------------------------------------------------- properties

def normalise_eircode(text):
    """Tidy what the user typed (capitals, no spaces) and check the standard layout."""
    tidy = "".join((text or "").split()).upper()
    if not EIRCODE_PATTERN.match(tidy):
        raise RuleError("That Eircode doesn't look right. It should look like N37 AB12.")
    return tidy


def add_property(acting_user_id, property_reference, homeowner_name, address, eircode,
                 project_manager=None, db_path=None):
    """Business rule 2: only a Project Manager adds properties. New ones start at Pre Works."""
    eircode = normalise_eircode(eircode)
    check_lengths(property_reference=property_reference, homeowner_name=homeowner_name,
                  address=address, project_manager=project_manager)
    with closing(get_connection(db_path)) as conn, conn:
        _require_role(conn, acting_user_id, PROJECT_MANAGER, "add a property")
        try:
            conn.execute(
                "INSERT INTO scheme_property "
                "(property_reference, homeowner_name, address, eircode, project_manager) "
                "VALUES (?, ?, ?, ?, ?)",
                (property_reference, homeowner_name, address, eircode, project_manager),
            )
        except sqlite3.IntegrityError as error:
            # schema/003_unique_eircode.sql: one property per Eircode
            if "scheme_property.eircode" in str(error):
                raise RuleError(
                    f"Eircode {eircode} is already used by another property. "
                    "Check this house isn't already in the scheme.") from error
            raise
    return property_reference


def get_property(property_reference, db_path=None):
    with closing(get_connection(db_path)) as conn:
        return _one(conn.execute(
            "SELECT * FROM scheme_property WHERE property_reference = ?",
            (property_reference,)).fetchone())


def list_properties(include_archived=False, db_path=None):
    """For the surveyor's drop-down list. Archived properties are hidden unless asked for."""
    with closing(get_connection(db_path)) as conn:
        rows = conn.execute(
            "SELECT * FROM scheme_property WHERE (? = 1 OR is_archived = 0) "
            "ORDER BY property_reference",
            (1 if include_archived else 0,),
        )
        return [dict(r) for r in rows]


def set_property_stage(acting_user_id, property_reference, stage, db_path=None):
    """Business rule 2: only a Project Manager moves the stage on.
    Returns True if changed, False if there is no such property."""
    with closing(get_connection(db_path)) as conn, conn:
        _require_role(conn, acting_user_id, PROJECT_MANAGER, "change a property's stage")
        cursor = conn.execute(
            "UPDATE scheme_property SET current_stage = ? WHERE property_reference = ?",
            (stage, property_reference),
        )
        return cursor.rowcount == 1


def archive_property(acting_user_id, property_reference, db_path=None):
    """Takes a property out of the active programme without deleting its history."""
    with closing(get_connection(db_path)) as conn, conn:
        _require_role(conn, acting_user_id, PROJECT_MANAGER, "archive a property")
        cursor = conn.execute(
            "UPDATE scheme_property SET is_archived = 1 WHERE property_reference = ?",
            (property_reference,),
        )
        return cursor.rowcount == 1


def delete_property(acting_user_id, property_reference, db_path=None):
    """Returns True if deleted, False if not found.
    Raises InUseError if it has checklists (ON DELETE RESTRICT)."""
    try:
        with closing(get_connection(db_path)) as conn, conn:
            _require_role(conn, acting_user_id, PROJECT_MANAGER, "delete a property")
            cursor = conn.execute(
                "DELETE FROM scheme_property WHERE property_reference = ?", (property_reference,))
            return cursor.rowcount == 1
    except sqlite3.IntegrityError as error:
        raise InUseError(
            "This property has inspection checklists, so it can't be deleted. Archive it instead."
        ) from error


# ---------------------------------------------------------------- checklists

def start_checklist(surveyor_id, property_reference, db_path=None):
    """Business rule 1: the inspection type comes from the property's stage.
    Creates the checklist and its four measure rows together (all or nothing).
    Returns the new checklist_id."""
    with closing(get_connection(db_path)) as conn, conn:
        _require_role(conn, surveyor_id, SURVEYOR, "start a checklist")
        prop = conn.execute(
            "SELECT current_stage, is_archived FROM scheme_property WHERE property_reference = ?",
            (property_reference,),
        ).fetchone()
        if prop is None:
            raise RuleError("There is no property with that reference.")
        if prop["is_archived"]:
            raise RuleError("That property is archived, so a checklist can't be started.")
        inspection_type = INSPECTION_FOR_STAGE.get(prop["current_stage"])
        if inspection_type is None:
            raise RuleError(
                f"The property is at '{prop['current_stage']}'. Checklists can only be started "
                "at Pre Works or Works Completed.")
        try:
            cursor = conn.execute(
                "INSERT INTO house_checklist (property_reference, surveyor_id, inspection_type) "
                "VALUES (?, ?, ?)",
                (property_reference, surveyor_id, inspection_type),
            )
        except sqlite3.IntegrityError as error:
            if "UNIQUE" in str(error):
                raise RuleError(
                    f"This property already has a {inspection_type} checklist.") from error
            raise
        checklist_id = cursor.lastrowid
        conn.executemany(
            "INSERT INTO checklist_measure (checklist_id, measure) VALUES (?, ?)",
            [(checklist_id, measure) for measure in MEASURES],
        )
        return checklist_id


def get_checklist(checklist_id, db_path=None):
    with closing(get_connection(db_path)) as conn:
        return _one(conn.execute(
            "SELECT c.*, p.address, p.eircode, u.user_name AS surveyor_name "
            "FROM house_checklist AS c "
            "JOIN scheme_property AS p ON p.property_reference = c.property_reference "
            "JOIN app_user AS u ON u.user_id = c.surveyor_id "
            "WHERE c.checklist_id = ?",
            (checklist_id,)).fetchone())


def list_checklists(status=None, db_path=None):
    """All checklists, newest first. status='Submitted' gives the PM's review queue."""
    with closing(get_connection(db_path)) as conn:
        rows = conn.execute(
            "SELECT c.*, p.address FROM house_checklist AS c "
            "JOIN scheme_property AS p ON p.property_reference = c.property_reference "
            "WHERE (? IS NULL OR c.status = ?) "
            "ORDER BY c.survey_date DESC, c.checklist_id DESC",
            (status, status),
        )
        return [dict(r) for r in rows]


def list_properties_with_checklists(include_archived=False, db_path=None):
    """Properties with the id and status of their Pre and Post Works checklists, for the home page."""
    with closing(get_connection(db_path)) as conn:
        rows = conn.execute(
            "SELECT p.*, "
            "pre.checklist_id AS pre_id, pre.status AS pre_status, "
            "post.checklist_id AS post_id, post.status AS post_status "
            "FROM scheme_property AS p "
            "LEFT JOIN house_checklist AS pre "
            "  ON pre.property_reference = p.property_reference AND pre.inspection_type = 'Pre Works' "
            "LEFT JOIN house_checklist AS post "
            "  ON post.property_reference = p.property_reference AND post.inspection_type = 'Post Works' "
            "WHERE (? = 1 OR p.is_archived = 0) "
            "ORDER BY p.property_reference",
            (1 if include_archived else 0,),
        )
        return [dict(r) for r in rows]


# ---------------------------------------------------------------- measures

def list_measures(checklist_id, db_path=None):
    with closing(get_connection(db_path)) as conn:
        rows = conn.execute(
            "SELECT * FROM checklist_measure WHERE checklist_id = ? ORDER BY checklist_measure_id",
            (checklist_id,),
        )
        return [dict(r) for r in rows]


def get_measure_by_id(checklist_measure_id, db_path=None):
    with closing(get_connection(db_path)) as conn:
        return _one(conn.execute(
            "SELECT * FROM checklist_measure WHERE checklist_measure_id = ?",
            (checklist_measure_id,)).fetchone())


def get_measure(checklist_id, measure, db_path=None):
    with closing(get_connection(db_path)) as conn:
        return _one(conn.execute(
            "SELECT * FROM checklist_measure WHERE checklist_id = ? AND measure = ?",
            (checklist_id, measure)).fetchone())


def set_applicability(surveyor_id, checklist_measure_id, applicability, db_path=None):
    """Mark a measure Applicable or Not Applicable. A measure that already has areas or
    photos can't be switched away from Applicable until they're removed."""
    with closing(get_connection(db_path)) as conn, conn:
        row = _checklist_for_measure(conn, checklist_measure_id)
        if row is None:
            return False
        _require_editable(row, surveyor_id)
        if applicability != "Applicable":
            used = conn.execute(
                "SELECT (SELECT COUNT(*) FROM attic_insulation_area WHERE checklist_measure_id = ?)"
                " + (SELECT COUNT(*) FROM cwi_area WHERE checklist_measure_id = ?)"
                " + (SELECT COUNT(*) FROM ewi_area WHERE checklist_measure_id = ?)"
                " + (SELECT COUNT(*) FROM internal_area WHERE checklist_measure_id = ?)"
                " + (SELECT COUNT(*) FROM photograph WHERE checklist_measure_id = ?)",
                (checklist_measure_id,) * 5,
            ).fetchone()[0]
            if used:
                raise RuleError("Remove this measure's sections and photos before changing it.")
        conn.execute(
            "UPDATE checklist_measure SET applicability = ? WHERE checklist_measure_id = ?",
            (applicability, checklist_measure_id),
        )
        return True


# ---------------------------------------------------------------- area photos (rule 10)
# Photos name their area by text (area_label), for attic, cavity, external and internal wall
# areas alike.

def _rename_area_photos(conn, checklist_measure_id, old_name, new_name):
    """Business rule 10: a rename carries over to the photos labelled with the old name."""
    if new_name and new_name != old_name:
        conn.execute(
            "UPDATE photograph SET area_label = ? "
            "WHERE checklist_measure_id = ? AND area_label = ?",
            (new_name, checklist_measure_id, old_name),
        )


def _refuse_if_area_has_photos(conn, checklist_measure_id, area_name):
    """Business rule 10: an area can't be removed while photos are labelled with its name."""
    photos = conn.execute(
        "SELECT COUNT(*) FROM photograph WHERE checklist_measure_id = ? AND area_label = ?",
        (checklist_measure_id, area_name),
    ).fetchone()[0]
    if photos:
        raise RuleError(f"Delete the photos of {area_name} first, then remove the section.")


# ---------------------------------------------------------------- attic areas

def add_attic_area(surveyor_id, checklist_measure_id, db_path=None, **fields):
    """Business rule 6: only under an Applicable Attic Insulation measure.
    fields are the attic_insulation_area columns (see ATTIC_FIELDS)."""
    unknown = set(fields) - set(ATTIC_FIELDS)
    if unknown:
        raise TypeError(f"Unknown attic field(s): {sorted(unknown)}")
    check_lengths(area_name=fields.get("area_name"), attic_notes=fields.get("attic_notes"))
    values = [fields.get(name) for name in ATTIC_FIELDS]
    with closing(get_connection(db_path)) as conn, conn:
        row = _checklist_for_measure(conn, checklist_measure_id)
        if row is None:
            raise RuleError("That measure doesn't exist.")
        _require_editable(row, surveyor_id)
        if row["measure"] != "Attic Insulation":
            raise RuleError("Attic sections can only be added under Attic Insulation.")
        if row["applicability"] != "Applicable":
            raise RuleError("Mark Attic Insulation as Applicable before adding attic sections.")
        cursor = conn.execute(
            "INSERT INTO attic_insulation_area (checklist_measure_id, area_name, "
            "attic_insulation_m2, existing_attic_depth_mm, roof_vents_required, "
            "soffit_vents_required, sloping_ceiling_insulation_m2, tiles_to_be_lifted, "
            "flat_roof_insulation_m2, attic_hatch_to_be_cut, attic_notes) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [checklist_measure_id, *values],
        )
        return cursor.lastrowid


def get_attic_area(attic_area_id, db_path=None):
    with closing(get_connection(db_path)) as conn:
        return _one(conn.execute(
            "SELECT * FROM attic_insulation_area WHERE attic_area_id = ?",
            (attic_area_id,)).fetchone())


def list_attic_areas(checklist_measure_id, db_path=None):
    with closing(get_connection(db_path)) as conn:
        rows = conn.execute(
            "SELECT * FROM attic_insulation_area WHERE checklist_measure_id = ? "
            "ORDER BY attic_area_id",
            (checklist_measure_id,),
        )
        return [dict(r) for r in rows]


def update_attic_area(surveyor_id, attic_area_id, db_path=None, **fields):
    """Replaces every attic field with the values given. Returns False if not found."""
    unknown = set(fields) - set(ATTIC_FIELDS)
    if unknown:
        raise TypeError(f"Unknown attic field(s): {sorted(unknown)}")
    check_lengths(area_name=fields.get("area_name"), attic_notes=fields.get("attic_notes"))
    values = [fields.get(name) for name in ATTIC_FIELDS]
    with closing(get_connection(db_path)) as conn, conn:
        area = conn.execute(
            "SELECT checklist_measure_id, area_name FROM attic_insulation_area WHERE attic_area_id = ?",
            (attic_area_id,),
        ).fetchone()
        if area is None:
            return False
        _require_editable(_checklist_for_measure(conn, area["checklist_measure_id"]), surveyor_id)
        _rename_area_photos(conn, area["checklist_measure_id"], area["area_name"],
                            fields.get("area_name"))
        conn.execute(
            "UPDATE attic_insulation_area SET area_name = ?, attic_insulation_m2 = ?, "
            "existing_attic_depth_mm = ?, roof_vents_required = ?, soffit_vents_required = ?, "
            "sloping_ceiling_insulation_m2 = ?, tiles_to_be_lifted = ?, "
            "flat_roof_insulation_m2 = ?, attic_hatch_to_be_cut = ?, attic_notes = ? "
            "WHERE attic_area_id = ?",
            [*values, attic_area_id],
        )
        return True


def delete_attic_area(surveyor_id, attic_area_id, db_path=None):
    """Business rule 10: refused while photos are labelled with this area's name,
    so a photo is never left pointing at an area that's gone."""
    with closing(get_connection(db_path)) as conn, conn:
        area = conn.execute(
            "SELECT checklist_measure_id, area_name FROM attic_insulation_area WHERE attic_area_id = ?",
            (attic_area_id,),
        ).fetchone()
        if area is None:
            return False
        _require_editable(_checklist_for_measure(conn, area["checklist_measure_id"]), surveyor_id)
        _refuse_if_area_has_photos(conn, area["checklist_measure_id"], area["area_name"])
        conn.execute("DELETE FROM attic_insulation_area WHERE attic_area_id = ?", (attic_area_id,))
        return True


# ---------------------------------------------------------------- cavity wall areas (Phase 2)

def add_cwi_area(surveyor_id, checklist_measure_id, db_path=None, **fields):
    """Business rule 6: only under an Applicable Cavity Wall Insulation measure.
    fields are the cwi_area columns (see CWI_FIELDS)."""
    unknown = set(fields) - set(CWI_FIELDS)
    if unknown:
        raise TypeError(f"Unknown cavity field(s): {sorted(unknown)}")
    check_lengths(area_name=fields.get("area_name"), cavity_notes=fields.get("cavity_notes"))
    values = [fields.get(name) for name in CWI_FIELDS]
    with closing(get_connection(db_path)) as conn, conn:
        row = _checklist_for_measure(conn, checklist_measure_id)
        if row is None:
            raise RuleError("That measure doesn't exist.")
        _require_editable(row, surveyor_id)
        if row["measure"] != "Cavity Wall Insulation":
            raise RuleError("Cavity wall sections can only be added under Cavity Wall Insulation.")
        if row["applicability"] != "Applicable":
            raise RuleError("Mark Cavity Wall Insulation as Applicable before adding cavity wall sections.")
        cursor = conn.execute(
            "INSERT INTO cwi_area (checklist_measure_id, area_name, cavity_insulation_m2, "
            "cavity_depth_mm, cavity_core_vents_required, cavity_vent_covers_required, "
            "cavity_mechanical_fans_required, cavity_notes) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            [checklist_measure_id, *values],
        )
        return cursor.lastrowid


def get_cwi_area(cwi_area_id, db_path=None):
    with closing(get_connection(db_path)) as conn:
        return _one(conn.execute(
            "SELECT * FROM cwi_area WHERE cwi_area_id = ?", (cwi_area_id,)).fetchone())


def list_cwi_areas(checklist_measure_id, db_path=None):
    with closing(get_connection(db_path)) as conn:
        rows = conn.execute(
            "SELECT * FROM cwi_area WHERE checklist_measure_id = ? ORDER BY cwi_area_id",
            (checklist_measure_id,),
        )
        return [dict(r) for r in rows]


def update_cwi_area(surveyor_id, cwi_area_id, db_path=None, **fields):
    """Replaces every cavity field with the values given. Returns False if not found."""
    unknown = set(fields) - set(CWI_FIELDS)
    if unknown:
        raise TypeError(f"Unknown cavity field(s): {sorted(unknown)}")
    check_lengths(area_name=fields.get("area_name"), cavity_notes=fields.get("cavity_notes"))
    values = [fields.get(name) for name in CWI_FIELDS]
    with closing(get_connection(db_path)) as conn, conn:
        area = conn.execute(
            "SELECT checklist_measure_id, area_name FROM cwi_area WHERE cwi_area_id = ?",
            (cwi_area_id,),
        ).fetchone()
        if area is None:
            return False
        _require_editable(_checklist_for_measure(conn, area["checklist_measure_id"]), surveyor_id)
        _rename_area_photos(conn, area["checklist_measure_id"], area["area_name"],
                            fields.get("area_name"))
        conn.execute(
            "UPDATE cwi_area SET area_name = ?, cavity_insulation_m2 = ?, cavity_depth_mm = ?, "
            "cavity_core_vents_required = ?, cavity_vent_covers_required = ?, "
            "cavity_mechanical_fans_required = ?, cavity_notes = ? "
            "WHERE cwi_area_id = ?",
            [*values, cwi_area_id],
        )
        return True


def delete_cwi_area(surveyor_id, cwi_area_id, db_path=None):
    """Business rule 10: refused while photos are labelled with this area's name."""
    with closing(get_connection(db_path)) as conn, conn:
        area = conn.execute(
            "SELECT checklist_measure_id, area_name FROM cwi_area WHERE cwi_area_id = ?",
            (cwi_area_id,),
        ).fetchone()
        if area is None:
            return False
        _require_editable(_checklist_for_measure(conn, area["checklist_measure_id"]), surveyor_id)
        _refuse_if_area_has_photos(conn, area["checklist_measure_id"], area["area_name"])
        conn.execute("DELETE FROM cwi_area WHERE cwi_area_id = ?", (cwi_area_id,))
        return True


# ---------------------------------------------------------------- external wall areas (Phase 3)

def _ewi_values(fields):
    """Check an external wall area's fields and return them in EWI_FIELDS order."""
    unknown = set(fields) - set(EWI_FIELDS)
    if unknown:
        raise TypeError(f"Unknown external wall field(s): {sorted(unknown)}")
    fields = dict(fields)
    if fields.get("existing_external_wall_finish") != "Other":
        # The description only belongs with Other, so a stale one isn't kept.
        fields["other_external_wall_finish"] = None
    elif not (fields.get("other_external_wall_finish") or "").strip():
        raise RuleError("Describe the wall finish when you pick Other.")
    check_lengths(area_name=fields.get("area_name"),
                  other_external_wall_finish=fields.get("other_external_wall_finish"),
                  external_insulation_notes=fields.get("external_insulation_notes"))
    return [fields.get(name) for name in EWI_FIELDS]


def add_ewi_area(surveyor_id, checklist_measure_id, db_path=None, **fields):
    """Business rule 6: only under an Applicable External Wall Insulation measure.
    fields are the ewi_area columns (see EWI_FIELDS)."""
    values = _ewi_values(fields)
    with closing(get_connection(db_path)) as conn, conn:
        row = _checklist_for_measure(conn, checklist_measure_id)
        if row is None:
            raise RuleError("That measure doesn't exist.")
        _require_editable(row, surveyor_id)
        if row["measure"] != "External Wall Insulation":
            raise RuleError("External wall sections can only be added under External Wall Insulation.")
        if row["applicability"] != "Applicable":
            raise RuleError("Mark External Wall Insulation as Applicable before adding "
                            "external wall areas.")
        cursor = conn.execute(
            "INSERT INTO ewi_area (checklist_measure_id, area_name, external_insulation_m2, "
            "existing_external_wall_finish, other_external_wall_finish, "
            "external_core_vents_required, external_insulation_notes) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            [checklist_measure_id, *values],
        )
        return cursor.lastrowid


def get_ewi_area(ewi_area_id, db_path=None):
    with closing(get_connection(db_path)) as conn:
        return _one(conn.execute(
            "SELECT * FROM ewi_area WHERE ewi_area_id = ?", (ewi_area_id,)).fetchone())


def list_ewi_areas(checklist_measure_id, db_path=None):
    with closing(get_connection(db_path)) as conn:
        rows = conn.execute(
            "SELECT * FROM ewi_area WHERE checklist_measure_id = ? ORDER BY ewi_area_id",
            (checklist_measure_id,),
        )
        return [dict(r) for r in rows]


def update_ewi_area(surveyor_id, ewi_area_id, db_path=None, **fields):
    """Replaces every external wall field with the values given. Returns False if not found."""
    values = _ewi_values(fields)
    with closing(get_connection(db_path)) as conn, conn:
        area = conn.execute(
            "SELECT checklist_measure_id, area_name FROM ewi_area WHERE ewi_area_id = ?",
            (ewi_area_id,),
        ).fetchone()
        if area is None:
            return False
        _require_editable(_checklist_for_measure(conn, area["checklist_measure_id"]), surveyor_id)
        _rename_area_photos(conn, area["checklist_measure_id"], area["area_name"],
                            fields.get("area_name"))
        conn.execute(
            "UPDATE ewi_area SET area_name = ?, external_insulation_m2 = ?, "
            "existing_external_wall_finish = ?, other_external_wall_finish = ?, "
            "external_core_vents_required = ?, external_insulation_notes = ? "
            "WHERE ewi_area_id = ?",
            [*values, ewi_area_id],
        )
        return True


def delete_ewi_area(surveyor_id, ewi_area_id, db_path=None):
    """Business rule 10: refused while photos are labelled with this area's name."""
    with closing(get_connection(db_path)) as conn, conn:
        area = conn.execute(
            "SELECT checklist_measure_id, area_name FROM ewi_area WHERE ewi_area_id = ?",
            (ewi_area_id,),
        ).fetchone()
        if area is None:
            return False
        _require_editable(_checklist_for_measure(conn, area["checklist_measure_id"]), surveyor_id)
        _refuse_if_area_has_photos(conn, area["checklist_measure_id"], area["area_name"])
        conn.execute("DELETE FROM ewi_area WHERE ewi_area_id = ?", (ewi_area_id,))
        return True


# ---------------------------------------------------------------- internal wall areas (Phase 3)

def _internal_values(fields):
    """Check an internal wall area's fields and return them in INTERNAL_FIELDS order."""
    unknown = set(fields) - set(INTERNAL_FIELDS)
    if unknown:
        raise TypeError(f"Unknown internal wall field(s): {sorted(unknown)}")
    check_lengths(area_name=fields.get("area_name"),
                  internal_insulation_notes=fields.get("internal_insulation_notes"))
    return [fields.get(name) for name in INTERNAL_FIELDS]


def add_internal_area(surveyor_id, checklist_measure_id, db_path=None, **fields):
    """Business rule 6: only under an Applicable Internal Wall Insulation measure.
    fields are the internal_area columns (see INTERNAL_FIELDS)."""
    values = _internal_values(fields)
    with closing(get_connection(db_path)) as conn, conn:
        row = _checklist_for_measure(conn, checklist_measure_id)
        if row is None:
            raise RuleError("That measure doesn't exist.")
        _require_editable(row, surveyor_id)
        if row["measure"] != "Internal Wall Insulation":
            raise RuleError("Internal wall sections can only be added under Internal Wall Insulation.")
        if row["applicability"] != "Applicable":
            raise RuleError("Mark Internal Wall Insulation as Applicable before adding "
                            "internal wall areas.")
        cursor = conn.execute(
            "INSERT INTO internal_area (checklist_measure_id, area_name, internal_insulation_m2, "
            "internal_core_vents_required, internal_vent_covers_required, "
            "internal_mechanical_fans_required, internal_insulation_notes) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            [checklist_measure_id, *values],
        )
        return cursor.lastrowid


def get_internal_area(internal_area_id, db_path=None):
    with closing(get_connection(db_path)) as conn:
        return _one(conn.execute(
            "SELECT * FROM internal_area WHERE internal_area_id = ?",
            (internal_area_id,)).fetchone())


def list_internal_areas(checklist_measure_id, db_path=None):
    with closing(get_connection(db_path)) as conn:
        rows = conn.execute(
            "SELECT * FROM internal_area WHERE checklist_measure_id = ? ORDER BY internal_area_id",
            (checklist_measure_id,),
        )
        return [dict(r) for r in rows]


def update_internal_area(surveyor_id, internal_area_id, db_path=None, **fields):
    """Replaces every internal wall field with the values given. Returns False if not found."""
    values = _internal_values(fields)
    with closing(get_connection(db_path)) as conn, conn:
        area = conn.execute(
            "SELECT checklist_measure_id, area_name FROM internal_area WHERE internal_area_id = ?",
            (internal_area_id,),
        ).fetchone()
        if area is None:
            return False
        _require_editable(_checklist_for_measure(conn, area["checklist_measure_id"]), surveyor_id)
        _rename_area_photos(conn, area["checklist_measure_id"], area["area_name"],
                            fields.get("area_name"))
        conn.execute(
            "UPDATE internal_area SET area_name = ?, internal_insulation_m2 = ?, "
            "internal_core_vents_required = ?, internal_vent_covers_required = ?, "
            "internal_mechanical_fans_required = ?, internal_insulation_notes = ? "
            "WHERE internal_area_id = ?",
            [*values, internal_area_id],
        )
        return True


def delete_internal_area(surveyor_id, internal_area_id, db_path=None):
    """Business rule 10: refused while photos are labelled with this area's name."""
    with closing(get_connection(db_path)) as conn, conn:
        area = conn.execute(
            "SELECT checklist_measure_id, area_name FROM internal_area WHERE internal_area_id = ?",
            (internal_area_id,),
        ).fetchone()
        if area is None:
            return False
        _require_editable(_checklist_for_measure(conn, area["checklist_measure_id"]), surveyor_id)
        _refuse_if_area_has_photos(conn, area["checklist_measure_id"], area["area_name"])
        conn.execute("DELETE FROM internal_area WHERE internal_area_id = ?", (internal_area_id,))
        return True


# ---------------------------------------------------------------- photographs

def add_photograph(surveyor_id, checklist_measure_id, file_location, area_label=None,
                   photo_caption=None, db_path=None):
    """Records a photo already saved at file_location. Only for an Applicable measure.
    Business rule 9: every photo needs an area label or a caption (or both)."""
    check_lengths(area_label=area_label, photo_caption=photo_caption)
    if not (area_label or "").strip() and not (photo_caption or "").strip():
        raise RuleError("Give the photo a Section or a Caption, so it says what it shows.")
    with closing(get_connection(db_path)) as conn, conn:
        row = _checklist_for_measure(conn, checklist_measure_id)
        if row is None:
            raise RuleError("That measure doesn't exist.")
        _require_editable(row, surveyor_id)
        if row["applicability"] != "Applicable":
            raise RuleError("Photos can only be added to a measure marked Applicable.")
        cursor = conn.execute(
            "INSERT INTO photograph (checklist_measure_id, file_location, area_label, photo_caption) "
            "VALUES (?, ?, ?, ?)",
            (checklist_measure_id, file_location, area_label, photo_caption),
        )
        return cursor.lastrowid


def get_photograph(photograph_id, db_path=None):
    with closing(get_connection(db_path)) as conn:
        return _one(conn.execute(
            "SELECT * FROM photograph WHERE photograph_id = ?", (photograph_id,)).fetchone())


def delete_photograph(surveyor_id, photograph_id, db_path=None):
    """Week 6 review: a wrong photo can be removed while the checklist is Draft or Returned.
    Returns the photo's file_location so the web layer can delete the file,
    or None if there is no such photo."""
    with closing(get_connection(db_path)) as conn, conn:
        photo = conn.execute(
            "SELECT checklist_measure_id, file_location FROM photograph WHERE photograph_id = ?",
            (photograph_id,),
        ).fetchone()
        if photo is None:
            return None
        _require_editable(_checklist_for_measure(conn, photo["checklist_measure_id"]), surveyor_id)
        conn.execute("DELETE FROM photograph WHERE photograph_id = ?", (photograph_id,))
        return photo["file_location"]


def list_photographs(checklist_measure_id, db_path=None):
    with closing(get_connection(db_path)) as conn:
        rows = conn.execute(
            "SELECT * FROM photograph WHERE checklist_measure_id = ? ORDER BY photograph_id",
            (checklist_measure_id,),
        )
        return [dict(r) for r in rows]


# ---------------------------------------------------------------- review workflow

# The four measures that are split into sections, in the order submit_checklist checks them:
# (measure, word used in messages, SQL listing its sections with no photo of their own).
# The section photo is matched by the photo's Section label (Week 6 testing: an extension is
# really another attic, so each section needs its own photo).
_SECTION_MEASURES = (
    ("Attic Insulation", "attic",
     "SELECT a.checklist_measure_id, a.area_name, "
     "       NOT EXISTS (SELECT 1 FROM photograph AS p "
     "                   WHERE p.checklist_measure_id = a.checklist_measure_id "
     "                   AND p.area_label = a.area_name) AS no_photo "
     "FROM attic_insulation_area AS a "
     "JOIN checklist_measure AS m ON m.checklist_measure_id = a.checklist_measure_id "
     "WHERE m.checklist_id = ? ORDER BY a.attic_area_id"),
    ("Cavity Wall Insulation", "cavity wall",
     "SELECT w.checklist_measure_id, w.area_name, "
     "       NOT EXISTS (SELECT 1 FROM photograph AS p "
     "                   WHERE p.checklist_measure_id = w.checklist_measure_id "
     "                   AND p.area_label = w.area_name) AS no_photo "
     "FROM cwi_area AS w "
     "JOIN checklist_measure AS m ON m.checklist_measure_id = w.checklist_measure_id "
     "WHERE m.checklist_id = ? ORDER BY w.cwi_area_id"),
    ("External Wall Insulation", "external wall",
     "SELECT e.checklist_measure_id, e.area_name, "
     "       NOT EXISTS (SELECT 1 FROM photograph AS p "
     "                   WHERE p.checklist_measure_id = e.checklist_measure_id "
     "                   AND p.area_label = e.area_name) AS no_photo "
     "FROM ewi_area AS e "
     "JOIN checklist_measure AS m ON m.checklist_measure_id = e.checklist_measure_id "
     "WHERE m.checklist_id = ? ORDER BY e.ewi_area_id"),
    ("Internal Wall Insulation", "internal wall",
     "SELECT i.checklist_measure_id, i.area_name, "
     "       NOT EXISTS (SELECT 1 FROM photograph AS p "
     "                   WHERE p.checklist_measure_id = i.checklist_measure_id "
     "                   AND p.area_label = i.area_name) AS no_photo "
     "FROM internal_area AS i "
     "JOIN checklist_measure AS m ON m.checklist_measure_id = i.checklist_measure_id "
     "WHERE m.checklist_id = ? ORDER BY i.internal_area_id"),
)


def _whats_left(conn, checklist_id):
    """Business rule 5, as a list of everything still stopping this checklist being submitted.

    Week 8, Phase 5: the checklist page shows this list and submit_checklist refuses while
    it isn't empty, so the page and the Submit button can never disagree. Each item is a dict:
    rule ("unmarked", "photo", "section" or "section_photo"), checklist_measure_id, measure,
    section (the section's name, or None) and text (what to do, for the page).
    Listed in page order; submit_checklist still checks the rules in its usual order.
    """
    measures = conn.execute(
        "SELECT m.checklist_measure_id, m.measure, m.applicability, "
        "       EXISTS (SELECT 1 FROM photograph AS p "
        "               WHERE p.checklist_measure_id = m.checklist_measure_id) AS has_photo "
        "FROM checklist_measure AS m WHERE m.checklist_id = ? ORDER BY m.checklist_measure_id",
        (checklist_id,)).fetchall()
    section_rows = {name: conn.execute(sql, (checklist_id,)).fetchall()
                    for name, _word, sql in _SECTION_MEASURES}
    has_sections = {row["checklist_measure_id"]
                    for rows in section_rows.values() for row in rows}

    def item(rule, m, text, section=None):
        return {"rule": rule, "checklist_measure_id": m["checklist_measure_id"],
                "measure": m["measure"], "section": section, "text": text}

    left = []
    for m in measures:
        if m["applicability"] == "Not Assessed":
            left.append(item("unmarked", m, f"Mark {m['measure']} as Applicable or Not Applicable."))
    for m in measures:
        # A measure with sections is covered by the section photo check instead, which names
        # every section still needing a photo.
        if (m["applicability"] == "Applicable" and not m["has_photo"]
                and m["checklist_measure_id"] not in has_sections):
            left.append(item("photo", m, f"Add at least one photo to {m['measure']}."))
    by_id = {m["checklist_measure_id"]: m for m in measures}
    for name, word, _sql in _SECTION_MEASURES:
        for m in measures:
            if (m["measure"] == name and m["applicability"] == "Applicable"
                    and m["checklist_measure_id"] not in has_sections):
                left.append(item("section", m, f"Add at least one {word} section to {name}."))
        for row in section_rows[name]:
            if row["no_photo"]:
                left.append(item("section_photo", by_id[row["checklist_measure_id"]],
                                 f"Add a photo of the {word} section {row['area_name']}.",
                                 section=row["area_name"]))
    # For the page: in the same order as the measures on it, and within a measure in the
    # order the surveyor does things (mark it, add a section, then photos).
    position = {m["checklist_measure_id"]: n for n, m in enumerate(measures)}
    step = {"unmarked": 0, "section": 1, "photo": 2, "section_photo": 3}
    left.sort(key=lambda i: (position[i["checklist_measure_id"]], step[i["rule"]]))
    return left


def whats_left(checklist_id, db_path=None):
    """What's still stopping this checklist being submitted (see _whats_left)."""
    with closing(get_connection(db_path)) as conn:
        return _whats_left(conn, checklist_id)


def _submit_refusal(left):
    """The message submit_checklist shows, from the first rule still not met (same wording and
    order as before Phase 5)."""
    def names(rule, key, measure=None):
        return [i[key] for i in left
                if i["rule"] == rule and (measure is None or i["measure"] == measure)]
    unmarked = names("unmarked", "measure")
    if unmarked:
        return "Mark every measure first. Still to do: " + ", ".join(unmarked) + "."
    no_photo = names("photo", "measure")
    if no_photo:
        return "Add at least one photo for: " + ", ".join(no_photo) + "."
    for name, word, _sql in _SECTION_MEASURES:
        if names("section", "measure", name):
            return (f"Add at least one {word} section before you submit: "
                    f"{name} is marked Applicable but has no sections.")
        missing = names("section_photo", "section", name)
        if missing:
            return (f"Each {word} section needs its own photo. Missing a photo: "
                    + ", ".join(missing) + ". When you add a photo, pick its section "
                    "in the Section box.")
    return None


def submit_checklist(surveyor_id, checklist_id, db_path=None):
    """Business rule 5: every measure marked, an Applicable attic, cavity wall, external wall
    or internal wall has a section, every Applicable measure has a photo, and every attic,
    cavity wall, external wall and internal wall section has a photo of its own.
    The rules themselves are in _whats_left, shared with the checklist page (Week 8, Phase 5).
    Returns False if there is no such checklist."""
    with closing(get_connection(db_path)) as conn, conn:
        checklist = conn.execute(
            "SELECT surveyor_id, status FROM house_checklist WHERE checklist_id = ?",
            (checklist_id,),
        ).fetchone()
        if checklist is None:
            return False
        _require_editable(checklist, surveyor_id)
        left = _whats_left(conn, checklist_id)
        if left:
            raise RuleError(_submit_refusal(left))
        conn.execute(
            "UPDATE house_checklist SET status = 'Submitted' WHERE checklist_id = ?",
            (checklist_id,),
        )
        return True


def _review(pm_id, checklist_id, new_status, comments, db_path):
    check_lengths(review_comments=comments)
    with closing(get_connection(db_path)) as conn, conn:
        _require_role(conn, pm_id, PROJECT_MANAGER, "review a checklist")
        row = conn.execute(
            "SELECT status FROM house_checklist WHERE checklist_id = ?", (checklist_id,)
        ).fetchone()
        if row is None:
            return False
        if row["status"] != "Submitted":
            raise RuleError(f"Only a Submitted checklist can be reviewed. This one is {row['status']}.")
        conn.execute(
            "UPDATE house_checklist SET status = ?, reviewer_id = ?, review_comments = ? "
            "WHERE checklist_id = ?",
            (new_status, pm_id, comments, checklist_id),
        )
        return True


def approve_checklist(pm_id, checklist_id, comments=None, db_path=None):
    """Business rule 7. Returns False if there is no such checklist."""
    return _review(pm_id, checklist_id, "Approved", comments, db_path)


def return_checklist(pm_id, checklist_id, comments, db_path=None):
    """Business rule 7: returning needs a comment. Returns False if not found."""
    if not (comments or "").strip():
        raise RuleError("Say what needs fixing when you return a checklist.")
    return _review(pm_id, checklist_id, "Returned", comments, db_path)


# ---------------------------------------------------------------- EWI approval webhook (CA1 automation #1)

def record_ewi_approval(submission_id, property_reference, proposed_finish, today, db_path=None):
    """Store an approved EWI finish and give it a reference like EWI-20261208-0001.
    If this submission_id was seen before, nothing new is stored and the first
    reference is returned again. Returns (reference, is_new).
    today is a date, passed in so tests can fix it."""
    with closing(get_connection(db_path)) as conn, conn:
        existing = conn.execute(
            "SELECT reference FROM ewi_approval WHERE submission_id = ?", (submission_id,)
        ).fetchone()
        if existing is not None:
            return existing["reference"], False
        prefix = "EWI-" + today.strftime("%Y%m%d") + "-"
        count = conn.execute(
            "SELECT COUNT(*) FROM ewi_approval WHERE reference LIKE ?", (prefix + "%",)
        ).fetchone()[0]
        reference = f"{prefix}{count + 1:04d}"
        conn.execute(
            "INSERT INTO ewi_approval (submission_id, reference, property_reference, proposed_finish) "
            "VALUES (?, ?, ?, ?)",
            (submission_id, reference, property_reference, proposed_finish),
        )
        return reference, True
