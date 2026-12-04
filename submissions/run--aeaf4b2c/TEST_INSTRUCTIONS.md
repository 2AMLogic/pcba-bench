# Test instructions: `run--aeaf4b2c`

**Operator only.** Never show this file to the agent under test or to a judge. It names the condition.

| | |
|---|---|
| Agent / model | codex-cli / gpt-6.1-sol |
| Harness | codex-cli |
| Toolkit | **kicad-tools** (`prompts/tools/kicad-tools.md`) |
| Time | **60 minutes**, whole suite |
| Operator branch | `test-sol-kct-030` |
| Judge branch | `judge/run--aeaf4b2c` (created by `bench/finish`; the only branch judges see) |
| Workspace | `~/pcba-bench-runs/run--aeaf4b2c` |

## How this works

1. **Phase A, setup.** You or a setup agent prepare the environment. Ask any agent session to "follow Phase A of this file": it is mechanical and has verification commands.
2. **Phase B, the run.** Start a **fresh** harness session with the exact launch command below. Don't `/clear` the setup session: the isolation flags only take effect at launch, and the transcript has to begin with the test prompt.
3. **Phase C, submit.** Snapshot and commit at the deadline.

## Phase A: setup

```bash
cd ~/GitHub/pcba-bench && git fetch -q && git switch test-sol-kct-030 && git pull -q
mkdir -p ~/pcba-bench-runs/.run--aeaf4b2c
```

### A1. Toolkit: kicad-tools 0.30.0

```bash
uv venv --allow-existing ~/pcba-bench-runs/.run--aeaf4b2c/kct
uv pip install --python ~/pcba-bench-runs/.run--aeaf4b2c/kct 'kicad-tools[mcp,native]==0.30.0'
source ~/pcba-bench-runs/.run--aeaf4b2c/kct/bin/activate
kct build-native
kct --version             # must print: kicad-tools 0.30.0
kct build-native --check   # must print: C++ backend: available
```

### A2. Harness: Codex CLI, isolated

A clean `CODEX_HOME` holds only your login and this run's config. Your other MCP servers (computer-use, node_repl, metta-pr-similarity), skills and AGENTS.md are left out:

```bash
mkdir -p ~/pcba-bench-runs/.run--aeaf4b2c/codex-home && cp ~/.codex/auth.json ~/pcba-bench-runs/.run--aeaf4b2c/codex-home/ && chmod 600 ~/pcba-bench-runs/.run--aeaf4b2c/codex-home/auth.json
cat > ~/pcba-bench-runs/.run--aeaf4b2c/codex-home/config.toml <<'TOML'
model = "gpt-6.1-sol"
TOML
PATH=~/pcba-bench-runs/.run--aeaf4b2c/kct/bin:$PATH CODEX_HOME=~/pcba-bench-runs/.run--aeaf4b2c/codex-home kct mcp setup --client codex
CODEX_HOME=~/pcba-bench-runs/.run--aeaf4b2c/codex-home codex mcp list   # only kct
```

### A3. Pre-flight checks

```bash
ls ~/pcba-bench-runs/run--aeaf4b2c                       # boards/  deliverables/  PROMPT.md   (nothing else visible)
ls ~/pcba-bench-runs/run--aeaf4b2c/boards | wc -l        # 10
find ~/pcba-bench-runs/run--aeaf4b2c/deliverables -type f | wc -l   # 0
ls ~/.claude/CLAUDE.md ~/.codex/AGENTS.md 2>/dev/null   # global instruction files would leak in: move them aside for the run
```

- Run conditions **one at a time**. A running agent can read the filesystem, including sibling workspaces and this repo's other branches. `bench/finish` scans the transcript for any access to other runs, pcba-bench itself or kicad-tools `boards/`, and such a run is disqualified.
- For the strongest isolation, run under a dedicated macOS user account that holds only the workspace and the harness login.

## Phase B: the run

1. Open a terminal and launch a **fresh** session:

   ```bash
   cd ~/pcba-bench-runs/run--aeaf4b2c && PATH=~/pcba-bench-runs/.run--aeaf4b2c/kct/bin:$PATH CODEX_HOME=~/pcba-bench-runs/.run--aeaf4b2c/codex-home codex -m gpt-6.1-sol --dangerously-bypass-approvals-and-sandbox
   ```

   In the new session, before sending the prompt, type `/mcp`: only `kct` may be listed.

2. Send the contents of `PROMPT.md` as the first message, verbatim, and **in the same moment** start the clock in a second terminal:

   ```bash
   ~/GitHub/pcba-bench/bench/finish run--aeaf4b2c --mark-start
   ```

   It prints the deadline.
3. Until the deadline, the only message you may send is the continue prompt below. Send it whenever the agent stops early, with `{REMAINING}` filled in. Don't answer questions, approve anything, or give hints.

   ```text
   Time remaining: about {REMAINING} minutes (check your timer: `.timer-start`). Keep working on the boards in `boards/`: improve the ones you have started, or deliver more of them, whichever you judge will raise the run's score most. Keep every folder in `deliverables/` valid. Continue until time runs out.
   ```

4. **At the deadline, stop the agent** (Ctrl-C or Esc) and exit the session.

## Phase C: submit

```bash
cd ~/GitHub/pcba-bench && git switch test-sol-kct-030
T=$(ls -t ~/pcba-bench-runs/.run--aeaf4b2c/codex-home/sessions/*/*/*/*.jsonl | head -1)
bench/finish run--aeaf4b2c --transcript "$T" --continues <number of continue prompts sent>
git push origin test-sol-kct-030 judge/run--aeaf4b2c
```

`bench/finish` copies `deliverables/` and the transcript, runs the leak scan and commits `Submission run--aeaf4b2c`, and creates `judge/run--aeaf4b2c` at the same commit. Give the judges **only** `judge/run--aeaf4b2c` (JUDGING.md, `prompts/judge-session.md`), never `test-sol-kct-030`.
