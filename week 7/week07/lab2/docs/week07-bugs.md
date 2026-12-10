# Week 7 - Bugs found by checking and testing

## Bug 1
- **Found by:** pytest (a test written from the spec)
- **Where:** validators.py, is_valid_title
- **What the specification says should happen:** A title can be up to and including 200 characters, so a title of exactly 200 characters should be accepted.
- **What actually happened:** The code used < instead of <=, so a title of exactly 200 characters was incorrectly rejected.
- **How I fixed it:** Changed the operator from < to <=.
- **The test or rule that now catches it:** test_200_character_title_is_valid (in test_from_spec.py)

## Bug 2
- **Found by:** Ruff (F821 undefined name, E722 bare except)
- **Where:** lint_practice.py, average_score
- **What the specification says should happen:** The function should return the real average of the scores (and 0 only when there are no scores).
- **What actually happened:** The code returned an average of zero because the variable total wasn't spelled correctly (totl), and the bare except hid the error instead of reporting it. This would give the user an incorrect result without indicating that there's a problem with the code.
- **How I fixed it:** Fixed the typo (totl to total), removed the try/except, and added "if not scores: return 0" at the top.
- **The test or rule that now catches it:** Ruff rules F821 and E722
