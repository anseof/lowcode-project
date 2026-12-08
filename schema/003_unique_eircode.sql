-- 003_unique_eircode.sql
-- Every Irish address has its own Eircode, so two properties with the same
-- Eircode means the same house was entered twice. Added after check_db.py
-- warned that scheme_property had no UNIQUE rule (Week 5 tidy-up, 8 Dec).
-- Eircodes are stored tidied (capitals, no space), so 'N37 AB12' and
-- 'n37ab12' are caught as the same code.

CREATE UNIQUE INDEX scheme_property_eircode_unique ON scheme_property (eircode);
