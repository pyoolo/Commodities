# Adding a project

The value of a container repo is consistency: a reader who understands one project should be able to navigate any other without re-learning the layout. These are the conventions that hold.

## Layout

```
projects/NN-short-name/
├── README.md            the write-up
├── <package>/           uniquely named — never "src"
│   ├── __init__.py
│   └── *.py
├── tests/
├── data/README.md       the sources, their licence and what is (not) in git
├── outputs/             generated; committed so the README renders on GitHub
└── run_analysis.py      seeded; regenerates everything in outputs/
```

Projects are numbered in reading order, energy first. There are no per-project `LICENSE`, `requirements.txt`, `setup.py`, `pyproject.toml` or `Makefile`: the repository has one of each at the root. Register the new project directory in the root `pyproject.toml` under `[tool.pytest.ini_options] pythonpath` (and its package under `known-first-party`) so it resolves during a full-suite run, and check that `make reproduce` runs it.

**On the package name.** Two projects both containing `src/` will shadow each other the moment `pytest` collects them together, and the failure is confusing when it happens. Use something descriptive: `fwdcurve`, `storagevalue`, `sparkspread`.

## Shared code

Anything used by two projects (or by a project and the EDHEC thesis) moves to `commodities_core/` and gets its own tests: delivery periods, contract calendars, roll-adjusted returns, the model-free variance strike. Duplicated utilities are how these repositories rot.

## The write-up

Structure, in this order:

1. **The question**, stated as a question in bold at the top. If you cannot phrase it as one, the project is a utility and belongs in `commodities_core`.
2. **Why it matters** — what downstream decision depends on the answer.
3. **The problem**, set up precisely, with the maths where maths is clearer than prose.
4. **The method**, including the choices that could have gone the other way and why they did not.
5. **Results**, with figures, and against a named baseline.
6. **Limitations** — mandatory, and specific. "This is a simplified model" is not a limitation; "the smoothness penalty will smear a structural break across the break" is.
7. **Reproduce** — the exact commands.

Write the limitations section honestly. A reader who finds a flaw you did not mention discounts everything else; a reader who finds you already named it trusts the rest.

## Baselines

Every result needs something to beat, and the baseline should be what a practitioner would actually do — not a strawman. Project 01 compares against a flat step unpack because that is the common desk shortcut, not against a random curve.

## Tests

The suite is the argument that the model does what the write-up claims. Aim for:

- **Exact properties tested exactly.** Where a property follows from the maths — no-arbitrage reconstitution, invariance to an irrelevant parameter, a limiting case — assert it to machine precision. Loose tolerances chosen after seeing the output test nothing.
- **Invariances.** If the write-up says a parameter should not affect the answer, test that it does not. Project 01's shape-prior level test caught a real bug this way.
- **Degenerate inputs.** Single quote, empty input, rank-deficient constraints, zero weights.
- **The baseline comparison**, so a regression that quietly makes the method worse than the naive approach fails CI.

## Data

One policy for every project:

- **Raw data never enters git.** `projects/*/data/` is ignored except its `README.md`. Licensed data (Bloomberg and similar) stays on the author's machine and is passed to `run_analysis.py` by path or environment variable.
- **Projects on real data commit only code and derived results**: figures, summary tables and the numbers quoted in the README, in `outputs/`. Nothing in `outputs/` may allow the raw series to be rebuilt.
- **Every project declares its sources in `data/README.md`**: what each source is, its licence, and what (if anything) of it is in the repository. A project on licensed data also documents the export layout, so someone with access can rebuild it.
- **Synthetic generators** live in the project package, are seeded, and expose the ground truth they generated so tests can check recovery against it.
- **Tests never need licensed data.** They run on small synthetic datasets so CI can run them.

## Style

- Comments explain the *modelling* choice. `# second differences, not first: a slope penalty would fight the seasonal trend` is useful. `# loop over products` is not.
- Docstrings state what a function is for and what could go wrong with it, not just its signature.
- `ruff check .` and `make test` pass; CI runs both on every push.
- Keep the numerics readable. If a closed form exists, use it and say so; if you reach for an iterative solver, say why the closed form did not survive.
