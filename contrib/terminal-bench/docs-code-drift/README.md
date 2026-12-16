# docs-code-drift

A small package and its documentation have drifted apart. The agent has to find every claim the code no longer honours, report them exactly, and leave behind a checker that works on docs it has never seen.

## Difficulty explanation

The hard part is not parsing markdown, it is deciding what counts as a claim and what the code actually promises: a documented default that names a constant, a range that is off by one at the boundary, a flag that was removed, an exit status that belongs to argparse rather than to the code. Missing a real disagreement and inventing one both fail, and the illustration convention means some code blocks must be left alone.

## Solution explanation

Load the package, introspect the real signatures and the argument parser, then read each document line by line applying one rule per claim shape. Resolve documented defaults that name module constants before comparing, exercise a documented range at its boundaries rather than trusting the text, and skip any code block preceded by the illustration marker.

## Verification explanation

The verifier compares the submitted report against the exact set of disagreements for the visible docs, then runs the submitted checker on a second package and docs set the agent has never seen and compares that output the same way. A hardcoded report passes the first check and fails the second.

## Relevant experience

i'm new to building ai systems. i make small ones, keep a note of what breaks, and try to check my own work.
