# House Checklist

Surveyors record Pre Works and Post Works inspection checklists for houses in a residential retrofit scheme, with measurements and photos for each insulation measure. A Project Manager reviews each checklist and approves it or sends it back.

The app is modelled on a real retrofit inspection process. All names, addresses, Eircodes and photos in it are invented.

Built for CA2 of the CCT Certificate in Low-Code/No-Code & AI-Assisted App Development. Phase 1 covers attic insulation end to end; cavity wall follows the same pattern.

## Run it on your own computer

Windows (Mac: use `python3`):

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python tools/migrate.py app.db
python seed.py
python app.py
```

Open http://127.0.0.1:5000 and log in as `surveyor1@example.ie` or `pm1@example.ie` with the password you gave `seed.py`.

Optional settings (environment variables): `SECRET_KEY` (signs the login cookie; set it anywhere other than your own computer), `DATABASE_PATH` (default `app.db`), `PHOTO_FOLDER` (default `instance/photos`).

## Tests

```
python -m unittest -v
```

## Where things are

| Path | What it is |
|---|---|
| `app.py` | Web pages and who may use them |
| `db.py` | Every database query, and the business rules |
| `schema/` | Numbered migrations, applied by `tools/migrate.py` |
| `templates/` | HTML pages |
| `seed.py` | Invented demo data |
| `tests/` | Database, business rule and web tests |
| `docs/` | Data model, success criteria, AI-usage log |
