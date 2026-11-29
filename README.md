# kbench-runs

Same-machine timing of Lean 4 proof checkers on free GitHub-hosted runners.

Derived from [leanprover/lean-kernel-arena](https://github.com/leanprover/lean-kernel-arena)
at commit `df9e3c7` (Apache License 2.0, see `LICENSE`). This is an independent measurement,
**not** the official arena, and its numbers are not directly comparable with the official ones.
The original documentation is in `UPSTREAM-README.md`.

Changes from upstream: the site deployment, release, DOI and analytics files are removed;
`bench/` and the workflows `bench` and `publish` are added. Checker and test definitions
are unchanged.

## Method

- The large tests (mathlib, cslib) each get one runner; init and
  cedar share one. For each test all checkers run one after another, never concurrently.
  The default is one round; up to three rounds in rotating order can be requested, and then
  medians and spread are reported.
- `std` and `navier-stokes-euler` are not measured for now.
- The remaining tests run once and are scored for correctness only.
- The CPU model and machine details are recorded with every round.
- Ranking uses wall time. Instruction counts are recorded where the runner exposes a hardware counter.

Checkers are built and measured one at a time, so each result appears as soon as it is ready.
Run it from the Actions tab (workflow `bench`).
