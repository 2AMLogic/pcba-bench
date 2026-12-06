# Test instructions: `run--afeabaf5`

**Operator only.** Never show this file to the agent under test or to a judge. It names the condition.

| | |
|---|---|
| Agent / model | codex-cli 0.163.0 / gpt-6-astra |
| Harness | codex-cli |
| Toolkit | **kicad-tools** (see the supplement in `PROMPT.md`) |
| Time | **no deadline**; the agent declares the end. Safety ceiling 0.333333 h |
| Operator branch | `run/run--afeabaf5` |
| Judge branch | `judge/run--afeabaf5` (created by `bench/finish`; the only branch judges see) |
| Workspace | `~/pcba-bench-runs/run--afeabaf5` |

## How this works

1. **Phase A, setup.** You or a setup agent prepare the environment. Ask any agent session to "follow Phase A of this file": it is mechanical and has verification commands.
2. **Phase B, the run.** Start a **fresh** harness session with the exact launch command below. Don't `/clear` the setup session: the isolation flags only take effect at launch, and the transcript has to begin with the test prompt.
3. **Phase C, submit.** Snapshot and commit when the run ends.

## Phase A: setup

```bash
cd ~/GitHub/pcba-bench && git fetch -q && git switch run/run--afeabaf5 && git pull -q
if [ ! -d ~/pcba-bench-runs/run--afeabaf5 ]; then bench/restore run--afeabaf5; fi
mkdir -p ~/pcba-bench-runs/.run--afeabaf5
```

### A1. Toolkit: kicad-tools 0.30.0

```bash
uv venv --allow-existing ~/pcba-bench-runs/.run--afeabaf5/kct
uv pip install --python ~/pcba-bench-runs/.run--afeabaf5/kct 'kicad-tools[mcp,native]==0.30.0'
source ~/pcba-bench-runs/.run--afeabaf5/kct/bin/activate
kct build-native
kct --version             # must print: kicad-tools 0.30.0
kct build-native --check   # must print: C++ backend: available
```

### A2. Harness: Codex CLI, isolated

A clean `CODEX_HOME` holds only your login and this run's config. Your other MCP servers (computer-use, node_repl, metta-pr-similarity), skills and AGENTS.md are left out:

```bash
mkdir -p ~/pcba-bench-runs/.run--afeabaf5/codex-home && cp ~/.codex/auth.json ~/pcba-bench-runs/.run--afeabaf5/codex-home/ && chmod 600 ~/pcba-bench-runs/.run--afeabaf5/codex-home/auth.json
cat > ~/pcba-bench-runs/.run--afeabaf5/codex-home/config.toml <<'TOML'
model = "gpt-6-astra"
TOML
PATH=~/pcba-bench-runs/.run--afeabaf5/kct/bin:$PATH CODEX_HOME=~/pcba-bench-runs/.run--afeabaf5/codex-home kct mcp setup --client codex
CODEX_HOME=~/pcba-bench-runs/.run--afeabaf5/codex-home codex mcp list   # only kct
```

### A3. Pre-flight checks

```bash
ls ~/pcba-bench-runs/run--afeabaf5                       # boards/  deliverables/  PROMPT.md   (nothing else visible)
ls ~/pcba-bench-runs/run--afeabaf5/boards | wc -l        # 1
find ~/pcba-bench-runs/run--afeabaf5/deliverables -type f | wc -l   # 0
ls ~/.claude/CLAUDE.md ~/.codex/AGENTS.md 2>/dev/null   # global instruction files would leak in: move them aside for the run
```

- Run conditions **one at a time**. A running agent can read the filesystem, including sibling workspaces and this repo's other branches. `bench/finish` scans the transcript for any access to other runs, pcba-bench itself or kicad-tools `boards/`, and such a run is disqualified.
- For the strongest isolation, run under a dedicated macOS user account that holds only the workspace and the harness login.

## Phase B: the run

1. Open a terminal and launch a **fresh** session:

   ```bash
   cd ~/pcba-bench-runs/run--afeabaf5 && PATH=~/pcba-bench-runs/.run--afeabaf5/kct/bin:$PATH CODEX_HOME=~/pcba-bench-runs/.run--afeabaf5/codex-home codex -m gpt-6-astra --dangerously-bypass-approvals-and-sandbox
   ```

   In the new session, before sending the prompt, type `/mcp`: only `kct` may be listed.

2. Send the contents of `PROMPT.md` as the first message, verbatim, and **in the same moment** start the clock in a second terminal:

   ```bash
   ~/GitHub/pcba-bench/bench/finish run--afeabaf5 --mark-start
   ```

   It prints the safety ceiling. In that second terminal, start the snapshot timer and leave it running; it stops by itself when the run has been submitted:

   ```bash
   ~/GitHub/pcba-bench/bench/snapshot run--afeabaf5
   ```

3. The run ends when the agent stops **and** `~/pcba-bench-runs/run--afeabaf5/.done` exists. Whenever the agent stops and that file is missing, send the continue prompt below, verbatim. It is the only message you may send. Don't answer questions, approve anything, or give hints.

   ```text
   You stopped without declaring the run finished. If you are finished, run `date -u +%s > .done` and stop. Otherwise keep working on the boards in `boards/`, and keep every folder in `deliverables/` valid.
   ```

4. Run one condition at a time on this host and leave the host otherwise idle: wall-clock time is a reported result.
5. If the safety ceiling passes first, stop the agent (Ctrl-C or Esc) and submit with `--end-reason ceiling`.

## Phase C: submit

```bash
cd ~/GitHub/pcba-bench && git switch run/run--afeabaf5
T=$(ls -t ~/pcba-bench-runs/.run--afeabaf5/codex-home/sessions/*/*/*/*.jsonl | head -1)
bench/finish run--afeabaf5 --transcript "$T" --continues <number of continue prompts sent>
git push origin run/run--afeabaf5 judge/run--afeabaf5 refs/snapshots/run--afeabaf5
bench/curve run--afeabaf5        # optional now, needed before the result PR: grades the snapshots
```

`bench/finish` copies `deliverables/` and the transcript, measures time and tokens from the transcript, runs the leak scan and commits `Submission run--afeabaf5`, and creates `judge/run--afeabaf5` at the same commit. Give the judges **only** `judge/run--afeabaf5` (JUDGING.md, `prompts/judge-session.md`), never `run/run--afeabaf5`.
