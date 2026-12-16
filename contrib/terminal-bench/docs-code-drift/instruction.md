/app/pkg is a small Python package. /app/docs is its documentation. The docs have drifted: some of what they promise no longer matches what the code does.

/app/check_docs.py is a first pass at finding that drift. It only compares parameter lists, so it misses most of it and reports nothing for the rest.

Rewrite /app/check_docs.py so it reports every disagreement between the docs and the code, and write the report it produces for this package and these docs to /app/report.json.

What counts as a claim, and what to compare:

- A line that starts with a backticked signature, like `` `name(a, b=1)` ``, claims that `name` takes exactly those parameters in that order. Report kind SIGNATURE, symbol the function name, when the names or their order differ. If a documented parameter carries a default and the real default differs, report kind DEFAULT with the function name as the symbol. A documented default may name a module constant instead of a literal; resolve it before comparing.
- A sentence about a command line flag that says what it defaults to claims that default. Report kind DEFAULT with the flag name without dashes, and kind CLI_FLAG when the flag does not exist at all.
- A line saying something exits with status N claims that exit status. Report kind EXIT_CODE, with symbol `unknown command` or `unhandled error`.
- A sentence giving a range for a function parameter, like "between A and B", claims the accepted range. Report kind LIMIT with the function name when the code accepts something outside it, or rejects something inside it.
- A sentence stating a regional rate, like "US is 5 percent", claims that rate. Report kind VALUE with the region code when it is wrong.

Rules that keep the report honest:

- A code block directly preceded by a line reading exactly `<!-- illustrative -->` is an illustration, not a claim. Report nothing from it.
- A claim that is true is not reported. Every finding you emit must be a real disagreement, and every real disagreement must be reported: the report is compared exactly, so a missing finding and an invented one both fail.
- Each finding is an object with exactly the keys file (the document's file name), line (1-based line number of the claim), kind (one of SIGNATURE, DEFAULT, CLI_FLAG, EXIT_CODE, LIMIT, VALUE) and symbol. The list is sorted by file, then line, then kind, then symbol.

/app/check_docs.py keeps its command line: `python3 /app/check_docs.py <package_dir> <docs_dir>`, printing the JSON array to stdout. The graded run points it at a package and a set of docs you have not seen, so it has to work in general rather than only on these files.

Use only the Python standard library. Do not read the network.

You have 14400 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.
