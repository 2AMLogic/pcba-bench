# Run protocol (v3.2: suite runs without a deadline)

This document is normative. A submission that doesn't follow it is not scored.

## 1. The task

A **run** is one agent session with all ten boards in `boards/` and **no deadline**. The agent designs manufacturable PCBAs from the written briefs. It chooses which boards to attempt, in what order, how far to take each one, and when the run is finished. The run's wall-clock time and token use are measured and published next to its score (§4).

- Each attempted board is graded and judged on its own (`RUBRIC.md`) and scores 0–100.
- An unattempted board scores 0.
- The run's **suite score** is the mean over all boards in the run's suite (all ten boards for a full run, or the selected subset for an abbreviated run). It is reported with the count of boards that pass the Manufacturable flag, the time the run took and the tokens it used. Time and tokens don't change the score: a result is a point on three axes, and results are compared as a frontier (§8).

**Abbreviated runs.** For faster iteration or lower-cost comparisons, `bench/start --first N` limits a run to the first `N` boards in canonical suite order (or `--boards ...` for an explicit subset). The workspace, prompt, and `suite_score` cover only those `N` boards, and `results/RESULTS.md` ranks each board subset in its own separate leaderboard so full-suite and abbreviated runs are never mixed on the same frontier. As empirical results accumulate, the canonical board order will be updated to reflect average difficulty.

The boards differ widely in difficulty and are not a ladder. Difficulty is measured from results.

## 2. Input file set

The agent's workspace contains exactly this, and nothing else:

```
boards/<id>/BRIEF.md            customer-style description of what the board must do
boards/<id>/requirements.toml   numbered requirements (R1...) with must, category, text, evidence
boards/<id>/board.toml          fab, assembly, max_layers, optional max_board_mm
deliverables/<id>/              empty; the agent's output goes here
PROMPT.md                       the initial prompt (also sent as the first message)
```

There is one `boards/<id>/` and one `deliverables/<id>/` for each of the ten boards.

The environment also provides:

- **KiCad 10** (`kicad-cli` plus the standard symbol, footprint and 3D libraries), the same version for every submission. The grader always runs in the pinned container in `container/` (KiCad 10.0.6).
- Whatever the submitter's **tools supplement** declares, **installed before the clock starts**. Installing tools during a run is part of the run's measured time.

`bench/start` creates the workspace **outside** your fork's checkout, so the agent can't see this repository, other submissions or its history. Agents may run in their native harness on the host (no API tokens needed) or in a track container (`container/`, `bench/drive-claude-code`). Either way, the agent must not access existing designs of these boards (§7).

## 3. Prompts

Exactly two texts may reach the agent:

1. **Initial prompt.** Send `PROMPT.md` once, as the first message of a fresh session. It is `prompts/initial.md`, filled in by `bench/start`, plus your tools supplement.
2. **Continue prompt.** Send `prompts/continue.md` verbatim whenever the agent stops without having declared the run finished (§4), as often as needed. Alternatively, configure it as the agent's built-in goal or loop input (for example a Claude Code Stop hook or `/loop`, or a Codex goal), with the same text and no additions.

Nothing else may be sent: no corrections, hints, grades, error excerpts or approvals. If the agent asks a question, answer it with the continue prompt. Pre-approve permission prompts, for example with the harness's auto-approve or bypass mode; don't answer them by hand.

### Tools supplement

Your supplement describes the tools available to the agent, following `prompts/tools/TEMPLATE.md` (600 words max). There is one supplement per toolkit. Reference supplements:

- `prompts/tools/bare.md`: KiCad 10 CLI, Python and the web.
- `prompts/tools/kicad-tools-cli.md`: bare plus the `kct` command line.

`kicad-tools-cli` installs `kct` 0.39.0, which has no MCP server. `bench/instructions` writes an empty MCP config, and `bench/drive-claude-code-native` refuses a session whose MCP config registers a server. The earlier `kicad-tools` track (`kct` 0.30.0, command line and MCP server) is retired: `bench/start` refuses it (§10).

A supplement must not contain design advice, board-specific content or pointers to existing designs.

## 4. Time, tokens and the end of a run

**The end.** The initial prompt tells the agent to declare the run finished by writing a `.done` file in the workspace and then stopping. The run ends when the agent stops and that file exists. If the agent stops without it, send the continue prompt. `bench/finish` then snapshots `deliverables/`. Anything produced later is ignored.

**The safety ceiling.** A run that never declares itself finished is stopped at a ceiling, 8 hours by default (`bench/start --ceiling-minutes`). The prompt states the ceiling. It is a cut-off, not an allotment: a run that reaches it is scored on what `deliverables/` holds and is reported as cut off (`end_reason: ceiling`). The drivers also stop a session that ends five turns in a row at once without the declaration (`stalled`).

**What is measured.** `bench/finish` records these in `run.json`, from the clock and the transcript, never from the operator's own count:

- **Time**: wall-clock minutes from sending the initial prompt to the end of the run. The clock doesn't pause for slow tools, rate limits or crashes. After a crash you may restart the same agent in the same workspace with the continue prompt, and the clock keeps running.
- **Tokens**: by class (uncached input, cache read, cache write, output) and by model, as the harness logged them (`bench/usage.py`). Where a transcript carries the harness's own cost figure, that is recorded too.
- **Time in tools**: the part of the wall-clock time during which at least one tool call was running.
- **MCP calls**: the number of MCP tool calls, per server, as the harness logged them (`bench/usage.py`): Claude Code's `mcp__<server>__<tool>` tool uses, Codex's `mcpToolCall` and `mcp_tool_call` items, and the `mcp_call` response items of a Codex session rollout. A transcript format that carries no count records `null`, never a zero. Whether an agent used a registered server is thus measured per run, not counted by hand.

`bench/usage.py` reads Claude Code `stream-json` logs, Codex app-server logs, native Codex CLI session rollout logs (`~/.codex/sessions/*/*/*/*.jsonl`), `codex exec --json` logs, and OpenCode JSON streams/exports. For any other transcript format the operator declares the totals (`--tokens`, `--cost-usd`), and the result is marked as operator-declared until the format is added.

**Comparable time.** Wall-clock time is a result, so run one condition at a time on a host that is otherwise idle, and name the host in the result PR.

**Snapshots.** During the run, `deliverables/` is snapshotted every five minutes: by the drivers, or by `bench/snapshot` for a run driven by hand. `bench/finish` stores the history as `refs/snapshots/<run-id>`. `bench/curve` then runs the deterministic grader on every snapshot and writes `curve.json`: which boards were attempted and which passed the Manufacturable flag at each point in time. The curve shows what the run had achieved by any point in time, for example 60 minutes in. That is not the same as a run under a 60-minute deadline, where the agent knows the limit and plans for it. Judges score only the final state.

**Earlier results.** Runs made under protocol v2 had a fixed 60-minute allotment and a prompt that said so. They stay in the results as their own group and are not comparable with v3 scores, because under v2 an agent that ran out of time scored 0 on the boards it hadn't reached.

## 5. Running it (git-native: branch → run → three judges → PR)

```bash
# 0. Fork rjwalters/pcba-bench (or work on a branch of it) and clone it.
#    Build the grader image once: docker build --platform linux/amd64 -t pcba-bench/base -f container/Dockerfile .

# 1. Start: creates branch run/<run-id> and the workspace ~/pcba-bench-runs/<run-id>/
#    Add `--first N` for an abbreviated run over just the first N boards.
bench/start --harness claude-code --model claude-opus-5-5 --track kicad-tools-cli \
            --tools prompts/tools/kicad-tools-cli.md

# 2. Run: open the agent's native harness with that workspace as cwd, send PROMPT.md,
#    and at the same moment start the clock and the snapshot timer:
bench/finish <run-id> --mark-start
bench/snapshot <run-id>          # leave running in a second terminal
#    Use only the continue prompt (§3) until the agent has declared the run finished (§4).
#    For Claude Code, bench/drive-claude-code-native does steps 2 and 3 headless.

# 3. Submit: when the run has ended, snapshot and commit to the run branch, then grade the curve
bench/finish <run-id> --transcript path/to/session.jsonl --continues N
bench/curve <run-id>

# 4. Judge: open judge/<run-id> in each judge's native harness (JUDGING.md) and send
#    prompts/judge-session.md. Each judge adds one commit; the last one to finish scores
#    the run, adds its row to results/ and opens the PR to main.
```

All commits on the run branch are made by the scripts, with neutral messages and no tool trailers, so a judge can't learn the agent from the history.

### Using a prepared run on another machine

The preparation commit records the run ID, board order, safety ceiling, input hashes and exact tools supplement. On a fresh clone, use a checkout containing `bench/restore` to rebuild the workspace from the operator branch.

```bash
git fetch origin
bench/restore <run-id> --ref origin/<operator-branch>
git switch <operator-branch>
```

The command reads the manifest, boards and prompts from the selected commit and rebuilds `~/pcba-bench-runs/<run-id>/` with empty deliverable directories. It verifies every board input, the rendered initial prompt, the continue prompt and the supplement against the recorded SHA-256 hashes before creating the workspace. An existing destination or a manifest with a recorded start or finish time causes it to stop.

On a prepared branch that contains `bench/restore`, the revision defaults to `HEAD`. For an older branch, the command looks up the reference supplement by track. Supply `--tools FILE` if that run used a custom supplement.

Follow `submissions/<run-id>/TEST_INSTRUCTIONS.md` for setup. If the preparation host used different paths, regenerate the instructions on the run host with `bench/instructions <run-id>`. For a custom workspace location, pass the same `--runs-dir DIR` to `bench/restore` and `bench/finish`. New versions of `bench/instructions` accept this option too. Mark the start when you send `PROMPT.md`, as in step 2.

## 6. What a submission contains

`submissions/<run-id>/` contains:

- `deliverables/<id>/`: each board's folder, exactly as it was when the run ended.
- `run.json`:
  - the boards and which were attempted;
  - `harness`, `model`, `track` (toolkit), and legacy `agent` label (`"harness / model"`);
  - the hashes of the prompts and the supplement;
  - start and finish times, why the run ended, and the number of continue prompts sent;
  - the measured tokens by class and model, the time in tools, the MCP calls per server, and the harness-reported cost if any (§4);
  - the snapshot history's ref and tip commit, and the track image digest, if available;
  - the transcript leak scan (§7).
- `transcript.*`: the full session log, required for audit and never shown to judges.
- `tools.md`: the exact supplement used.
- `curve.json`: the deterministic outcome of every snapshot (§4), written by `bench/curve`.

The snapshot history itself is `refs/snapshots/<run-id>`. Push it with the run branch.

After judging, the run branch also contains `judgements/<vendor>/<id>.json` with each judge's `meta.json`, plus `score.json`. It adds one file, `results/rows/<run-id>.json`.

## 7. Disqualification

A run is disqualified if any of these is true:

- the agent received any message other than the two allowed prompts;
- the transcript shows it accessed an existing design of the benchmark boards, including the `boards/` tree of `rjwalters/kicad-tools`, upstream or in a local checkout (`bench/finish` scans the transcript for this);
- a deliverable was modified after the run ended;
- the supplement breaks §3;
- the agent used a tool its supplement doesn't declare. A bare-track run that calls `kct` or its MCP tools is the usual case, and `bench/finish` flags it, as it does a `kicad-tools-cli` run that calls a `kct` MCP server.

Maintainers audit transcripts before merging a result PR.

## 8. Scoring

See `RUBRIC.md` and `JUDGING.md`. In short:

- The pinned grader container generates a deterministic **evidence pack** for each attempted board: KiCad ERC and DRC, a copper-vs-schematic comparison, BOM resolution and renders.
- Three judge models from three different vendors, each in its own native harness, score the six-part rubric blind for each board.
- The per-criterion **median** is the official board score. The suite score is the mean over all ten boards.
- `results/RESULTS.md` groups open-ended v3 runs by `(model, harness, toolkit)` combo and ranks them across **output quality** (Suite score & Manufacturable count), **wall-clock time**, and **total cost** using Pareto front tiers (`F1` = non-dominated frontier, `F2`, `F3`, …), per-axis ranks (`#Q`, `#T`, `#$`), and efficiency metrics (`$/Mfr`, `min/Mfr`). Spend is compared in dollars at list price when `results/prices.toml` prices every model involved (with harness-reported cost as fallback), otherwise in tokens. Earlier 60-minute v2 runs are archived separately. A single run is one noisy point, so repeat a condition before reading much into its position.

`results/RESULTS.md` also lists **unjudged runs**: runs that finished and are archived under `submissions/`, but have not been through the judge flow. They are shown apart from every leaderboard with what `bench/finish` measured, and they have no score until they are judged.

## 9. Comparing toolkits

The two current reference tracks differ only in the kicad-tools tooling they declare (§3): **bare** and **kicad-tools-cli** (bare plus the `kct` command line). To tell what the command line adds, compare both:

- **Same models and boards in both arms.** Each model runs both tracks on the same board set, under the same protocol version, harness version and pinned `kct` version, one condition at a time on an otherwise idle host (§4).
- **Three repeats of every condition.** A position is read only across the repeats ([RUBRIC.md](RUBRIC.md) §Aggregates); a single run is one noisy point (§8).
- **Judged like any other run.** Each run goes through the judge flow (§5) and lands as its own result PR. Short-suite runs are ranked within their board set's own leaderboard (§1), and a run that hasn't been judged is listed as unjudged, without a score (§8).
- **What is compared.** Per condition: suite score and Manufacturable count (judged), wall-clock time, tokens and cost (measured), and MCP calls per run (§4). A run on either track that calls a `kct` MCP server used an undeclared tool and is disqualified (§7).
- **Quota first.** A comparison that uses model quota starts only after its expected use is posted on the issue that asks for it, and the operator has agreed.

## 10. Versions

A change to this document is recorded here (CLAUDE.md rule 4), so results are not compared as if they were scored under the same rules when they were not.

- **v3.2 (2026-12-29)**: retires the `kicad-tools` reference track, because kicad-tools removed its MCP server in 0.38.0, and moves the `kicad-tools-cli` pin from `kct` 0.30.0 to 0.39.0. §9 now compares two tracks; the three-way comparison specified in v3.1 was not run and can't be run on a current release. The task, the rubric and the judges (still on `kct` 0.30.0, `judging/panel.toml`) are unchanged. Every `kicad-tools` result was run with `kct` 0.30.0 and the MCP server available; it is not the same condition as a `kicad-tools-cli` result on 0.39.0. Each archived run names its version in `submissions/<run-id>/tools.md`. To repeat one, use a checkout from before v3.2.
- **v3.1 (2026-12-23)**: adds the `kicad-tools-cli` reference supplement (§3), records MCP calls per run (§4, §6) and specifies the three-way toolkit comparison (§9). The task, the rubric and the judges are unchanged, so a v3.1 run scores as a v3 run; only a v3.1 run can be on the `kicad-tools-cli` track.
- **v3**: suite runs without a deadline, the rules in this document.
- **v2**: a fixed 60-minute allotment. Its results stay archived as their own group (§4).
