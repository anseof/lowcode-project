## Business problem
The EWI finish approval process involves obtaining confirmation from the homeowner and contractor on the proposed external wall insulation finish, including the render type and colour. Each property has a unique reference that is used to identify it throughout the works.

The approval details need to be recorded against this property reference and the relevant people notified. This currently involves checking submissions, updating records and sending notifications manually. The process is repeated for each property requiring approval.

For this exercise, test property and approval data will be used.

## Trigger
An EWI finish approval form is submitted through Google Forms, containing the property reference, proposed render type and colour, and homeowner and contractor approval details.

Polling: Make checks for new form responses at regular intervals. When a new submission is detected, the workflow starts.

Webhook: An alternative would be to use a webhook to notify Make immediately when a form is submitted. Polling has been selected for this exercise because it provides a straightforward way to monitor Google Forms submissions.

## Steps
A contractor completes the EWI finish approval Google Form, including the unique property reference, proposed render type and colour, and homeowner and contractor approval details.

Make detects a new form submission.

Check whether both homeowner and contractor approval have been recorded.

Record the submission details and approval status in a Google Sheet against the unique property reference.

Send an email notification confirming the submission, property reference and approval status.
 

## Architecture

```mermaid
flowchart LR
    F[Google Form<br>EWI finish approval] --> S1[(Form responses sheet)]
    S1 -->|Make polls every 15 min| M{Make filter:<br>both approved?}
    M -->|yes| H[House Checklist app<br>POST /hooks/ewi-approval]
    H -->|reference EWI-YYYYMMDD-NNNN| R[(EWI Approvals sheet)]
    R --> G[Gmail confirmation]
```

![The working Make scenario](img/automation-01-workflow.jpg)

## Build

- **Tools:** Google Forms, Google Sheets, Make (free tier), Gmail, and my House Checklist Flask app for the webhook handler.
- **Trigger:** polling. Make's Google Sheets "Watch New Rows" module checks the form responses sheet every 15 minutes, up to 2 rows per run.
- **Modules:** Google Sheets: Watch New Rows → filter "Approved" → Google Sheets: Add a Row (EWI Approvals) → filter "Send Email" → Gmail: Send an email.
- **Settings for the module that reads the form:** see the screenshot below.

![Google Sheets module settings](img/automation-01-sheets-module.jpg)

## The step the visual tool can't do: a webhook handler

Make can copy and send data, but it can't safely give each approval a reference number that counts up day by day, or notice that the same submission arrived twice. So my app does that.

`POST /hooks/ewi-approval` in `app.py` accepts JSON with `submission_id`, `property_reference`, `proposed_finish`, `homeowner_approved` and `contractor_approved`. It:

- returns **400** with a plain reason for missing fields, an empty body, a badly formed property reference, values over 100 characters, or an approval that isn't Yes;
- needs a shared secret in the `X-Hook-Token` header (**401** if wrong), set with the `HOOK_TOKEN` environment variable, never in the code. The handler is switched off (**503**) if it isn't set;
- returns **200** with `{"reference": "EWI-YYYYMMDD-NNNN"}`;
- is **idempotent**: the same `submission_id` twice gets the same reference and is stored once (`"duplicate": true`). "The same" means the same form submission, not the same property, so a revised approval for a property still gets its own reference;
- stores only the reference, property reference and finish (migration `schema/002_ewi_approval_hook.sql`), not the homeowner's name or address.

Tests: `tests/test_hooks.py` (14 tests). Trying it against the running app: `python scripts/try_ewi_hook.py`.

Make can't reach `127.0.0.1` on my laptop, so the Make step that calls the handler (an HTTP "Make a request" module between the filter and "Add a Row") goes live once the app is deployed (Weeks 9 to 11). Until then the handler is tested directly.

## Prompt strategy

This prompt sums up what I asked Claude for over a few messages:

```text
Read the Week 4 brief (S04_Student_Brief.md) and my write-up in docs/portfolio/automation-01.md.
My Make scenario watches the EWI finish approval form responses, filters for approved ones,
adds a row to the EWI Approvals sheet and sends a Gmail confirmation.

Add the step Make can't do: Add a Flask route POST /hooks/ewi-approval to my House Checklist app.
Accept JSON with submission_id, property_reference, proposed_finish, homeowner_approved and contractor_approved.
Return 400 with a JSON error for missing fields, empty body, bad property reference, values
over 100 characters, or anything not approved by both. If valid, return 200 with a reference
EWI-YYYYMMDD-NNNN. The same submission_id twice must return the same reference and store
only one row. Protect it with a token from an environment variable. Store no personal data.
Use only Flask and the standard library, ? placeholders, and a new numbered migration.
Add tests. Then list any decision you made that I did not specify.
```

Decisions Claude made that I didn't specify (keep / change / reject):

- Token in an `X-Hook-Token` header, handler off if `HOOK_TOKEN` isn't set. **Keep.** Once the app is online, anyone could send fake approvals without it, and the token stays out of the code.
- 400 (not 422) when an approval is No. **Keep.** The brief asks for 400 on bad input, and Make's filter already stops unapproved forms, so this is a second check. 422 would be more precise, but 400 is clearer for this exercise.
- Reference numbers count per day, starting at 0001. **Keep.** It follows the brief's CB-YYYYMMDD-NNNN pattern, and the date in the reference is useful on site. 9,999 a day is far more than we need.
- Property references must look like `WHS-015` or `HC-0001`. **Keep for now.** These match the formats I'm testing with. A future scheme could use a different format, such as `works54879`, which this rule would wrongly reject. If that happens I would loosen it to letters, numbers and dashes only, up to 20 characters.
- No link (foreign key) to the app's properties. **Keep.** The approval form covers EWI jobs that aren't all in the House Checklist app, so a link would reject real submissions.
- Homeowner name not stored in the app. **Keep.** The app holds only what it needs to issue a reference. The name is already in the Google Sheet, so storing it again would add personal data for no benefit.

## Evidence

The workflow ran twice (the ✓2 badges above). The confirmation email (my address cropped out):

![Confirmation email](img/automation-01-email.jpg)

The files it writes to in Google Drive:

![Drive files](img/automation-01-drive-files.jpg)

The handler with good and bad input (`python scripts/try_ewi_hook.py`):

![Handler tests](img/automation-01-handler-tests.png)

## Failure questions
- What if it fires twice?
The same EWI finish approval submission could be recorded twice in the spreadsheet, resulting in duplicate records and notification emails.
Assign each submission a unique submission reference, linked to the property's existing reference. Check whether the submission reference already exists before creating a new record. This would prevent duplicate submissions from being processed while allowing revised approvals for the same property.
**Now built:** the webhook handler does exactly this with `submission_id`. The second time, it returns the first reference and stores nothing new.

- What if a step fails halfway?
The approval details could be recorded in the spreadsheet, but the email notification might fail. This could leave the relevant person unaware that the submission has been received.
Record whether the notification was successfully sent. Failed notifications could then be identified and re-sent without creating another approval record

- What data crosses a third party, and is any of it personal?
The property reference, address, proposed finish and approval details would pass through Make, Google Sheets and the email provider. In the real process, property addresses and homeowner approval information would constitute personal data.
Use test data for this exercise. In my workplace, access permissions, data storage, retention and compliance with GDPR would need to be considered.