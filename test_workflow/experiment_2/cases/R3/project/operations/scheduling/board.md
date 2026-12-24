# Dispatch board

Editorial can import parts of a plan at different times. A plan line has a unique job code within its studio and a nonempty ordered list of distinct frame names. Dependencies are job codes in the same studio. A missing dependency holds the job. The publication desk's index acknowledgement is our release signal. A copied file, renderer finish or vote alone won't release anything.

The rack offers a list of lanes. Any match is sufficient. Among submitted, released jobs whose retry is due, highest priority wins. We break ties by oldest submission and then ascending code. The production start second counts.

Both a lost worker and a worker fault consume a run. After run n the retry is due at close + delay × 2^(n−1). Never allocate more than max_runs. Numbering starts at one per job. Keep failed and expired runs for accounting.
