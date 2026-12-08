-- 002_ewi_approval_hook.sql
-- CA1 automation #1: the EWI finish approval webhook (POST /hooks/ewi-approval).
-- Make sends each approved form submission here; the app gives it a reference.
-- Only references and the finish are stored: no homeowner names or addresses
-- (they stay in the Google Sheet), so the app holds as little personal data as possible.

CREATE TABLE ewi_approval (
    approval_id         INTEGER PRIMARY KEY,
    submission_id       TEXT    NOT NULL UNIQUE,            -- from Make; the same submission twice gets the same reference
    reference           TEXT    NOT NULL UNIQUE,            -- EWI-YYYYMMDD-NNNN, made by the app
    property_reference  TEXT    NOT NULL,                   -- as typed on the form (not linked: form properties aren't all in the app)
    proposed_finish     TEXT    NOT NULL,
    received_at         TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);
