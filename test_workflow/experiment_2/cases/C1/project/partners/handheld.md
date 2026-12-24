# Salthill scanner · 1.7 deployed

POST JSON to /ops/{shop}/{ref}/events/ or forward the same payload inside a night record. The shop and reference come from routing. Each identifier is a case-sensitive ASCII letter, digit, hyphen or underscore string of length 1–50. Use the existing wire validators for counts, sequence and offset-qualified instants. A packet has a nonempty lines array. Identical line codes within one packet are **invalid** on 1.x.

| Field | Sender value |
| --- | --- |
| id | event identifier, local to this order |
| seq | positive revision, starts at 1 |
| at | capture time, e.g. 2026-12-07T18:35:00+01:00 |
| op | ship or cancel |
| lines | objects with line identifier and qty |

An absent version means 1. A numeric v of 1 is equivalent. The receipt extension adds op return with mandatory source (dispatch event identifier) and reason (restock or quarantine). Returns still use lines. No source or reason on ship and cancel. The scanner occasionally appends a trace string. Reject other fields, including inside the lines. Only integer v is a version.

Existing reply codes are in [the service logbook](../ops/responses.md). Legacy till receipts include a single line. Newer tills already support several.
