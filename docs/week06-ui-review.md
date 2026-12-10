# Week 6: UI review

## 1. Heuristic evaluation (before the redesign)

Scored on 2026-12-09 against Nielsen's 10 usability heuristics, by using the app as a surveyor and as a project manager (HC-0004 and HC-0005, invented properties). Only the attic journey exists so far, so the scores cover that. Before screenshots: `docs/screenshots/before/`.

| Heuristic | Score /5 | Evidence |
|---|---|---|
| Visibility of system status | 2 | Some actions confirm (submit, attic area, photo), but the messages are small outlined text and I missed two of them while testing. Marking a measure gives no message and no hint of the next step (add an area and a photo). |
| Match to the real world | 4 | Labels use surveyor language (Pre Works, Applicable, attic hatch). But attic areas are an open list with "Add attic area", when on site it's nearly always one attic, sometimes an extension. The flow doesn't match how an inspection goes. |
| User control and freedom | 2 | Measures can be switched back, and attic areas can be removed. But there's no way to delete a photo, so a wrong photo stays and also stops the measure going back to Not Applicable. The attic area form has a Cancel link. Once submitted, the surveyor can't withdraw it and has to wait for the PM to return it. |
| Consistency and standards | 4 | Save buttons, drop-downs and Yes/No choices look and behave the same on every form. "Add attic area" starts an action but is a plain link, not a button. Cavity, EWI and internal pages aren't built yet, so this score covers the attic journey only. |
| Error prevention | 3 | The attic form blocks blanks, negative numbers and missing Yes/No before saving. The photo picker can be switched to "All files"; a PDF is refused on upload, but only with an easy-to-miss message. Submit doesn't check that an Applicable attic has at least one area, so an incomplete checklist can be sent for review. |
| Recognition rather than recall | 3 | Properties are picked from a list, the checklist page names the house at the top, and the PM sees areas, measurements and photos on one page. But the attic area form doesn't say which property it's for, and a photo's "Area" is typed from memory instead of picked from the areas already added (my test photo says "Main Area" for an area called "Main attic"). |
| Flexibility and efficiency of use | 2 | Each measure needs two steps (choose Applicable/Not Applicable, then Save), when one tap per measure would do. The surveyor then has to click "Add attic area" instead of the first area form opening as soon as attic is marked Applicable (with a button for another area if there is one). Photos can be uploaded before the area questions are answered; with the area form shown first, photos would naturally come last. |
| Aesthetic and minimalist design | 3 | Not cluttered, but everything has the same visual weight: no colour, so status and the next action don't stand out. Measures use drop-downs where tapping the relevant ones would be quicker to scan. The attic form is one long column: each Yes/No is a boxed group with the options stacked, and short related questions (like the m² fields) could sit side by side. |
| Help users recover from errors | 3 | Messages mostly say what to fix ("Add at least one photo for: Attic Insulation"). Form pop-ups appear next to the field but use the browser's wording ("greater than or equal to 0.1"), show one at a time and disappear. Messages from the app appear at the top of the page in small outlined text and are easy to miss: I didn't see that my PDF had been refused. |
| Help and documentation | 1 | There's no help anywhere: no hints on the fields, no explanation of what "Applicable" means for each measure or how to measure insulation depth, and nothing says a photo is needed for every Applicable measure until submit fails. A new surveyor would need training before using it. |

**Total: 27 / 50.** The weakest areas are visibility of system status, user control (photos can't be deleted), efficiency, and help (none at all).

### Problems that need more than new templates

The redesign is meant to change the look, not the routes. These came up during the evaluation and need code changes as well:

- **Submit doesn't check for an attic area (bug).** The submit rule checks that every measure is marked and every Applicable measure has a photo, but not that an Applicable attic has at least one area. I submitted a checklist with a photo and no area. Business rule fix in `db.py`, with a test.
- **No way to delete a photo.** A wrong photo can't be removed, and because a measure can't go back to Not Applicable while it has photos, it also locks the measure.
- **No way to withdraw a submitted checklist.** The surveyor has to ask the PM to return it.

### Ideas for the UI specification

From the scores above:

- One tap per measure: Applicable / Not Applicable buttons instead of a drop-down plus Save.
- When attic is marked Applicable, open the first attic area form straight away, with a smaller "Add another area (e.g. extension)" button. On site it's nearly always one attic, sometimes an extension.
- Page order follows the inspection: mark the measure, fill in the area(s), then photos last.
- Show which property and checklist on every form.
- Pick the photo's area from the areas already added, instead of typing it.
- Bigger, coloured messages that are hard to miss, plus a "what to do next" hint after each step.
- Colour for status and for the main action, with text as well, never colour alone.
- Yes/No side by side; short related fields side by side on wider screens.
- Short help text on fields, e.g. what Applicable means and how to measure insulation depth.
- Make the chosen photo obvious before uploading (a preview or a bigger file name). While testing the photo delete, I couldn't see that my file was selected: the name shows in small text next to the button.
- Make Area or Caption required, so every photo says what it shows. With both left blank, a photo has nothing under it.

## 2. UI specification

**From the Week 6 brief**

- Mobile-first: one column under 640px, two columns from 640px where it helps (e.g. the attic form's short fields).
- Tailwind CSS utility classes, no hand-written CSS in `base.html`.
- Landmarks on every page: `header`, `nav`, `main`, `footer`.
- Every input, select and textarea has a visible `<label for=...>`.
- Checklist status (Draft, Submitted, Returned, Approved) is a coloured pill with the status word in it. Colour is never the only signal.
- One primary action per screen, as a filled button. Other actions are outlined buttons or links.
- Visible focus ring on every link, button and input.
- Body text contrast at least 4.5:1.
- Usable at 375px wide and at 200% zoom with no sideways scrolling.
- Every route and form field name stays the same.

**From my review (section 1)**

Lines marked *(code)* need a change in `app.py` or `db.py` as well as the templates.

- Each measure has two buttons, Applicable and Not Applicable, that save in one tap (still posting `applicability`). The current choice shows as selected, with text.
- Marking Attic Insulation Applicable opens the first attic area form straight away. "Add another area (e.g. extension)" is a smaller secondary button. *(code: redirect)*
- Inside each measure the order is: applicability, then areas, then photos.
- Every form shows the property reference, address and inspection type at the top.
- For Attic Insulation, the photo's Area is picked from the areas already added (still sent as `area_label`).
- Messages are full-width boxes with a coloured background and bold text at the top of `main`, starting with "Done:" or "Problem:" so they don't rely on colour.
- Success messages say the next step, e.g. "Attic marked Applicable. Next: fill in the attic area." *(code: message text)*
- Yes/No questions show both options side by side.
- Short help text under fields: what Applicable means for each measure, how to measure existing insulation depth, and that every Applicable measure needs a photo before submit.
- A preview of the chosen photo appears before uploading.
- A photo needs an Area or a Caption. If both are blank the upload is refused with a message. *(code: rule + test)*

## 3. Accessibility checks

Checked on 2026-12-09 after the Tailwind redesign (commit 7d15665).

| Check | Result | What I found |
|---|---|---|
| Keyboard only | Pass | I went through a whole journey with only Tab, Shift+Tab, Enter, Space and the arrow keys, from logging in as the surveyor to the PM's review. I could reach and use everything, and the focus outline was always visible. I made the outline thicker (3px to 4px) so it's easier to spot. |
| Contrast (4.5:1) | Pass after one fix | Body and help text 10.34:1, white on the blue button 6.82:1, Returned pill 13.59:1. DevTools gave no figure for the green "Done:" message; worked out from the Tailwind colours it's about 14:1. **Fail:** the grey hint inside empty boxes (e.g. "Main attic") was about 3.4:1. I darkened it to about 7.6:1. |
| Landmarks and labels | Pass | `header`, `nav`, `main` and `footer` are all there (the login page has no `nav`, since nobody is logged in). I clicked every label on the login, add property, attic area, photo and review forms, including each Yes and No, and each one moved to its field. The tests also check every field on every page has a label. |
| Zoom to 200% | Pass | Checklist, attic form and properties pages: nothing cut off or overlapping, and no sideways scrolling. |
| 375px wide and tablet | Pass | At 375px (iPhone SE) everything is one column. On a tablet (iPad Mini) the m² boxes and Yes/No questions sit in pairs. |
| Re-check: red border on a wrong value (10 Dec) | Pass | After adding the whole-number rules, a box with a wrong value turns red when you leave it. Tabbing on, the next box still has the dark focus outline, clearly different from the red. The rule under each number box (e.g. "Whole number, 10 or more.") is always there, so the red isn't the only signal; the rule text is 10.34:1 and the red border about 6.4:1 (borders need 3:1). Still fine at 200% zoom. |

## 4. What I fixed

- Focus outline made thicker, from the keyboard check.
- Grey hint text darkened to pass contrast.
- From testing the new design: with only one attic area, the photo's Area drop-down now starts on it.
- From testing the new design: once a measure has a photo, the upload form folds away behind an "Add another photo" button.
- From testing the new design: removing an attic area while photos are labelled with it is now refused ("Delete the photos of Extension first"), and renaming an area renames its photos' labels too. Before, removing my test extension left its photo behind, labelled with an area that no longer existed. This is business rule 10 in `docs/data-model.md`.
- From testing the new design: submit now needs a photo of every attic area, picked in the photo's Area. An extension is really another attic, so one photo for the whole attic wasn't enough (business rule 5).
- From re-scoring: the attic form said "Attic insulation (m²)" when it's the area being measured. Labels now say "Area of the attic", "Sloping ceiling area" and "Flat roof area", all three are whole numbers (the attic area 10 or more), and the rule is shown under each box before you type. Depth is a whole number, 0 if there's none. These rules are also in the database (migration 005).
- From re-scoring: the PM's "Move" button is now "Change stage", so it says what it does.
- Help text: wrote what Applicable means for each measure. I left out help on insulation depth because surveyors already know how to measure it, so that spec line was dropped.

## 5. What I could not fix, and why

- **A surveyor can't withdraw a submitted checklist.** Found in the heuristic review (user control and freedom). When I re-scored, I decided not to build this: once a checklist is submitted, the surveyor shouldn't change it, and the PM returns it if something needs fixing. Instead, pressing Submit for review now asks "Submit HC-0004 for review? You won't be able to change it until the Project Manager returns it." and only "Yes, submit" sends it.
- **Tailwind loads from a CDN.** The browser build is meant for trying things out, not a live site: every page needs the internet, and the styles are worked out in the browser each time. Before the app goes live for CA2, I'll switch to a built CSS file.
- **The redesign only covers the attic.** Cavity wall, EWI and internal insulation don't have area forms yet, so for those measures the photo's Area is still typed, not picked from a list. They'll be built in the new design next.

## 6. Scores after the redesign (stretch)

Re-scored on 2026-12-10, same attic journey as before, as a surveyor and as a project manager.

| Heuristic | Before | After | Evidence |
|---|---|---|---|
| Visibility of system status | 2 | 4 | Messages are full-width green "Done:" and red "Problem:" boxes, marking a measure gives a message, and each success message says the next step. The status is a coloured pill with the word in it. Next version: a "what's left to do" status, once the other measures are built. |
| Match to the real world | 4 | 5 | Marking attic Applicable opens the area form straight away, with a smaller "Add another area (e.g. extension)" button, and each area needs its own photo, which is how an inspection goes. Labels say "Area of the attic", not "Attic insulation". |
| User control and freedom | 2 | 4 | Photos can be deleted while Draft or Returned, and every form has Cancel or Back. I decided against withdrawing a submitted checklist; Submit now asks first instead. |
| Consistency and standards | 4 | 5 | All pages share one set of styles. Every action is a button, one blue main action per screen, red outlines for Remove, Delete and Archive. |
| Error prevention | 3 | 5 | Submit checks for an attic area and a photo of every area, a photo needs an Area or Caption, an area with photos can't be removed, attic numbers are whole (area 10 m² or more), and Submit asks "are you sure" first. |
| Recognition rather than recall | 3 | 4 | The attic form names the property, and the photo's Area is picked from a list. 4 rather than 5 until I've tested it with the other measures built. |
| Flexibility and efficiency of use | 2 | 4 | One tap per measure, the area form opens by itself, photos come last, and the only area is already picked. 4 until tested with all four measures. |
| Aesthetic and minimalist design | 3 | 4 | Colour for status and the main action, cards, short fields side by side, the photo form folded away once there's a photo. The look could be improved, but it's simple and clear. |
| Help users recover from errors | 3 | 4 | Big red messages that say what to do, submit names every area still missing a photo, and number boxes show their rule and turn red when you leave them with a wrong value. The browser's own pop-ups still use its wording. |
| Help and documentation | 1 | 5 | Help text under each measure, rules under the number boxes, and next-step messages. Surveyors already fill in paper versions of this checklist, so they don't need more than that. |

**Total: 44 / 50** (was 27).

**Did anything get worse?** Two things take an extra step: removing an area with photos (delete the photos first) and submitting (confirm first). Both are on purpose, to protect the evidence. The other is the Tailwind CDN: the old page worked without internet, and the new one loses its styles with no connection, which matters for surveyors in rural houses with poor signal. That's another reason to switch to a built CSS file (section 5).
