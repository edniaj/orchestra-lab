# Research workbook · issued April 2026

The analyst sheet always values estimates at the supplied cut, even after an issuer reports. The earnings card has a separate freeze rule. Both use the same sheet calculations.

## Documented cell layout

The workbook consumes exactly `status, median, low, high, contributors, excluded`. Each included line contains `desk, source, id, value, fx`. Use the publishing desk's display name, the original partner code, the unmodified packet ID, the converted reading, and the fix ID or null for no conversion. Sort included lines by desk name. The omissions tab consumes `id, reason` in ascending packet ID order. Do not expose observations still behind a release gate.

At least two independent houses are needed. With fewer, the sheet keeps the evidence and leaves all three figures null. Use `empty` for no contributors, `thin` for one and `ready` otherwise. Compute the middle observation of the ordered readings, averaging the central two for even counts. Repeated values from independent houses each count. Low and high are the endpoints.

## Precision

Sales are in millions of the issuer's currency, EPS in individual currency units, margins in percentage points. Preserve exact decimal arithmetic through conversion, aggregation and comparison. At the output boundary only, use the workbook's `show` convention for every reading, spread endpoint, median and delta. Basis-point surprises use the same convention at zero places. The formatter handles negative zero.

The partner roster change and the treatment of missing evidence were approved separately in the acquisition ticket. Workbook readers use that disposition for the two evidence tabs.
