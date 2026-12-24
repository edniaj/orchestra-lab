# Depot handoff · protocol 3

Each complete rental has a permanent sequence of Copy records. We address it by the tuple (studio slug, job code, run number, position). Positions start at zero in original frame order. The body of each is {"file": <rack 4 file record>}. The last position is a launch index with body {"index": [<same file records in order>]}. No other envelope fields reach the depot.

A file must be acknowledged before the next position can go out. The depot can lose a reply after writing. Repeating the very same tuple and payload is safe. If a launch attempt might have escaped, its screening clearance is binding, even after an outage or policy change. The first opening of that position closes voting.

The desk uses the acknowledgement timestamp of the launch index as its publication time, including when the first reply was lost.
