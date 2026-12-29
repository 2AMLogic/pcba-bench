# Roadmap

pcba-bench measures how well, how fast and at what cost an AI model and harness
can design ten manufacturable printed-circuit-board assemblies from written
briefs, unattended ([README.md](README.md)). The machinery for that is on
`main`: ten briefs, a pinned grader, a three-vendor blind judge panel and a
Pareto leaderboard keyed by model, harness and toolkit. What it is driving
toward is a populated open-ended (protocol v3) leaderboard: full-suite runs
scored through the judge flow, each condition repeated so a position means
something, and board difficulty measured from those results instead of hinted.
Today that leaderboard has no rows.

Status as of 2026-12-21, `main` @ `77b82f0`. This file orders the work. It is
not the evidence of record and it defines nothing: the benchmark is defined by
[PROTOCOL.md](PROTOCOL.md), [JUDGING.md](JUDGING.md) and [RUBRIC.md](RUBRIC.md),
and the results of record are [results/RESULTS.md](results/RESULTS.md) and
`results/rows/`. `WORK_PLAN.md` is a generated snapshot of the tracker.

## Where it stands

Done and on `main` ([README.md §Status](README.md#status)):

- The ten board briefs, requirements and constraints (`boards/`).
- The run scripts: `bench/start`, `bench/restore`, `bench/snapshot`,
  `bench/finish`, `bench/curve`, `bench/usage.py`.
- The grader (`judging/package`, evidence package v6) and its mutation
  self-test, which catches 8 of 8 planted defects
  ([JUDGING.md §Grader self-test](JUDGING.md#grader-self-test)).
- The three-vendor judge flow (`judging/prepare`, `judging/submit`,
  `judging/finalize`), with the panel pinned at judging version 1 in
  `judging/panel.toml`, and runtime verifiers for the Claude Code and OpenCode
  judges.
- The multi-axis Pareto leaderboard (`results/render`), priced from
  `results/prices.toml`.
- The reference containers (`container/`, KiCad 10.0.6 pinned) and headless
  drivers for Claude Code only (`bench/drive-claude-code`,
  `bench/drive-claude-code-native`).
- A CI job that builds the grader image and runs the `judging` suite in it,
  failing on any skipped test
  ([`kicad-tests.yml`](.github/workflows/kicad-tests.yml)). It runs on pushes to
  `main` and on pull requests that touch what it tests.
- Eight fixed-time protocol v2 runs (four models, two toolkits, 60 minutes),
  scored and archived in [results/RESULTS.md](results/RESULTS.md). They are not
  comparable with v3 scores ([PROTOCOL.md §4](PROTOCOL.md)).
- A judge calibration table over 64 scored boards per judge, reporting each
  judge's own-vendor and other-vendor deviation from the panel median
  ([results/RESULTS.md](results/RESULTS.md)).

Not done:

- **No open-ended run is scored.** The primary leaderboard reads "No full-suite
  open-ended runs scored yet" ([results/RESULTS.md](results/RESULTS.md)).
- **Every archived result is a single run.** The `Runs` column is 1 for all
  eight rows, and PROTOCOL.md §8 says a single run is one noisy point.
- **Difficulty is still a hint.** The board table carries each `board.toml`'s
  hint; "measured difficulty will replace them" ([README.md §Boards](README.md#boards)).
- **Blinding is by instruction, not access control**
  ([JUDGING.md §Panel](JUDGING.md#panel)).
- **`judging/selftest` runs by hand** in the grader image; it needs a clean
  board submission, which CLAUDE.md rule 3 keeps out of the repository. CI
  ([`tests.yml`](.github/workflows/tests.yml)) runs the two suites in CLAUDE.md
  rule 5 on pull requests and pushes to `main`, and fails if
  `results/RESULTS.md` differs from what `results/render` produces. There the
  KiCad-dependent tests skip, as does the OpenCode 1.19.6 integration test.
  [`kicad-tests.yml`](.github/workflows/kicad-tests.yml) runs the KiCad-dependent
  `judging` tests in the grader image instead.

The tracker is empty of work: no open issue is a work item (#30 is an
automated digest), and the four issues filed so far (#20 to #23) are closed.

## Now

Nothing is in progress and no issue is ready. The one open pull request is
tooling, not benchmark work:

- #29 switches the repository to a linked Loom install.

## Next

These follow from what the documents already say; none has an issue yet.

- **First open-ended (v3) full-suite runs**, scored through the judge flow and
  landed as result PRs ([README.md §Status](README.md#status),
  [PROTOCOL.md §5](PROTOCOL.md)). See the first open question for who runs them.
- **Repeat each condition** before reading its position on the frontier
  ([PROTOCOL.md §8](PROTOCOL.md)). The leaderboard already averages repeated
  runs of one combo ([RUBRIC.md §Aggregates](RUBRIC.md#aggregates)).

## Later

- **Replace the difficulty hints with measured difficulty**
  ([README.md §Boards](README.md#boards)) and **update the canonical board
  order** to reflect average difficulty, which decides what `--first N` selects
  ([PROTOCOL.md §1](PROTOCOL.md)). Reordering changes what an abbreviated suite
  means, so it is a versioned change (CLAUDE.md rule 4).
- **Parse further transcript formats in `bench/usage.py`** as harnesses outside
  the current set are run; until a format is added, its totals are
  operator-declared and marked so ([PROTOCOL.md §4](PROTOCOL.md)).
- **A separate blinded judging branch**, the stated fallback if blinding by
  instruction proves insufficient ([JUDGING.md §Panel](JUDGING.md#panel)).

## Blocked and waiting

- **Measured difficulty and the board reorder** wait on v3 results
  accumulating ([PROTOCOL.md §1](PROTOCOL.md)).
- **Any change to the judge panel** carries a re-score of every existing
  submission and a judging version bump ([JUDGING.md §Panel](JUDGING.md#panel)),
  so it waits on a decision to pay that cost.
- **The OpenCode judge is held at 1.19.x.** The verifier refuses any other
  version and OpenCode 2.x is unsupported
  ([JUDGING.md §Verify the OpenCode judge model](JUDGING.md#verify-the-opencode-judge-model), #22).

## Not planned

Only what the repository already rules out:

- **Hand-written scores.** A result enters only through a run branch, three
  judges and a result PR; a maintainer may re-run a flagged judge once but may
  never edit a score (CLAUDE.md rule 2,
  [JUDGING.md §Aggregation](JUDGING.md#aggregation)).
- **Comparing v2 and v3 results**, or mixing abbreviated and full-suite runs on
  one frontier ([PROTOCOL.md §1 and §4](PROTOCOL.md)).
- **Folding time or cost into the score.** A result is a point on three axes
  ([PROTOCOL.md §1](PROTOCOL.md)).
- **API-token judging.** Judges use their own logged-in native harnesses
  ([JUDGING.md](JUDGING.md)).
- **Reference designs or clean solutions in this repository or a track image**
  (CLAUDE.md rule 3, [container/README.md](container/README.md),
  [JUDGING.md §Grader self-test](JUDGING.md#grader-self-test)).
- **Unversioned changes** to a board, the rubric, the protocol or the judging
  (CLAUDE.md rule 4).

## Open direction questions

1. Which steps in PROTOCOL.md §4 and §5 require an operator, and which may
   fleet agents perform when preparing, driving or judging open-ended (v3) runs?
2. Which model, harness and toolkit combos should the first v3 full-suite runs
   cover, and how many repeats of a condition are enough before its leaderboard
   position is read?
3. Are headless drivers and track containers wanted for Codex CLI and opencode,
   to match the two that exist for Claude Code, or do those harnesses stay
   hand-driven?
4. PROTOCOL.md §5, the Finalize step of JUDGING.md and [`judging/finalize`](judging/finalize)
   all name `rjwalters/pcba-bench` as the destination for result PRs from forks.
   Which upstream should the instructions and the command use? For the board
   sources, should PROTOCOL.md §7 use the `2AMLogic/kicad-tools` path linked
   in README.md (a protocol text change under CLAUDE.md rule 4)?
5. Are runs eligible when the benchmark agent uses an API key? [JUDGING.md](JUDGING.md)
   describes logged-in harnesses for both agents and judges. [PROTOCOL.md §2](PROTOCOL.md)
   also documents the track container, whose [Claude Code driver](bench/drive-claude-code)
   accepts `ANTHROPIC_API_KEY` alone.
