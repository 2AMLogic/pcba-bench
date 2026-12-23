# pcba-bench

**How well, how fast, and at what cost can an AI model and harness design ten manufacturable printed-circuit-board assemblies from written briefs, unattended?**

pcba-bench has ten boards, ranging from a single LED to a BLDC motor controller, an SDRAM tester and a USB-C PD supply. Each is a short customer brief plus numbered requirements. A **run** is one agent session with all ten briefs and a declared set of tools. There is no deadline: the agent decides which boards to attempt, in what order, and when it is finished, and the run's time and token use are measured and reported next to its score. For each board it attempts, it must deliver:

- a KiCad 10 schematic and PCB;
- Gerbers and drill files;
- a BOM with orderable JLCPCB/LCSC parts, and a CPL;
- a `DECISIONS.md`.

**Scoring.**

- Each attempted board is scored 0–100 on a six-part rubric by **three judge models from three different vendors**: Claude Opus 5.5, GPT-6 Astra and GLM-5.3. Each runs in its own native harness and works blind from a deterministic evidence pack (KiCad ERC/DRC, copper-vs-schematic comparison, BOM resolution, renders). The per-criterion median is the official board score.
- Unattempted boards score 0. The **suite score** is the mean over all ten boards.
- A separate **Manufacturable** count records how many boards would pass fab with no further work.

Each run is a **model + harness + toolkit** combo, and any combos can be compared. For example, a bare harness with only `kicad-cli` (say, `claude-opus-5-5` in `claude-code`) can go up against another model and harness with a declared toolkit (say, `gpt-6.1-sol` in `codex-cli` + `kicad-tools`). The open-ended leaderboard keys every combo by model, harness and toolkit, and ranks combos across **output quality**, **wall-clock time**, and **total cost** using Pareto front tiers (`F1`, `F2`, …), per-axis ranks (`#Q`, `#T`, `#$`), and efficiency metrics (`$/Mfr`, `min/Mfr`).

## Boards

| id | board | max layers | requirements | difficulty hint |
|---|---|---|---|---|
| 00 | Simple LED indicator | 2 | 10 | low |
| 01 | Voltage divider | 2 | 10 | low |
| 02 | Charlieplexed 3x3 LED grid | 2 | 13 | medium |
| 03 | USB joystick controller | 4 | 15 | high |
| 04 | STM32F103 development board | 2 | 12 | medium |
| 05 | Sensored BLDC motor controller | 4 | 13 | high |
| 06 | Four-channel LVDS link test coupon | 4 | 11 | low |
| 07 | SDRAM length-matched bus test vehicle | 6 | 14 | high |
| 08 | Four-channel precision acquisition | 4 | 12 | medium |
| 09 | USB-C PD 5 V power supply | 4 | 14 | medium |

The boards are not a ladder. The hints come from each board's `board.toml`; measured difficulty will replace them.

## How a run works

Agents and judges use their own logged-in native harnesses, and the grader is a local container. Details are in [PROTOCOL.md](PROTOCOL.md) and [JUDGING.md](JUDGING.md).

1. **Prepare.** `bench/start` creates an operator branch and a workspace outside the repo with the ten briefs (pass `--first N` for an abbreviated run limited to the first `N` boards, ranked in its own per-subset leaderboard). On a fresh clone, `bench/restore <run-id> --ref origin/<operator-branch>` recreates a prepared workspace and checks its contents against the hashes recorded on that branch. Switch to the operator branch before running the evaluation.
2. **Run.** Open the agent's harness in that workspace and send `PROMPT.md`. That's the [initial prompt](prompts/initial.md) plus your tools supplement. If the agent stops early, send only the [continue prompt](prompts/continue.md), or set it as the agent's goal or loop input. The run ends when the agent declares it finished.
3. **Submit.** `bench/finish` snapshots the deliverables and transcript, measures the run's time and tokens from the transcript, commits them to the operator branch and creates `judge/<run-id>` at that commit. `bench/curve` grades the snapshots taken during the run, which shows how many boards were manufacturable at each point in time.
4. **Judge.** Open `judge/<run-id>` in each judge's harness (Claude Code, Codex CLI, opencode) and send the [judge session prompt](prompts/judge-session.md). Each judge commits its judgements. The last one to finish scores the run, adds its row to [results/RESULTS.md](results/RESULTS.md), and **opens the PR** to main.

## Archived v2 baseline (60-minute limit)

The initial eight runs (four models × two toolkits) were executed under protocol v2 with a fixed 60-minute deadline and are archived separately in [results/RESULTS.md](results/RESULTS.md). New runs use open-ended protocol v3 with no deadline ([PROTOCOL.md](PROTOCOL.md) §4). Unjudged runs are listed separately at the end of the results, without a score.

| Model | Harness | bare (v2, 60m) | kicad-tools (v2, 60m) |
|---|---|---|---|
| `gpt-6.1-sol` | `codex-cli` | 91.1 (9/10 Mfr) | 67.0 (0/10 Mfr) |
| `gpt-6-astra` | `codex-cli` | 88.3 (8/10 Mfr) | 68.4 (0/10 Mfr) |
| `claude-opus-5-5` | `claude-code` | 80.8 (6/10 Mfr) | 57.6 (0/10 Mfr) |
| `claude-fable-5-1` | `claude-code` | 43.6 (3/10 Mfr) | 36.9 (0/10 Mfr) |

- **bare:** the agent with `kicad-cli`, Python and the web ([prompts/tools/bare.md](prompts/tools/bare.md)).
- **kicad-tools:** bare plus the `kct` CLI and MCP server for every harness. Harness skills stay outside the scored workspace. [Tools supplement](prompts/tools/kicad-tools.md)
- **kicad-tools-cli** (protocol v3.1): bare plus the `kct` command line, without the MCP server. It exists to show what the MCP server adds ([PROTOCOL.md](PROTOCOL.md) §9). [Tools supplement](prompts/tools/kicad-tools-cli.md)

Judges: Claude Opus 5.5 (Claude Code), GPT-6 Astra (Codex CLI) and GLM-5.3 (opencode). Each has `kicad-cli` and kicad-tools for inspection.

## Status

**Protocol v3 (open-ended benchmark).** The end-to-end harness, grader, three-vendor judge flow, transcript usage measurement, snapshot curves, and multi-axis Pareto leaderboard are implemented and tested:

- the ten board briefs, requirements and constraints (`boards/`);
- the run scripts (`bench/start`, `bench/restore`, `bench/snapshot`, `bench/finish`, `bench/curve`, `bench/usage.py`);
- the grader (`judging/package`) and its mutation self-test (`judging/selftest`, 8/8 planted defects caught);
- the three-vendor judge flow (`judging/prepare`, `judging/submit`, `judging/finalize`);
- the multi-axis Pareto combo leaderboard (`results/render`, `results/RESULTS.md`);
- the reference containers (`container/`, KiCad 10.0.6 pinned);
- optional headless drivers for Claude Code (`bench/drive-claude-code`, `bench/drive-claude-code-native`);
- the command-line-only `kicad-tools-cli` track and a per-run MCP call count in `run.json`, to measure what the `kct` MCP server adds ([PROTOCOL.md](PROTOCOL.md) §9).

Eight fixed-time (v2) baseline runs are scored and archived in [results/RESULTS.md](results/RESULTS.md); open-ended (v3) runs appear in the primary leaderboard as they are scored.

## Provenance

The boards come from the demo fleet of [kicad-tools](https://github.com/2AMLogic/kicad-tools). Their reference implementations are public in that repo, so runs must not access it (PROTOCOL.md §7). The briefs describe function only, so they don't reveal those implementations.

pcba-bench is one of the benchmarks covered by the shared benchmark rules kept in the private `2AMLogic/2am` repository (`docs/benchmark-rules.md`). That repository does not open for outside readers.

## License

MIT
