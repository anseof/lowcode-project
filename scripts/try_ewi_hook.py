"""Send good and bad requests to the running app's EWI approval webhook and show what comes back.

Start the app first in another window, with the token set:
    Windows:  set HOOK_TOKEN=demo-token
              python app.py
Then, in a second window:
    Windows:  set HOOK_TOKEN=demo-token
              python scripts/try_ewi_hook.py

Uses only the standard library. All data is invented.
"""
import json
import os
import urllib.error
import urllib.request

URL = os.environ.get("HOOK_URL", "http://127.0.0.1:5000/hooks/ewi-approval")
TOKEN = os.environ.get("HOOK_TOKEN", "")

GOOD = {
    "submission_id": "test-row-2",
    "property_reference": "HC-0001",
    "proposed_finish": "Dash Finish",
    "homeowner_approved": "Yes",
    "contractor_approved": "Yes",
}

CASES = [
    ("Good submission", GOOD, TOKEN),
    ("Same submission again (fires twice)", GOOD, TOKEN),
    ("Missing property_reference", {k: v for k, v in GOOD.items() if k != "property_reference"}, TOKEN),
    ("Empty body", None, TOKEN),
    ("property_reference not a reference", {**GOOD, "property_reference": "not a ref"}, TOKEN),
    ("Very long finish (5000 characters)", {**GOOD, "proposed_finish": "x" * 5000}, TOKEN),
    ("Contractor has not approved", {**GOOD, "contractor_approved": "No"}, TOKEN),
    ("Wrong token", GOOD, "wrong-token"),
]


def send(body, token):
    data = b"" if body is None else json.dumps(body).encode()
    request = urllib.request.Request(
        URL, data=data, method="POST",
        headers={"Content-Type": "application/json", "X-Hook-Token": token})
    try:
        with urllib.request.urlopen(request) as response:  # nosec B310
            return response.status, response.read().decode()
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode()


def main():
    if not TOKEN:
        raise SystemExit("Set HOOK_TOKEN first (the same value the app was started with).")
    for name, body, token in CASES:
        status, text = send(body, token)
        print(f"{name}\n  -> {status} {text.strip()}\n")


if __name__ == "__main__":
    main()
