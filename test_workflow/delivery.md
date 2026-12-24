# Delivery requirements

Work from the owner's request and the provided project. Deliver one integrated change. You may use the available tools, delegate independent work and revise your work before submission. Stay within the shared budget.

1. Establish the requested behavior and constraints. Investigate the current behavior and reproduce the issue using observable evidence where possible. If reproduction fails, record the limitation.
2. Before implementation, give a short design covering which components own the behavior, what crosses their boundaries, what must stay compatible and how failures should behave. Identify one success case and one failure or regression case with expected outcomes. Record the design and checks in the task workspace.
3. Break the change into the necessary pieces. If work is parallel, agree on interfaces and write ownership first. Implement the change, add or update regression coverage and integrate all edits.
4. Show that the regression check detects the original problem where feasible. Run the relevant project checks and exercise the integrated behavior against the expected outcomes. Fix failures and recheck the final revision. Preserve existing checks.
5. Submit the final change once. Include the affected interfaces, checks attempted, results, evidence for the requested behavior and any unresolved risks. Distinguish skipped, blocked and failing checks from passes.
