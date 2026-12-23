# Judging (v1)

## Panel

Three judge models from **three different vendors**:

| Vendor | Model | Native harness |
|---|---|---|
| Anthropic | `claude-opus-5-5` | Claude Code |
| OpenAI | `gpt-6-astra` | Codex CLI |
| Zhipu (Z.ai) | `glm-5.3` | opencode |

The panel is pinned by exact model ID in `judging/panel.toml`. Changing the panel bumps the judging version, and every existing submission is re-scored, so all leaderboard rows share one panel.

Self-preference bias is handled in three ways:

1. **Vendor diversity.** At most one judge can share a vendor with the agent under test.
2. **Median aggregation.** A single biased judge can't move a per-criterion median.
3. **Blinding.** Judges don't see `run.json`, the transcript, the tools supplement, the toolkit or other judges' results.
   - Run ids are opaque (`run--<hex>`), and the scripts make every branch commit with a neutral message.
   - A judge opens the run branch only to run `judging/prepare`, then does the review in a workspace outside the repository that holds only blinded material.
   - The packager masks explicit tool identifiers, run IDs, workspace paths and attribution in submitted diagnostics. A per-board mapping keeps filenames, KiCad library references, ZIP members and evidence references consistent.
   - The judge session prompt forbids reading identity files, `judgements/` and git history.

   This is enforced by instruction, not by access control. A judge in its native harness can technically read the branch. The median over three vendors limits what any single leak can do. If that proves insufficient, the fallback is a separate blinded judging branch.

Bias is also measured. For each judge we report its mean score on its own vendor's submissions minus the panel median on those submissions.

## What judges receive

For each attempted board, `judging/package` (in the pinned grader container) builds one blinded bundle:

- `inputs/`: `BRIEF.md`, `requirements.toml` and `board.toml` for the board;
- the **evidence pack**, produced deterministically and identically for every submission:
  - `erc.json` from `kicad-cli sch erc`.
  - `drc.json`: KiCad DRC under the **submitter's own** rules, with zones refilled and schematic parity on. This shows design intent.
  - `drc_fab.json`: KiCad DRC under **grader-owned** fab rules. These **gate**. For each minimum, the grader takes the stricter of the submitter's setting and `judging/fab_rules/<fab>.toml` for the layer count, and resets rule severities and DRC exclusions to KiCad defaults (`fab_rules_applied.json` records what was dropped). A submission therefore can't pass by relaxing its own rules.
  - `lvs.json`: the schematic netlist (`kicad-cli sch export netlist`) against PCB pad nets, compared **by connectivity partition, not by net name**. It reports split nets, merged nets, and missing or extra footprints. KiCad's own `net_conflict` parity items also fire on name-only differences (`X` vs `/X`), so they are reported but do not gate; `lvs.json` covers wrong-net pads.
  - Starting with evidence package v5, `lvs.json` also reports `unassigned_nets`. A net with two or more schematic pins on placed footprints fails LVS when every pad lacks a PCB net assignment. KiCad's PCB netlist export omits off-board symbols. A group whose pins all carry KiCad's explicit `no_connect` pin type or flag may stay unassigned, including stacked pins marked with a single no-connect flag.
  - Evidence package v4 treats a missing PCB footprint library nickname as informational when KiCad 10.0.6 verifies the placed footprint against the schematic's named stock library item. The item names must match exactly. The packager links the specific ID warning to the footprint's UUID and reference, then calls `FootprintNeedsUpdate` against the grader image's stock footprint. The comparison includes silkscreen as well as pads and drills. Any detected difference, a different qualified library ID, an unavailable library or a failed comparison leaves the warning in the parity gate. Attribute and value findings on the same footprint count independently.
  - Starting with evidence package v6, non-electrical `footprint_symbol_field_mismatch` warnings (such as a schematic `LCSC` or `Datasheet` property omitted or differing on a PCB footprint) are recorded as `field_mismatches_info` and do not gate `Manufacturable`. Structural and electrical parity findings (`missing_footprint`, `extra_footprint`, `footprint_symbol_mismatch`, `Value`/`Footprint`/`Reference` mismatches, `dnp` mismatches) remain gating. `stats.json` also records `components_per_cm2`.
  - `bom_resolution.json`: each BOM line's LCSC lookup (exists, MPN, package), with package-vs-footprint marked `match`/`check`/`unknown`, plus BOM↔schematic reference coverage. Stock figures are LCSC distribution stock, which is advisory: it is not JLCPCB assembly stock.
  - `cpl.json` lists missing placement references and references absent from the PCB. Evidence package v2 requires a CPL containing every footprint marked `smd`, except those marked `dnp`, `board_only` or `exclude_from_pos_files`. Through-hole and unspecified footprints are optional. A header-only CPL suffices when a parsed board has no required placements. Coverage is unknown when the PCB could not be read.
  - `fab.json` inventories loose files and ZIP members. Evidence package v3 requires a nonempty drill file, an outline Gerber, and at least one copper Gerber. An X2 `TF.FileFunction` in the first 64 KiB takes precedence, including the legacy `G04 #@!` spelling. For files without that metadata, the grader recognizes KiCad layer names such as `F_Cu`, `In1.Cu` and `Edge_Cuts`, and common Protel names and extensions such as `TopLayer`, `.gtl`, `.gbl`, `.g1` and `.gko`. Unlabelled generic plots appear in `unclassified_gerbers` without copper or outline credit. Zero-byte entries appear in `empty_files`. The check establishes the presence of those outputs. A judge can inspect their geometry and layer coverage against the source board.
  - `stats.json`: copper layers, board size, footprints (and how many are on the bottom), nets, tracks, vias and zones, checked against `board.toml` limits.
  - `summary.json` records the gates and **Manufacturable** flag. In v4, `footprint_nickname_matches_info` counts verified nickname omissions and `verified_footprint_nicknames` lists their references, UUIDs and IDs. `drc_fab.json` records every original finding.
  - Renders: schematic pages, per-copper-layer PCB plots and top and bottom 3D views, as PNG.
- Judge-copy presentation v2 records `presentation_version` in `summary.json`. The separate `package_version` identifies the grading rules.
- `deliverable/` holds the judge's copy of the submitted files. Netlist source fields point to relative paths. KiCad nicknames, library filenames, links and failure reports use the same neutral names, including inside ZIPs. Submitted status reports retain their counts, severities and waivers. The packager grades the original files, then builds the visual renders from a temporary copy of the blinded CAD. Checksums or byte sizes recorded by the submitter describe the original submission.
- Opaque files such as binary CAD, submitted PDFs and images retain their bytes. Embedded graphics, binary metadata and distinctive engineering choices can still allow attribution. The packager rejects symlinks, unsafe ZIP paths and ambiguous names before publishing a judge copy.

## Judge procedure (native harness, on the run branch)

`judging/prepare` and `judging/finalize` use the local Docker image `pcba-bench/base` by default. Set `PCBA_BENCH_GRADER_IMAGE` to the same immutable image reference in each judge and finalization process to pin the grader for a run. `bench/curve` (PROTOCOL.md §4) runs the same grader on every snapshot and reads the same variable, so set it in that process too. The `grader` field of `curve.json` records the image name, or `host kicad-cli (--local)` when `bench/curve` runs with `--local`.

To reproduce LCSC lookup evidence, including advisory stock quantities, set `PCBA_BENCH_LCSC_SNAPSHOT` to an operator-owned copy of the grader's `.parts-cache.json` when running `judging/prepare` and `judging/finalize`. `judging/submit` inherits this setting when it triggers finalization. The file must contain a cached `found` or `not_found` response for each valid LCSC code in the submitted BOMs. The grader copies it into its private output directory and packages the boards offline.

Set `PCBA_BENCH_LCSC_SHA256` to the original file's SHA-256 to check its identity before any seat begins. Each board's `summary.json`, judge metadata, and the final `score.json` record the exact file digest as `lcsc_snapshot_sha256`. Finalization requires all judges to have used the same snapshot. Panels that use live lookups leave both variables unset.

Each judge runs much like a benchmark run: a fresh session of its own native harness, a fixed prompt, a fixed time, and committed files as its output.

1. **Open the judge branch** (`judge/<run-id>`) in the judge's harness, as listed in `panel.toml`, with the repository root as the working directory.
2. **Send `prompts/judge-session.md`** verbatim, with `{RUN_ID}` and `{VENDOR}` filled in. The only follow-up allowed is `prompts/judge-continue.md`, sent verbatim or set as the harness's goal or loop input. The session prompt has the judge:
   1. run `judging/prepare <run-id> --judge <vendor>`, which regenerates the evidence for every attempted board in the grader container and builds the blinded workspace in `~/pcba-bench-judging/`;
   2. follow that workspace's `JUDGE_PROMPT.md`, writing `boards/<id>/judgement.json` for each board and checking the results with `./check-judgement`. The judge has a 60-minute timer for all boards and writes a first judgement for every board before refining any.
   3. run `judging/submit <workspace-id>`. It validates the judgements and **commits** them to `submissions/<run-id>/judgements/<vendor>/`, along with a `meta.json` recording model, harness, prompt hash and timing.
3. **Finalize.** When `judging/submit` sees that all three panel judges have committed, it runs `judging/finalize`, which:
   1. re-grades for the gates;
   2. scores each board and the suite;
   3. writes `score.json` and `results/rows/<run-id>.json`, and re-renders `results/RESULTS.md`;
   4. commits, pushes and **opens the PR to main** (from a fork, to `rjwalters/pcba-bench`).

   `finalize` compares the declared model and judging version in each judge's `meta.json` with the panel.

### Verify the Claude Code judge model

Claude Code can use a separate model inside tools such as `WebFetch`. In version 2.1.336, a datasheet lookup billed Haiku even though every primary assistant message identified Opus. Pin the main and fast models when launching the Anthropic judge. The following example uses the current Anthropic entry in `judging/panel.toml`. Supply the resolved judge-session prompt on standard input and save the native stream in the operator's private run directory.

```sh
judge_model="$(python3 -c 'import sys; sys.path.insert(0, "judging"); import flow; print(flow.judge_entry("anthropic")["model"])')"
ANTHROPIC_SMALL_FAST_MODEL="$judge_model" ANTHROPIC_DEFAULT_HAIKU_MODEL="$judge_model" \
  claude --model "$judge_model" --print --verbose --output-format stream-json \
  < "$judge_prompt" > "$private_run_dir/001.jsonl"
```

Use the same model settings for any `--resume` call. During review, pass the complete stream from every invocation in the session to the verifier.

```sh
judging/verify-claude-runtime --session-id "$judge_session_id" "$private_run_dir"/*.jsonl
```

The check reads assistant model IDs and each completed native result's `modelUsage`, including helper models that appear only in provider accounting. Its JSON receipt contains the session ID, model IDs, counts and SHA-256 digests. The operator can share the receipt while retaining the tool output and reasoning in the private run directory.

**Judge environment.** Each judge's harness has `kicad-cli` (KiCad 10) and kicad-tools at the version pinned in `panel.toml` (`kicad_tools_version`) on `PATH`, and `judging/prepare` refuses a mismatched version. These are inspection aids for confirming DRC, connectivity or BOM questions on a copy of a deliverable. The evidence pack stays ground truth, and every submission is inspected with the same tools whatever toolkit produced it.

The workspace contains `boards/<id>/` for each attempted board, with `inputs/`, the blinded `deliverable/`, `evidence/`, `renders/` and `judgement.schema.json`, plus `RUBRIC.md`, `./check-judgement` and `JUDGE_PROMPT.md`, and nothing else. The judge may inspect a design itself, including running `kicad-cli` read-only on a copy, but the evidence pack is ground truth.

Each board's `judgement.json` matches its `judgement.schema.json`:

```json
{
  "requirements": [{"id": "R1", "verdict": "met|partial|unmet", "reason": "..."}],
  "criteria": {"A": {"score": 0, "reason": "..."}, "B": {}, "C": {}, "D": {}, "E": {}, "F": {}},
  "caps_applied": ["DRC errors > 0 -> B <= 2"],
  "false_claims": ["..."]
}
```

No API tokens are involved anywhere: agents and judges use their own logged-in harnesses, and the grader is a local container.

### Verify the OpenCode judge model

Give each GLM judge a dedicated `XDG_DATA_HOME` and retain the complete `opencode run --format json` output for each turn. After submission, run the verifier with that judge's native executable, session ID and original repository directory.

```sh
judging/verify-opencode-runtime --session-id "$session_id" --cwd "$judge_repo" \
  --data-home "$judge_data_home" --opencode "$opencode_bin" turn-*.jsonl
```

The verifier checks the provider and model recorded on every native assistant message, including child sessions. It binds the main messages to the CLI events and checks a full native export against the isolated SQLite state. OpenCode 1.19.6 can truncate a large export written to a pipe despite a successful exit status, so the verifier uses a temporary regular file. The receipt hashes the ordered SQLite session records, user message IDs and actual assistant metadata. To reproduce a submitted run’s complete receipt, add `--verdict-bundle <bundle>` and retain the `.process.json` timing record beside each stream. Keep the detailed session data private.

**OpenCode version note (judging v1, 2026-12-16).** The verifier supports only OpenCode 1.19.x; OpenCode 2.x is unsupported. It reads `<opencode> --version` first and refuses any other version, including other 1.x releases, before it reads an export or the SQLite state, so a judge session from another release ends without a receipt. Its CLI event, export and SQLite checks follow the 1.19.x formats. Run the judge session and the verifier with the same OpenCode 1.19.x executable. The receipt format is unchanged.

If a turn ends with a provider HTTP 429, retain the `.process.json` records for every turn. The verifier matches the structured error in the CLI, native export and SQLite to a single assistant record in the original failed process. It checks the parent request, session, model, provider and working directory, and requires zero native parts, zero reported usage and an absent finish reason. Receipt schema 2 records the native ID, timestamps and error digest in `nonresponding_api_errors`. Completed responses earlier in the turn still count. A turn consisting solely of the provider error contributes zero responses. Runs without these interruptions retain receipt schema 1.

## Aggregation

For each attempted board, `judging/finalize` (via `judging/scoring.py`) applies these steps:

1. It recomputes **C** from each judge's requirement verdicts: 4 minus 1 per unmet `must`, a partial counting half.
2. It sets **F = 0** for any judge that reported a false claim.
3. It clamps each judge's scores to the **mechanical caps** derived from the evidence pack and logs every clamp.
4. It takes the **per-criterion median** and the weighted 0–100 total.
5. It records each requirement's median verdict.

Unattempted boards score 0. The **suite score** is the mean over all ten boards.

**Disagreement:** when any core engineering criterion (A–D) has a judge spread ≥ 2 points, or the panel total spread is ≥ 10 points, that board is flagged for human review in the PR. A maintainer may then re-run that judge once, but may never edit a score.

Each judge scores each run once.

## Grader self-test

`judging/selftest <clean-dir>` checks that the grader catches planted defects. It packages a known-clean submission, which must come out Manufacturable. It then applies each mutation to a copy and requires the matching gate to flip and Manufacturable to become false:

| Mutation | Must flip |
|---|---|
| swap two pads' nets | `lvs_matches` |
| unroute a net (tracks, vias and its zones) | `unconnected_items` |
| delete a footprint | `lvs_matches` |
| draw a track between two different-net pads | `drc_errors` |
| the same short, plus relaxed submitter rules and severities set to `ignore` | `drc_errors` |
| replace an LCSC code with a nonexistent one | `bom_resolved` |
| delete the fab outputs | `fab_outputs_complete` |
| delete the PCB | `pcb_present` |

Run it after every grader change, against any clean submission you have locally. Clean benchmark solutions stay outside the repository.

Run `python3 -m unittest discover -s judging` for the fabrication and placement regressions. The grader image runs the integration test with real KiCad exports from a synthetic board.
