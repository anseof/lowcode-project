# House Checklist: visual design review and recommendations

11 December 2026

## 1. Scope and overall assessment

Reviewed the supplied `house-checklist-ui.zip` (Flask application, database functions, requirements and all 11 Jinja templates), the mobile screenshots and the supplied navy and teal brand palette. This is a source and screenshot review, not a live browser test. No application files have been changed. The archive does not include a database, so no end-to-end testing has been undertaken.

The existing interface is a sound starting point. It already has responsive property cards, visible focus states, labelled controls, native radio buttons, photo previews, validation feedback and separate surveyor and Project Manager actions. The main opportunity is to give the application a coherent visual identity and reduce the amount of scrolling and repeated information during an inspection.

I recommend retaining Flask, Jinja and Tailwind. A frontend framework, database migration or wholesale rewrite is unnecessary for the proposed redesign.

## 2. Visual identity

Use the existing application name, **House Checklist**, and the exact supplied brand colours.

| Role | Colour | Suggested use |
|---|---|---|
| Primary navy | `#0F276B` | Header, headings, primary buttons, navigation and links |
| Secondary teal | `#0FAC8D` | Decorative icons, progress bars, selected control borders and highlights |
| Pale navy | `#E9EDF7` | Property metadata and information panels |
| Pale teal | `#E4F5F0` | Selected options and evidence panels |
| Page background | `#F5F7FA` | Main working area |
| Surface | `#FFFFFF` | Cards and form fields |
| Main text | `#172033` | Body text |
| Secondary text | `#475569` | Help text and metadata |
| Strong border | `#64748B` | Input boundaries where needed |

Retain the existing semantic red, amber, green and grey status colours. Teal should indicate selection or brand identity; selecting Yes or No does not imply a good or bad inspection result.

Use navy buttons with white text. The supplied teal has insufficient contrast against white for normal-sized text (approximately 2.9:1); navy text on teal is approximately 4.8:1. Use navy text on pale teal for most selected controls, with a visible check or radio indicator and a sufficiently contrasting boundary. Keep status words visible. Aim for WCAG AA contrast, including keyboard focus and control boundaries, and verify final combinations in the browser.

The brand guide's 70/20/10 ratio is best applied to branded elements rather than the total screen area. White and light grey should occupy much of the working area to support long forms and use in daylight.

### Typography and components

- Retain the current system sans-serif initially; consider Inter or Manrope if a distinctive typeface is wanted. A local font or system fallback avoids another network dependency.
- Use navy headings, approximately 24–28 px for page titles, 18–20 px for section titles and 16 px for normal form text. Keep help text readable at 14 px or larger where practical.
- Use 8–12 px corner radii, subtle borders, restrained shadows and consistent 8/16/24 px spacing.
- Give important mobile controls a target height of around 44–48 px and adequate separation.
- Add a small, consistent set of outline SVG icons for property, checklist, camera, measurements, ventilation, edit and navigation. Keep text labels alongside action icons.
- Optional: create four matching architectural SVG illustrations highlighting the relevant insulation layer in teal. Use them on the login or measure overview, not repeatedly in every form. They are navigation illustrations, not installation instructions.

## 3. Shared styling: highest value initial change

**Files:** `templates/base.html`, `templates/_ui.html`.

`base.html` loads Tailwind's browser build from jsDelivr (`@tailwindcss/browser@4`) and supplies the header, flash messages, footer and photo preview script. `_ui.html` already centralises the main button, card, heading, input, focus, link and status styles. This is an excellent place to introduce a design system without editing every template independently.

Recommended approach:

1. Define named brand and surface colours through Tailwind v4 theme tokens or CSS custom properties. Keep one authoritative definition of each colour.
2. Replace generic blue primary buttons and dark slate selected buttons in `_ui.html` with the branded equivalents. Update `primary`, `secondary`, `small`, `chosen`, `choice`, `link`, `focus`, `card`, `h2`, `h3` and `input` as appropriate.
3. Extract the repeated radio label styles from the four area forms into a shared style or macro. Include the same checked styling for the EWI finish choices.
4. Review hard-coded colour classes outside `_ui.html`, particularly in the base header, review confirmation, area summaries and file input.
5. Retain the current status pill macro and accessible focus treatment; test the focus colour on both white and navy surfaces.

The current CDN arrangement is acceptable for the course demonstration as acknowledged in `base.html`. A locally built Tailwind stylesheet in `static/css/` would be a sensible later improvement for predictable styling with poor connectivity. It does not make the Flask app offline capable. If compiling Tailwind, include the Jinja templates and shared macro file in class discovery and verify all conditional styles are generated. No change to Flask dependencies is necessary for the initial visual pass.

## 4. Header and login

**Files:** `base.html`, `login.html`.

The current white header gives little visual distinction to the application. Introduce a compact navy header with a simple house/check mark symbol, white application name and a teal accent. Keep the existing account name, role and POST Log out control available. On narrow screens the account details may occupy a second line; avoid a large permanent header that consumes inspection space.

For login, use a centred white form card beneath a navy branded panel with a simple architectural house illustration. Add a short descriptor such as “Retrofit property inspections”. On desktop the illustration and form could sit side by side; on mobile stack them with a compact illustration. Preserve email/password labels, autocomplete, required attributes, error messages and the existing fictional-data disclaimer. Consider removing autofocus on touch devices if testing shows that the keyboard obscures the login screen.

## 5. Properties screen

**File:** `index.html`.

The existing layout already uses a single column on mobile and two columns from the `md` breakpoint. Retain this responsive arrangement. Make cards more compact by using a small property icon, prominent reference, address/Eircode and a distinct stage line. Separate the two inspection states with a subtle divider and keep the labels Pre Works and Post Works.

Example layout:

```text
HC-0003                         Pre Works
27 Fictional Road, Tullamore
R35 FK03
-----------------------------------------
Pre Works              Post Works
Draft  >               Not started
```

A specific issue is discoverability: existing checklist status pills are links, but they look like passive labels. Add a chevron or explicit “Open checklist” affordance to the existing link. Do not make the whole property card a link: there can be two different checklists and PM controls within the same card. Preserve the existing Start Pre Works / Start Post Works conditions and POST forms. Do not introduce a property details page merely for visual effect.

For the Project Manager, retain “Waiting for your review” above the property list. A count and more distinct review rows would make that section easier to scan. Keep Add property, Change stage and Archive available only as currently permitted.

Optional later addition: a small search by reference, address or Eircode and a filter by property stage. With the existing small dataset this is less valuable than improving checklist navigation. Avoid labelling properties as assigned to the current surveyor: the supplied `index()` calls `db.list_properties_with_checklists()` without a surveyor filter.

## 6. Checklist overview and navigation

**Files:** `checklist.html`, `app.py` (`show_checklist`, relevant redirects), `db.py` (`submit_checklist`, for rule reference).

This is the most valuable usability improvement. The current template renders all four measure sections in full, each with applicability controls, help, areas and photographs. On a phone this creates a long page and makes it difficult to identify outstanding work.

### Proposed layout

```text
< Properties
HC-0003 | Pre Works checklist
27 Fictional Road, Tullamore
Draft | Aoife Test | Started 10 Dec 2026

Inspection readiness     1 of 4 ready
[======------------------------]

Attic Insulation              Ready       >
1 area | 1 photo

Cavity Wall Insulation       Photo needed  >
1 area | 0 photos

External Wall Insulation     Not Assessed  >
Internal Wall Insulation     Not Assessed  >

Outstanding items
[Review / Submit for review]
```

Example only: the last two measure states are illustrative, not verified live records.

Use native `details`/`summary` or an accessible accordion to collapse each measure. The heading should show the measure name, applicability/evidence state and counts. Keep the existing controls and form content inside the expanded section. Allow multiple sections to be open if useful for PM review. Use stable IDs and retain semantic headings; avoid nesting action buttons inside the clickable summary. Provide an Expand all option for review if needed.

Preserve the current automatic opening of the first area form when a measure is marked Applicable. `set_applicability()` already does this for all four measures. A further improvement is to return to the relevant measure after saving/editing an area or uploading/deleting a photo. At present many routes redirect to the checklist without a section anchor. Add a measure-specific fragment or equivalent context and ensure the corresponding accordion opens. This is a small navigation change in `app.py` and templates, not a change to the underlying workflow. Ensure error feedback remains visible and the target section opens on validation failure.

Retain the full applicability guidance in `_ui.html`; display it in a small help panel or expandable guidance block once a decision has been made. Initially keep it visible for Not Assessed measures. Preserve the agreed wording.

### Readiness rules (important)

The current database submission rules are stricter than a simple photo count. `db.py::submit_checklist` requires every measure to be assessed, an Applicable measure to have at least one area and a photo, and **every recorded area to have a photo whose Area label matches its area name within the same measure**. A caption-only photo can be uploaded but does not satisfy the per-area evidence requirement.

Suggested derived display states:

| Condition | Display |
|---|---|
| Applicability is Not Assessed | Not Assessed |
| Applicability is Not Applicable | Not Applicable (reviewed) |
| Applicable with no areas | Area required |
| Applicable with areas lacking matching photos | Photo required (show number and names) |
| Applicable with all required area evidence | Ready for submission |

Use the same rule semantics as the database and verify all edge cases before displaying readiness. Count Not Applicable as reviewed when calculating progress; label the result “Measures ready/reviewed”, not inspection approval or works completion. A display of 4 of 4 does not override the server-side submission checks. Draft, Returned, Submitted and Approved remain checklist statuses, distinct from these proposed measure indicators. Consider a shared read-only readiness helper if needed to avoid divergent rules. Do not introduce stored status fields or schema changes.

Keep the current submit confirmation, lock after submission, PM comments and Approve/Return actions. Show returned comments prominently. For approved/submitted checklists, use a clean read-only presentation with no edit controls, respecting `can_edit` and `can_review`.

## 7. Area forms and summaries

**Files:** `attic_form.html`, `cavity_form.html`, `ewi_form.html`, `internal_form.html`, `checklist.html`.

Keep the existing separate add/edit pages. They are useful for concentrating on one area at a time. Use consistent page headings with property reference, inspection type and address as smaller context above the title. Group controls into logical sections:

| Measure | Suggested groups |
|---|---|
| Attic | Area name and measurements; ventilation and associated works; notes |
| Cavity wall | Area name and measurements; ventilation; notes |
| External wall | Area name and measurements; existing wall finish; ventilation; notes |
| Internal wall | Area name and measurements; ventilation; notes |

Display m² and mm as consistent input suffixes if desired, keeping units available in the accessible label. Keep the existing integer constraints, min values, optional fields, numeric keyboard and field help. The attic minimum is 10 m²; other wall areas use a minimum of 1 m². Depth fields accept zero. Do not introduce default answers or numeric values that could be mistaken for recorded measurements.

Use pale teal checked radio cards with navy text, clear radio/check state and consistent border thickness so selections do not shift the layout. Keep native input semantics, keyboard support and required validation. On the external wall form, test the current two-column mobile and five-column `sm` finish layout with longer labels. A responsive two/three-column arrangement may be easier to read. Keep the “If Other, describe the finish” field and conditional requirement; any optional dynamic visibility must preserve input handling and server validation.

In the area summaries, give primary measurements larger navy text with units and use compact labelled rows for Yes/No answers. Keep edit and remove actions clearly separate. Destructive controls should retain red styling and explicit text; an optional confirmation for area/photo removal can be considered separately. Preserve database restrictions on removal of areas with associated photos.

Consider a full-width Save area action on mobile, with Cancel as a secondary link. A sticky action bar is optional; test it against mobile keyboards and avoid obscuring form content or errors. There is no separate unsaved client draft mechanism in the supplied workflow, so do not imply autosave.

## 8. Photographic evidence

**Files:** `checklist.html`, `base.html` (preview script).

The existing implementation already has a responsive photo gallery, captions, area selector, native file input, preview before upload and a collapsible upload form. Build on these rather than replacing them.

- Show a compact evidence summary for each area, e.g. “Main attic · 1 photo” or “Front elevation · Photo required”.
- Group thumbnails by matching area label, with unassociated or caption-only photos in a separate general evidence group. Preserve every photograph and its existing caption and delete action.
- Use consistent thumbnail frames with aspect-ratio styling. Prefer containment or a full-image viewing option so technical evidence is not lost through cropping.
- Style the existing upload control as a clear camera/file action, retaining native file input, JPG/PNG acceptance, preview and explicit Upload photo submission. Do not assume every device offers direct camera capture; test this on actual phones if adding it.
- Retain automatic selection of the sole area in the upload dropdown. For multiple areas, highlight the need to select the relevant area when satisfying per-area evidence rules.
- Make the current guidance more explicit: general evidence may use Area or Caption; a photo intended to fulfil an area's submission requirement must have that area selected. No change to upload validation is proposed.
- Consider lazy loading gallery images and releasing temporary object URLs when a preview changes. These are small frontend refinements, not new image processing features.

## 9. Supporting screens and feedback

**Files:** `property_form.html`, `error.html`, `base.html`.

Apply the same header, form spacing, branded buttons and heading styles to Add property and error pages. Preserve the invented-details guidance and existing form fields. Keep clear text for flash errors and successes, with `role="alert"` / `role="status"` as currently implemented. A smaller success banner may reduce scrolling after each saved area; errors must remain conspicuous. Keep the fictional-data footer throughout.

## 10. Suggested implementation sequence

| Phase | Scope | Effort (relative) | Priority |
|---|---|---|---|
| 1 | Brand tokens, shared components, header and login | Low | High |
| 2 | Property cards and explicit checklist links; consistent supporting screens | Low | High |
| 3 | Grouped area forms, shared radio styling and area summary design | Low–medium | High |
| 4 | Expandable measure sections and return-to-measure navigation | Medium | High |
| 5 | Per-area photo grouping and accurate readiness indicators | Medium | High |
| 6 | Optional illustrations, filters and local Tailwind build | Variable | Optional |

Make each phase a separate reviewable commit on a branch such as `feature/ui-redesign`. Capture before and after screenshots for the college submission. Start with the shared styling and one representative inspection screen before extending the design to all templates.

## 11. Acceptance checks before merging

- Check mobile widths around 320, 375 and 430 px, tablet and desktop. No horizontal overflow or overlapping controls; readable long addresses, area names and captions.
- Check keyboard navigation, visible focus, contrast, screen reader labels, radio selection and accordion state. Do not rely on colour alone.
- Log in and out as both roles. Verify existing stage transitions, start/open checklist actions, returned comments, approval and archive controls.
- Test all four measures, both applicability choices, multiple areas, valid and invalid measurements (including zero depth), editing and deletion.
- Test upload preview, single/multiple area selection, caption-only photos, missing area evidence and photo deletion. Confirm missing evidence still prevents submission and readiness updates accurately.
- Check return-to-measure behaviour after both successful and rejected actions. Ensure expanded/collapsed content does not conceal error messages.
- Confirm submission confirmation, PM approval/return and read-only behaviour remain unchanged. Run the existing tests if available; tests were not included in this archive.

## 12. Recommendation and boundaries

The most distinctive version of this app would combine the navy and teal branding, compact property cards, an expandable four-measure checklist and clear per-area evidence indicators. These improvements directly address the current screenshots and suit the field inspection workflow.

Keep the existing data model, business rules, routes, form names, role conditions, validation, terminology and agreed help text unless a separately approved navigation adjustment is needed. Avoid adding artificial dashboard statistics, new workflow statuses, assignment features, offline sync, or additional inspection modules as part of this visual redesign. The suggested colours beyond the two supplied brand colours, typography, icons and layout are design proposals for approval. This review is not a security audit or an accessibility conformance assessment, and no implementation or live testing has been performed.
