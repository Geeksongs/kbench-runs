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

- Scoring and metrics follow the official arena: virtual time is the instruction count at
  6.0 G instructions per second; memory is the peak resident size on mathlib.
- Only some free runners (so far Intel Xeon 6975P-C hosts) expose a hardware instruction
  counter. Each test group starts several candidate jobs; one on such a runner does the work.
- mathlib and cslib each get one runner; init and cedar share one; the remaining tests share one.
  Checkers are built and measured one at a time, never concurrently.
- The default is one round. `std` and `navier-stokes-euler` are not measured for now.

Run it from the Actions tab (workflow `bench`).
