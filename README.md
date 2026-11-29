# kbench-runs

Same-machine timing of Lean 4 proof checkers on free GitHub-hosted runners.

Derived from [leanprover/lean-kernel-arena](https://github.com/leanprover/lean-kernel-arena)
at commit `df9e3c7` (Apache License 2.0, see `LICENSE`). This is an independent measurement,
**not** the official arena, and its numbers are not directly comparable with the official ones.
The original documentation is in `UPSTREAM-README.md`.

Changes from upstream: the site deployment, release, DOI and analytics files are removed;
`bench/rounds.py` and `.github/workflows/bench.yml` are added. Checker and test definitions
are unchanged.

## Method

- All checkers run one after another on the same runner, never concurrently.
- Three rounds by default, rotating the checker order; medians and spread are reported.
- The CPU model and machine details are recorded with every run.
- Free runners expose no hardware instruction counter, so ranking uses wall time.

Run it from the Actions tab (workflow `bench`); each run on `main` replaces the published page.
