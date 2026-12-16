"""House Checklist: the Flask web app.

Run it (after: python tools/migrate.py app.db and python seed.py):
    Windows:  python app.py
    Mac:      python3 app.py
Then open http://127.0.0.1:5000

All database work happens in db.py. This file only deals with web pages:
who is logged in, what they may see, and turning form fields into db calls.
"""
import hmac
import os
import re
import secrets
import sqlite3
import uuid
from datetime import date
from functools import wraps

from flask import (
    Flask,
    abort,
    flash,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    send_from_directory,
    session,
    url_for,
)
from werkzeug.security import check_password_hash

import db

app = Flask(__name__)
# The secret key signs the login cookie. It comes from the environment, never from code.
# Without one, a random key is made at start-up (fine on your own computer, but
# everyone is logged out whenever the app restarts).
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # photos up to 10 MB
# Photos are saved outside the code, in instance/ (which .gitignore keeps out of Git).
app.config["PHOTO_FOLDER"] = os.environ.get(
    "PHOTO_FOLDER", os.path.join(app.instance_path, "photos"))

PHOTO_TYPES = {"jpg", "jpeg", "png"}
YES_NO_FIELDS = ("roof_vents_required", "soffit_vents_required",
                 "tiles_to_be_lifted", "attic_hatch_to_be_cut")
# Yes / No like the attic (Seona, 10 Dec): 1 is Yes, 0 is No.
CAVITY_YES_NO_FIELDS = ("cavity_core_vents_required", "cavity_vent_covers_required",
                        "cavity_mechanical_fans_required")
# Same three questions for internal walls (Seona, 11 Dec).
INTERNAL_YES_NO_FIELDS = ("internal_core_vents_required", "internal_vent_covers_required",
                          "internal_mechanical_fans_required")


# ---------------------------------------------------------------- login

@app.before_request
def load_user():
    user_id = session.get("user_id")
    g.user = db.get_user(user_id) if user_id else None


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


def role_required(role):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if g.user is None:
                return redirect(url_for("login", next=request.path))
            if g.user["role"] != role:
                abort(403)
            return view(*args, **kwargs)
        return wrapped
    return decorator


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        user = db.get_user_by_email(email)
        if user and check_password_hash(user["password_hash"], request.form.get("password", "")):
            session.clear()
            session["user_id"] = user["user_id"]
            next_page = request.args.get("next", "")
            # Only follow links inside this site, never to another website.
            if not next_page.startswith("/") or next_page.startswith("//"):
                next_page = url_for("index")
            return redirect(next_page)
        flash("That email and password don't match an account.", "error")
    return render_template("login.html")


@app.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ---------------------------------------------------------------- home and properties

@app.get("/")
@login_required
def index():
    properties = db.list_properties_with_checklists()
    waiting = db.list_checklists(status="Submitted")
    return render_template("index.html", properties=properties, waiting=waiting,
                           stages=db.STAGES)


@app.route("/properties/new", methods=["GET", "POST"])
@role_required(db.PROJECT_MANAGER)
def new_property():
    form = request.form
    if request.method == "POST":
        try:
            db.add_property(
                g.user["user_id"],
                form.get("property_reference", "").strip().upper(),
                form.get("homeowner_name", "").strip(),
                form.get("address", "").strip(),
                form.get("eircode", ""),
                form.get("project_manager", "").strip() or None,
            )
        except db.RuleError as error:
            flash(str(error), "error")
        except sqlite3.IntegrityError as error:
            flash(friendly(error), "error")
        else:
            flash("Property added.", "success")
            return redirect(url_for("index"))
        # The form was rejected: show it again with the message, as 400 Bad Request.
        return render_template("property_form.html", form=form), 400
    return render_template("property_form.html", form=form)


@app.post("/properties/<ref>/stage")
@role_required(db.PROJECT_MANAGER)
def change_stage(ref):
    try:
        found = db.set_property_stage(g.user["user_id"], ref, request.form.get("stage"))
    except sqlite3.IntegrityError:
        flash("That isn't one of the stages.", "error")
        return redirect(url_for("index"))
    if not found:
        abort(404)
    flash(f"{ref} moved to {request.form.get('stage')}.", "success")
    return redirect(url_for("index"))


@app.post("/properties/<ref>/archive")
@role_required(db.PROJECT_MANAGER)
def archive(ref):
    if not db.archive_property(g.user["user_id"], ref):
        abort(404)
    flash(f"{ref} archived. Its checklists are kept.", "success")
    return redirect(url_for("index"))


# ---------------------------------------------------------------- checklists

@app.post("/properties/<ref>/checklists")
@role_required(db.SURVEYOR)
def start_checklist(ref):
    try:
        checklist_id = db.start_checklist(g.user["user_id"], ref)
    except db.RuleError as error:
        flash(str(error), "error")
        return redirect(url_for("index"))
    flash("Checklist started. Mark each measure, then add sections and photos.", "success")
    return redirect(url_for("show_checklist", checklist_id=checklist_id))


@app.get("/checklists/<int:checklist_id>")
@login_required
def show_checklist(checklist_id):
    checklist = db.get_checklist(checklist_id)
    if checklist is None:
        abort(404)
    measures = db.list_measures(checklist_id)
    for measure in measures:
        mid = measure["checklist_measure_id"]
        measure["photos"] = db.list_photographs(mid)
        if measure["measure"] == "Attic Insulation":
            measure["areas"] = db.list_attic_areas(mid)
        elif measure["measure"] == "Cavity Wall Insulation":
            measure["areas"] = db.list_cwi_areas(mid)
        elif measure["measure"] == "External Wall Insulation":
            measure["areas"] = db.list_ewi_areas(mid)
        elif measure["measure"] == "Internal Wall Insulation":
            measure["areas"] = db.list_internal_areas(mid)
        else:
            measure["areas"] = []
    can_edit = (g.user["user_id"] == checklist["surveyor_id"]
                and checklist["status"] in db.EDITABLE)
    can_review = (g.user["role"] == db.PROJECT_MANAGER and checklist["status"] == "Submitted")
    # The measure to open after saving something in it (Week 8, Phase 4).
    open_id = request.args.get("open", type=int)
    # Week 8, Phase 5: what's still stopping the submit (the same check submit_checklist uses),
    # and a status for each measure built from it.
    left = db.whats_left(checklist_id) if can_edit else []
    for measure in measures:
        if measure["applicability"] == "Not Assessed":
            measure["readiness"] = "Not marked yet"
        elif any(i["checklist_measure_id"] == measure["checklist_measure_id"] for i in left):
            measure["readiness"] = "Something missing"
        else:
            measure["readiness"] = "Ready"
    return render_template("checklist.html", checklist=checklist, measures=measures,
                           can_edit=can_edit, can_review=can_review, open_id=open_id,
                           left=left)


def measure_or_404(checklist_measure_id):
    measure = db.get_measure_by_id(checklist_measure_id)
    if measure is None:
        abort(404)
    return measure


def form_from_record(record):
    """A saved section as form values, for its edit page.

    The attic areas are stored as REAL, so 48 comes back as 48.0. Shown like that, the
    whole-number check refused the form even when nothing was changed (Week 8 bug), so a
    whole number is shown without the .0.
    """
    def text(value):
        if value is None:
            return ""
        if isinstance(value, float) and value.is_integer():
            return str(int(value))
        return str(value)
    return {key: text(value) for key, value in record.items()}


def back_to_measure(measure):
    """Back to the checklist with this measure's box open and scrolled to (Week 8, Phase 4).

    ?open= tells the page which box to open; #measure- makes the browser scroll to it.
    """
    mid = measure["checklist_measure_id"]
    return redirect(url_for("show_checklist", checklist_id=measure["checklist_id"],
                            open=mid, _anchor=f"measure-{mid}"))


@app.post("/measures/<int:measure_id>/applicability")
@role_required(db.SURVEYOR)
def set_applicability(measure_id):
    measure = measure_or_404(measure_id)
    back = back_to_measure(measure)
    choice = request.form.get("applicability")
    try:
        db.set_applicability(g.user["user_id"], measure_id, choice)
    except db.RuleError as error:
        flash(str(error), "error")
        return back
    except sqlite3.IntegrityError:
        flash("Choose Applicable or Not Applicable.", "error")
        return back
    name = measure["measure"]
    if choice != "Applicable":
        flash(f"{name} marked {choice}.", "success")
        return back
    # Week 6 spec: on site it's nearly always one attic, so open its form straight away.
    if name == "Attic Insulation" and not db.list_attic_areas(measure_id):
        flash("Attic Insulation marked Applicable. Next: fill in the attic section.", "success")
        return redirect(url_for("new_attic_area", measure_id=measure_id))
    # Same for the cavity wall: open its form so the first wall area is filled in straight away.
    if name == "Cavity Wall Insulation" and not db.list_cwi_areas(measure_id):
        flash("Cavity Wall Insulation marked Applicable. Next: fill in the cavity wall section.",
              "success")
        return redirect(url_for("new_cwi_area", measure_id=measure_id))
    # And the external wall.
    if name == "External Wall Insulation" and not db.list_ewi_areas(measure_id):
        flash("External Wall Insulation marked Applicable. Next: fill in the external wall section.",
              "success")
        return redirect(url_for("new_ewi_area", measure_id=measure_id))
    # And the internal wall.
    if name == "Internal Wall Insulation" and not db.list_internal_areas(measure_id):
        flash("Internal Wall Insulation marked Applicable. Next: fill in the internal wall section.",
              "success")
        return redirect(url_for("new_internal_area", measure_id=measure_id))
    flash(f"{name} marked Applicable. Next: add at least one photo.", "success")
    return back


@app.post("/checklists/<int:checklist_id>/submit")
@role_required(db.SURVEYOR)
def submit(checklist_id):
    try:
        found = db.submit_checklist(g.user["user_id"], checklist_id)
    except db.RuleError as error:
        flash(str(error), "error")
        return redirect(url_for("show_checklist", checklist_id=checklist_id))
    if not found:
        abort(404)
    flash("Checklist submitted for review.", "success")
    return redirect(url_for("show_checklist", checklist_id=checklist_id))


@app.post("/checklists/<int:checklist_id>/review")
@role_required(db.PROJECT_MANAGER)
def review(checklist_id):
    decision = request.form.get("decision")
    comments = request.form.get("review_comments", "").strip() or None
    try:
        if decision == "approve":
            found = db.approve_checklist(g.user["user_id"], checklist_id, comments)
        elif decision == "return":
            found = db.return_checklist(g.user["user_id"], checklist_id, comments)
        else:
            abort(400)
    except db.RuleError as error:
        flash(str(error), "error")
        return redirect(url_for("show_checklist", checklist_id=checklist_id))
    if not found:
        abort(404)
    flash("Checklist approved." if decision == "approve" else "Checklist returned to the surveyor.",
          "success")
    return redirect(url_for("index"))


# ---------------------------------------------------------------- attic areas

def attic_fields_from_form(form):
    """Turn the attic form into db values. Raises ValueError if a number isn't a number."""
    def number(name, kind):
        text = form.get(name, "").strip()
        return kind(text) if text else None

    fields = {
        "area_name": form.get("area_name", "").strip() or None,
        # Whole numbers only (migration 005): m² and mm are measured to the nearest whole unit.
        "attic_insulation_m2": number("attic_insulation_m2", int),
        "existing_attic_depth_mm": number("existing_attic_depth_mm", int),
        "sloping_ceiling_insulation_m2": number("sloping_ceiling_insulation_m2", int),
        "flat_roof_insulation_m2": number("flat_roof_insulation_m2", int),
        "attic_notes": form.get("attic_notes", "").strip() or None,
    }
    for name in YES_NO_FIELDS:
        value = form.get(name)
        fields[name] = int(value) if value in ("0", "1") else None
    return fields


def save_attic_area(form, save):
    """Shared by add and edit. Returns an error message, or None if it saved."""
    try:
        save(**attic_fields_from_form(form))
    except ValueError:
        return "Measurements must be whole numbers, for example 48."
    except db.RuleError as error:
        return str(error)
    except sqlite3.IntegrityError as error:
        return friendly(error)
    return None


@app.route("/measures/<int:measure_id>/attic/new", methods=["GET", "POST"])
@role_required(db.SURVEYOR)
def new_attic_area(measure_id):
    measure = measure_or_404(measure_id)
    checklist = db.get_checklist(measure["checklist_id"])  # names the house at the top of the form
    if request.method == "POST":
        error = save_attic_area(
            request.form,
            lambda **fields: db.add_attic_area(g.user["user_id"], measure_id, **fields))
        if error is None:
            flash("Attic section added. Next: add a photo of the attic, "
                  "or add another section (e.g. an extension).", "success")
            return back_to_measure(measure)
        flash(error, "error")
        return render_template("attic_form.html", form=request.form, measure=measure, area=None,
                               checklist=checklist), 400
    return render_template("attic_form.html", form=request.form, measure=measure, area=None,
                           checklist=checklist)


@app.route("/attic/<int:area_id>/edit", methods=["GET", "POST"])
@role_required(db.SURVEYOR)
def edit_attic_area(area_id):
    area = db.get_attic_area(area_id)
    if area is None:
        abort(404)
    measure = db.get_measure_by_id(area["checklist_measure_id"])
    checklist = db.get_checklist(measure["checklist_id"])
    if request.method == "POST":
        error = save_attic_area(
            request.form,
            lambda **fields: db.update_attic_area(g.user["user_id"], area_id, **fields))
        if error is None:
            flash("Attic section saved.", "success")
            return back_to_measure(measure)
        flash(error, "error")
        return render_template("attic_form.html", form=request.form, measure=measure, area=area,
                               checklist=checklist), 400
    form = form_from_record(area)
    return render_template("attic_form.html", form=form, measure=measure, area=area,
                           checklist=checklist)


@app.post("/attic/<int:area_id>/delete")
@role_required(db.SURVEYOR)
def delete_attic_area(area_id):
    area = db.get_attic_area(area_id)
    if area is None:
        abort(404)
    measure = db.get_measure_by_id(area["checklist_measure_id"])
    try:
        db.delete_attic_area(g.user["user_id"], area_id)
        flash("Attic section removed.", "success")
    except db.RuleError as error:
        flash(str(error), "error")
    return back_to_measure(measure)


# ---------------------------------------------------------------- cavity wall areas (Phase 2)

def cwi_fields_from_form(form):
    """Turn the cavity form into db values. Raises ValueError if a number isn't a number."""
    def number(name):
        text = form.get(name, "").strip()
        return int(text) if text else None

    fields = {
        "area_name": form.get("area_name", "").strip() or None,
        # Whole numbers only (migration 006).
        "cavity_insulation_m2": number("cavity_insulation_m2"),
        "cavity_depth_mm": number("cavity_depth_mm"),
        "cavity_notes": form.get("cavity_notes", "").strip() or None,
    }
    for name in CAVITY_YES_NO_FIELDS:
        value = form.get(name)
        fields[name] = int(value) if value in ("0", "1") else None
    return fields


def save_cwi_area(form, save):
    """Shared by add and edit. Returns an error message, or None if it saved."""
    try:
        save(**cwi_fields_from_form(form))
    except ValueError:
        return "Measurements must be whole numbers, for example 35."
    except db.RuleError as error:
        return str(error)
    except sqlite3.IntegrityError as error:
        return friendly(error)
    return None


@app.route("/measures/<int:measure_id>/cavity/new", methods=["GET", "POST"])
@role_required(db.SURVEYOR)
def new_cwi_area(measure_id):
    measure = measure_or_404(measure_id)
    checklist = db.get_checklist(measure["checklist_id"])  # names the house at the top of the form
    if request.method == "POST":
        error = save_cwi_area(
            request.form,
            lambda **fields: db.add_cwi_area(g.user["user_id"], measure_id, **fields))
        if error is None:
            flash("Cavity wall section added. Next: add a photo of that wall, "
                  "or add another wall section.", "success")
            return back_to_measure(measure)
        flash(error, "error")
        return render_template("cavity_form.html", form=request.form, measure=measure, area=None,
                               checklist=checklist), 400
    return render_template("cavity_form.html", form=request.form, measure=measure, area=None,
                           checklist=checklist)


@app.route("/cavity/<int:area_id>/edit", methods=["GET", "POST"])
@role_required(db.SURVEYOR)
def edit_cwi_area(area_id):
    area = db.get_cwi_area(area_id)
    if area is None:
        abort(404)
    measure = db.get_measure_by_id(area["checklist_measure_id"])
    checklist = db.get_checklist(measure["checklist_id"])
    if request.method == "POST":
        error = save_cwi_area(
            request.form,
            lambda **fields: db.update_cwi_area(g.user["user_id"], area_id, **fields))
        if error is None:
            flash("Cavity wall section saved.", "success")
            return back_to_measure(measure)
        flash(error, "error")
        return render_template("cavity_form.html", form=request.form, measure=measure, area=area,
                               checklist=checklist), 400
    form = form_from_record(area)
    return render_template("cavity_form.html", form=form, measure=measure, area=area,
                           checklist=checklist)


@app.post("/cavity/<int:area_id>/delete")
@role_required(db.SURVEYOR)
def delete_cwi_area(area_id):
    area = db.get_cwi_area(area_id)
    if area is None:
        abort(404)
    measure = db.get_measure_by_id(area["checklist_measure_id"])
    try:
        db.delete_cwi_area(g.user["user_id"], area_id)
        flash("Cavity wall section removed.", "success")
    except db.RuleError as error:
        flash(str(error), "error")
    return back_to_measure(measure)


# ---------------------------------------------------------------- external wall areas (Phase 3)

def ewi_fields_from_form(form):
    """Turn the external wall form into db values. Raises ValueError if the area isn't a number."""
    text = form.get("external_insulation_m2", "").strip()
    core_vents = form.get("external_core_vents_required")
    return {
        "area_name": form.get("area_name", "").strip() or None,
        # Whole number only (migration 007).
        "external_insulation_m2": int(text) if text else None,
        "existing_external_wall_finish": form.get("existing_external_wall_finish") or None,
        "other_external_wall_finish": form.get("other_external_wall_finish", "").strip() or None,
        # Yes / No like the attic and cavity: 1 is Yes, 0 is No.
        "external_core_vents_required": int(core_vents) if core_vents in ("0", "1") else None,
        "external_insulation_notes": form.get("external_insulation_notes", "").strip() or None,
    }


def save_ewi_area(form, save):
    """Shared by add and edit. Returns an error message, or None if it saved."""
    try:
        save(**ewi_fields_from_form(form))
    except ValueError:
        return "Measurements must be whole numbers, for example 60."
    except db.RuleError as error:
        return str(error)
    except sqlite3.IntegrityError as error:
        return friendly(error)
    return None


def render_ewi_form(measure, area, form, status=200):
    checklist = db.get_checklist(measure["checklist_id"])  # names the house at the top of the form
    return render_template("ewi_form.html", form=form, measure=measure, area=area,
                           checklist=checklist, finishes=db.EWI_FINISHES), status


@app.route("/measures/<int:measure_id>/ewi/new", methods=["GET", "POST"])
@role_required(db.SURVEYOR)
def new_ewi_area(measure_id):
    measure = measure_or_404(measure_id)
    if request.method == "POST":
        error = save_ewi_area(
            request.form,
            lambda **fields: db.add_ewi_area(g.user["user_id"], measure_id, **fields))
        if error is None:
            flash("External wall section added. Next: add a photo of that wall, "
                  "or add another wall section.", "success")
            return back_to_measure(measure)
        flash(error, "error")
        return render_ewi_form(measure, None, request.form, 400)
    return render_ewi_form(measure, None, request.form)


@app.route("/ewi/<int:area_id>/edit", methods=["GET", "POST"])
@role_required(db.SURVEYOR)
def edit_ewi_area(area_id):
    area = db.get_ewi_area(area_id)
    if area is None:
        abort(404)
    measure = db.get_measure_by_id(area["checklist_measure_id"])
    if request.method == "POST":
        error = save_ewi_area(
            request.form,
            lambda **fields: db.update_ewi_area(g.user["user_id"], area_id, **fields))
        if error is None:
            flash("External wall section saved.", "success")
            return back_to_measure(measure)
        flash(error, "error")
        return render_ewi_form(measure, area, request.form, 400)
    form = form_from_record(area)
    return render_ewi_form(measure, area, form)


@app.post("/ewi/<int:area_id>/delete")
@role_required(db.SURVEYOR)
def delete_ewi_area(area_id):
    area = db.get_ewi_area(area_id)
    if area is None:
        abort(404)
    measure = db.get_measure_by_id(area["checklist_measure_id"])
    try:
        db.delete_ewi_area(g.user["user_id"], area_id)
        flash("External wall section removed.", "success")
    except db.RuleError as error:
        flash(str(error), "error")
    return back_to_measure(measure)


# ---------------------------------------------------------------- internal wall areas (Phase 3)

def internal_fields_from_form(form):
    """Turn the internal wall form into db values. Raises ValueError if the area isn't a number."""
    text = form.get("internal_insulation_m2", "").strip()
    fields = {
        "area_name": form.get("area_name", "").strip() or None,
        # Whole number only (migration 008).
        "internal_insulation_m2": int(text) if text else None,
        "internal_insulation_notes": form.get("internal_insulation_notes", "").strip() or None,
    }
    for name in INTERNAL_YES_NO_FIELDS:
        # Yes / No like the cavity: 1 is Yes, 0 is No.
        value = form.get(name)
        fields[name] = int(value) if value in ("0", "1") else None
    return fields


def save_internal_area(form, save):
    """Shared by add and edit. Returns an error message, or None if it saved."""
    try:
        save(**internal_fields_from_form(form))
    except ValueError:
        return "Measurements must be whole numbers, for example 20."
    except db.RuleError as error:
        return str(error)
    except sqlite3.IntegrityError as error:
        return friendly(error)
    return None


def render_internal_form(measure, area, form, status=200):
    checklist = db.get_checklist(measure["checklist_id"])  # names the house at the top of the form
    return render_template("internal_form.html", form=form, measure=measure, area=area,
                           checklist=checklist), status


@app.route("/measures/<int:measure_id>/internal/new", methods=["GET", "POST"])
@role_required(db.SURVEYOR)
def new_internal_area(measure_id):
    measure = measure_or_404(measure_id)
    if request.method == "POST":
        error = save_internal_area(
            request.form,
            lambda **fields: db.add_internal_area(g.user["user_id"], measure_id, **fields))
        if error is None:
            flash("Internal wall section added. Next: add a photo of that wall, "
                  "or add another wall section.", "success")
            return back_to_measure(measure)
        flash(error, "error")
        return render_internal_form(measure, None, request.form, 400)
    return render_internal_form(measure, None, request.form)


@app.route("/internal/<int:area_id>/edit", methods=["GET", "POST"])
@role_required(db.SURVEYOR)
def edit_internal_area(area_id):
    area = db.get_internal_area(area_id)
    if area is None:
        abort(404)
    measure = db.get_measure_by_id(area["checklist_measure_id"])
    if request.method == "POST":
        error = save_internal_area(
            request.form,
            lambda **fields: db.update_internal_area(g.user["user_id"], area_id, **fields))
        if error is None:
            flash("Internal wall section saved.", "success")
            return back_to_measure(measure)
        flash(error, "error")
        return render_internal_form(measure, area, request.form, 400)
    form = form_from_record(area)
    return render_internal_form(measure, area, form)


@app.post("/internal/<int:area_id>/delete")
@role_required(db.SURVEYOR)
def delete_internal_area(area_id):
    area = db.get_internal_area(area_id)
    if area is None:
        abort(404)
    measure = db.get_measure_by_id(area["checklist_measure_id"])
    try:
        db.delete_internal_area(g.user["user_id"], area_id)
        flash("Internal wall section removed.", "success")
    except db.RuleError as error:
        flash(str(error), "error")
    return back_to_measure(measure)


# ---------------------------------------------------------------- photos

@app.post("/measures/<int:measure_id>/photos")
@role_required(db.SURVEYOR)
def upload_photo(measure_id):
    measure = measure_or_404(measure_id)
    back = back_to_measure(measure)
    upload = request.files.get("photo")
    extension = (upload.filename.rsplit(".", 1)[-1].lower()
                 if upload and "." in upload.filename else "")
    if extension not in PHOTO_TYPES:
        flash("Choose a photo (JPG or PNG).", "error")
        return back
    # The stored name is made up here, never taken from the user's file name.
    relative = f"{measure['checklist_id']}/{measure_id}-{uuid.uuid4().hex}.{extension}"
    area_label = request.form.get("area_label", "").strip() or None
    photo_caption = request.form.get("photo_caption", "").strip() or None
    try:
        db.check_lengths(area_label=area_label, photo_caption=photo_caption)
    except db.RuleError as error:
        flash(str(error), "error")
        return back
    path = os.path.join(app.config["PHOTO_FOLDER"], relative)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    upload.save(path)
    try:
        db.add_photograph(g.user["user_id"], measure_id, relative, area_label, photo_caption)
    except db.RuleError as error:
        os.remove(path)  # not allowed, so don't keep the file either
        flash(str(error), "error")
        return back
    flash("Photo added. Next: when every measure is marked and each Applicable one "
          "has a photo, submit for review.", "success")
    return back


@app.post("/photos/<int:photograph_id>/delete")
@role_required(db.SURVEYOR)
def delete_photo(photograph_id):
    record = db.get_photograph(photograph_id)
    if record is None:
        abort(404)
    measure = db.get_measure_by_id(record["checklist_measure_id"])
    try:
        file_location = db.delete_photograph(g.user["user_id"], photograph_id)
    except db.RuleError as error:
        flash(str(error), "error")
    else:
        # The record is gone, so remove the image file too.
        path = os.path.join(app.config["PHOTO_FOLDER"], file_location)
        if os.path.exists(path):
            os.remove(path)
        flash("Photo deleted.", "success")
    return back_to_measure(measure)


@app.get("/photos/<int:photograph_id>")
@login_required
def photo(photograph_id):
    record = db.get_photograph(photograph_id)
    if record is None:
        abort(404)
    return send_from_directory(app.config["PHOTO_FOLDER"], record["file_location"])


# ---------------------------------------------------------------- webhook for CA1 automation #1

PROPERTY_REF = re.compile(r"^[A-Z]{2,4}-[0-9]{3,4}$")


def check_ewi_approval(data):
    """Check the JSON Make sends. Returns (clean values, None) or (None, error message)."""
    if not isinstance(data, dict):
        return None, "Send a JSON object."
    clean = {}
    for field, limit in (("submission_id", 100), ("property_reference", 20), ("proposed_finish", 100)):
        value = data.get(field)
        if not isinstance(value, str) or not value.strip():
            return None, f"{field} is required."
        if len(value) > limit:
            return None, f"{field} must be {limit} characters or fewer."
        clean[field] = value.strip()
    clean["property_reference"] = clean["property_reference"].upper()
    if not PROPERTY_REF.match(clean["property_reference"]):
        return None, "property_reference should look like WHS-015 or HC-0001."
    for field in ("homeowner_approved", "contractor_approved"):
        value = data.get(field)
        if value not in ("Yes", "No", True, False):
            return None, f"{field} must be Yes or No."
        if value not in ("Yes", True):
            return None, "Both the homeowner and the contractor must approve before a reference is issued."
    return clean, None


@app.post("/hooks/ewi-approval")
def ewi_approval_hook():
    """Make calls this for each approved EWI finish form. Needs the shared token in
    the X-Hook-Token header. Returns {"reference": "EWI-YYYYMMDD-NNNN"}."""
    expected = os.environ.get("HOOK_TOKEN")
    if not expected:
        return jsonify(error="The webhook is switched off: set HOOK_TOKEN to turn it on."), 503
    given = request.headers.get("X-Hook-Token", "")
    if not hmac.compare_digest(given.encode(), expected.encode()):
        return jsonify(error="Missing or wrong X-Hook-Token."), 401
    clean, error = check_ewi_approval(request.get_json(silent=True))
    if error:
        return jsonify(error=error), 400
    reference, is_new = db.record_ewi_approval(
        clean["submission_id"], clean["property_reference"], clean["proposed_finish"], date.today())
    return jsonify(reference=reference, duplicate=not is_new), 200


# ---------------------------------------------------------------- errors

def friendly(error):
    """Turn a database refusal into a sentence a user can act on."""
    text = str(error)
    if "UNIQUE" in text and "property_reference" in text:
        return "A property with that reference already exists."
    if "UNIQUE" in text and "email" in text:
        return "An account with that email already exists."
    if "NOT NULL" in text:
        return "Please fill in every required field."
    if "whole number" in text or "Describe the wall finish" in text:
        return text + "."  # migrations 005 to 008 write these messages for users
    if "CHECK" in text:
        return "One of the values isn't allowed. Measurements can't be negative, and areas must be more than 0 m²."
    return "That couldn't be saved. Please check the form."


@app.errorhandler(403)
def forbidden(_error):
    return render_template("error.html", title="Not allowed",
                           message="Your role can't do that."), 403


@app.errorhandler(404)
def not_found(_error):
    return render_template("error.html", title="Not found",
                           message="That page or record doesn't exist."), 404


@app.errorhandler(413)
def too_big(_error):
    return render_template("error.html", title="Photo too large",
                           message="Photos must be under 10 MB."), 413


if __name__ == "__main__":
    app.run(debug=False)
