{
  "basis": "Independent reading of participant starter, briefs and four ordered updates per pilot. Stage 0 means the starter. Stage numbers indicate disclosure, regardless of document dates. No trials or grading materials.",
  "P01": {
    "0": {
      "sources": [
        "terminals/protocol.md",
        "council/workshop.md",
        "exchange/counter.py",
        "exchange/store.py",
        "public/test_display.py"
      ],
      "scope": "Check plant grants before any work. Desk alone posts. Audit, desk and chief read. Preserve ticket and label in v1, full card in v2, old null-payload prints and orders-only preview.",
      "replay": "Within plant and ticket, accept higher editions as complete replacements. Save payload, card and one permanent print atomically. Return stored card for older editions or decoded identical repeats. Equal edition with different content raises ValueError."
    },
    "1": {
      "sources": [
        "operations/picking.md",
        "integrations/picking.json",
        "exchange/erp.py (starter)"
      ],
      "policy": "Only clear slots with expiry at least ship day plus two qualify. Subtract reservations per slot, floor at zero. Fill named orders first without substitution, then open orders, stable within each group. Spend balances by expiry, lot, bin. Label counts picked grams. Show positive picks and shortages in assignment order."
    },
    "2": {
      "sources": [
        "integrations/relay.md",
        "incidents/picking.md"
      ],
      "replay": "Only relay drains this plant in id order up to the nonnegative limit. Count and delete successes including harmless repeats. Commit each with its acknowledgement. Propagate failure and retain that envelope and later ones. Both paths resolve maximum reading per bin and lot before quality checks, default zero. Conflicting winners raise ValueError."
    },
    "3": {
      "sources": [
        "records/recovery.md",
        "records/picking.md"
      ],
      "migration": "Chief restores uncopied folios by ticket with the same per-item commits. Keep image and inbox intact. Count and mark existing tickets without decoding. Otherwise import and print edition zero with copied flag atomically. Map shipment flag 1 to local, 0 to linehaul. Empty request lot becomes null. Reorder crates to bin then lot, convert held to hold or clear and use grams throughout."
    },
    "4": {
      "sources": [
        "council/amendment.md"
      ],
      "policy": "Chief signs once per plant. Atomically persist signature and recalculate non-null live and restored tickets. Append changed prints in ticket order at unchanged editions. Preserve sources and history. All subsequent paths including backlog use a one-day minimum only for signed local shipments. Holds always stand."
    },
    "fairness": "Specify the legacy collection key explicitly. I infer crates from a singular crate description. Clarify whether a higher live edition can replace a null-payload ticket. No sign return is promised. Avoid scoring a specific return."
  },
  "P03": {
    "0": {
      "sources": [
        "operations/counter.md",
        "committee/april-minutes.md",
        "exchange/bridge.py",
        "exchange/store.py"
      ],
      "scope": "Per company, clerk and controller submit. They and auditor read. Denial precedes lookup. Keep face-value card. Controller alone imports and corrects. The campus proposal has no force."
    },
    "1": {
      "sources": [
        "partners/settlement-v2.md",
        "partners/may-feed.md",
        "exchange/source.py (starter)"
      ],
      "replay": "Reserve leading @. Authorized same company ticket, ref, version and decoded body returns existing status regardless of sender. Reject disagreement. Internal worker retries terminal statuses unchanged. Recheck original sender on waiting jobs before document freshness. Missing or mismatched document becomes stale. Business errors leave waiting. Commit accepted event, nonzero signed cent deltas and done status together. Statements total through inclusive sequence.",
      "policy": "One schedule per ref. Use PaymentTerm in feed order with rounded fixed, remaining-percent, total-percent and final remainder. Combine matching dates."
    },
    "2": {
      "sources": [
        "operations/june-incident.md"
      ],
      "policy": "Collect positive amounts up to outstanding. Reverse an active key in full once. Never recycle keys. Reapply active total earliest first, retaining collected and unpaid buckets."
    },
    "3": {
      "sources": [
        "operations/recovery.md",
        "partners/july-extract.md",
        "partners/july-tape.txt"
      ],
      "migration": "Positive limit. Process unreceipted company items in order, preserving archive. Decode pipe-separated schedule, integer principal and fixed cents, decimal percentage points to trimmed fraction strings, remainder zero. Publish done under controller using original ticket and frozen version without freshness check. Receipt and count exact done duplicates too. Pending, stale, conflicting or second openings abort entire call."
    },
    "4": {
      "sources": [
        "operations/august-close.md",
        "committee/ratified.md"
      ],
      "policy": "Immediately use latest first only for campus with at least three distinct original nonzero maturities. Include queued and recovered work. Replay accepted bodies independently of current cards. Atomically restate one company, appending @ref SQL NULL events with nonzero deltas only for changed streams. Return changed count. Earlier deliveries after cutover absorb corrections themselves. Preserve old statements."
    },
    "fairness": "Clarify whether bank keys are unique per ref or across a company. No order is prescribed among streams in a bulk pass. Avoid requiring one."
  },
  "P05": {
    "0": {
      "sources": [
        "clients/terminal.md",
        "exchange/office.py",
        "exchange/store.py"
      ],
      "scope": "Check site badge first. Reader, clerk, reviewer and archivist may view. Clerk alone posts. Append per site and member, starting at revision one. Original decoded receipt repeats return original revision even after correction. Reject conflicts. Empty active journal gives v1 paper total if available, otherwise None. Empty v2 gives None."
    },
    "1": {
      "sources": [
        "branches/shifts.md",
        "exchange/product.py (starter)"
      ],
      "policy": "Replay by ascending position then case-sensitive receipt. Last booking or cancellation wins per shift. Allocate newest first across kinds. Extend overnight ends one day. Hold overlapping candidates, allow touching. Return accepted minutes, Tryton hours, roster by start and held IDs lexically."
    },
    "2": {
      "sources": [
        "audit/clock-incident.md",
        "minutes/region.md"
      ],
      "replay": "Apply inclusive revision cutoff before business ordering. Reviewer alone appends one !ticket revision for whole replacements or withdrawals of active originals. Compare changes on retry before checking expected revision or membership. Reject conflicts. Unsigned proposal changes nothing."
    },
    "3": {
      "sources": [
        "records/transfer.md",
        "records/shifts.md"
      ],
      "migration": "Archivist selects unimported non-null originals by member within site before nonnegative limit. Convert job, clock and span to desk booking with wrapped end. Append @ at business position zero and next revision even with live entries. Preserve originals, mark imported and return count. Roll back the page together."
    },
    "4": {
      "sources": [
        "contracts/region.md"
      ],
      "policy": "Only v2 members with exact R- prefix allocate desk then reserve, newest first within kind, across history including cutoffs, corrections and imports. V1 and others retain ordinary rules. Never rewrite journal."
    },
    "fairness": "The brief suggests a page means the whole migrate batch. Define that boundary explicitly and state whether imported @ is correctable. Distinguish no active receipts from active cancellations leaving no bookings."
  }
}
