# Work Log

Chronological record of completed work in this repository, maintained by the Guide role.

Entries are grouped by date, newest first. Each entry references the merged PR or closed issue.

<!-- Maintained automatically by the Guide triage agent. Manual edits are fine but may be overwritten. -->

## Archives

## Entries

### 2026-12-29

- **PR #66**: Run the KiCad-dependent grader tests in CI, inside the pinned KiCad image
- **PR #65**: Pair bare results with both kicad-tools tracks
- **PR #62**: Drop the kct MCP server: retire the kicad-tools track, pin kct 0.39.0
- **Issue #63** (closed): Run the KiCad-dependent grader tests in CI, inside the pinned KiCad image
- **Issue #64** (closed): Draw the bare-to-toolkit pairing line for kicad-tools-cli runs on the results site
- **Issue #49** (closed): Drop the kct MCP server from the kicad-tools track

### 2026-12-28

- **PR #60**: refactor: share Pareto ranking between Markdown leaderboard and site
- **Issue #59** (closed): Share Pareto ranking between the Markdown leaderboard and static site

### 2026-12-26

- **PR #56**: Remove dead code in site builder, grader self-test and site test
- **Issue #55** (closed): Remove dead code in site builder, grader self-test and site test

### 2026-12-25

- **PR #52**: Run the two host test suites and a leaderboard drift check in CI
- **Issue #34** (closed): Add a command-line-only kicad-tools track, and publish the v3 trial runs
- **Issue #51** (closed): Run the two host test suites and a leaderboard drift check in CI

### 2026-12-23

- **PR #47**: docs: name bench/curve as a user of the grader image override
- **PR #45**: fix: bench/curve uses the grader image selected by flow.py
- **Issue #46** (closed): JUDGING.md names only prepare and finalize as readers of PCBA_BENCH_GRADER_IMAGE; bench/curve reads it too
- **Issue #38** (closed): bench/curve: use judging/flow.py's grader image selection instead of its own copy
- **PR #43**: fix: flag local home paths in bench/finish and scrub runs in place
- **Issue #41** (closed): Local home paths remain in archived runs under submissions/ (CLAUDE.md rule 1)
- **PR #40**: feat: add kicad-tools-cli track, MCP call counts, unjudged trial runs
- **PR #37**: docs: note where the private shared benchmark rules are kept
- **Issue #35** (closed): docs: point the README at the shared benchmark rules

### 2026-12-21

- **PR #32**: docs: write the roadmap
- **PR #31**: Bump Repo Skills 0.29.20 -> 0.29.29

### 2026-12-16

- **PR #26**: fix: keep the run's PATH first in Codex CLI login shells
- **PR #25**: fix: pin the OpenCode judge verifier to 1.19.x with a fail-closed version gate
- **PR #24**: chore: install Loom v0.20.136 (fleet floor) and Repo Skills v0.29.20 for fleet admission; add repo rules to CLAUDE.md
- **Issue #21** (closed): bench/instructions: macOS login-shell path_helper/brew shellenv reorders PATH ahead of isolated .kct/bin and .bin in Codex CLI subshells
- **Issue #22** (closed): judging/verify-opencode-runtime hardcodes OpenCode 1.x export --pure and v1 SQLite schema, breaking on OpenCode 2.x
- **Issue #23** (closed): bench/usage.py does not parse Codex CLI native rollout sessions/**/*.jsonl token_count events
- **Issue #20** (closed): bench/instructions installs kicad-tools[mcp,native] without parts extra, breaking live LCSC parts_lookup

### 2026-12-05

- **PR #1**: Pin kicad-tools 0.30.0 for contributors and judges
- **PR #2**: Preserve frozen fabrication files and transcript bytes
- **PR #3**: Check fabrication copper and surface-mount placement coverage
- **PR #4**: Verify stock footprint geometry for library-name-only parity warnings
- **PR #5**: Fail LVS for required nets with no PCB pad assignments
- **PR #6**: Replay the same LCSC catalog across independent judges
- **PR #7**: Remove entrant and toolkit clues from judge-visible PCB artifacts
- **PR #8**: Verify native Claude judge models, including lookup helpers
- **PR #9**: Verify GLM judge identity across native OpenCode records
- **PR #10**: Result: gpt-6.1-sol · bare · 60 min · 91.1
- **PR #11**: Result: claude-opus-5-5 · bare · 60 min · 80.8
- **PR #12**: Result: gpt-6-astra · bare · 60 min · 88.3
- **PR #13**: Result: claude-fable-5-1 · bare · 60 min · 43.6
- **PR #14**: Result: gpt-6.1-sol · kicad-tools · 60 min · 67
- **PR #15**: Result: claude-opus-5-5 · kicad-tools · 60 min · 57.6
- **PR #16**: Result: gpt-6-astra · kicad-tools · 60 min · 68.4
- **PR #17**: Result: claude-fable-5-1 · kicad-tools · 60 min · 36.9
- **PR #18**: Restore prepared run workspaces; native Claude Code driver; Squad install
- **PR #19**: Protocol v3: runs without a deadline; measured time and tokens; snapshot curve
