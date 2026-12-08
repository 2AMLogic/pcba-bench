# Test instructions: `run--5885c185`

**Operator only.** Never show this file to the agent under test or to a judge. It names the condition.

| | |
|---|---|
| Harness | claude-code |
| Model | claude-sonnet-5-5 |
| Toolkit | **bare** (see the supplement in `PROMPT.md`) |
| Suite | abbreviated — 2 of 10 boards (`04-stm32-devboard`, `05-bldc-motor-controller`) |
| Time | **no deadline**; the agent declares the end. Safety ceiling 1 h |
| Operator branch | `trial/sonnet-bare-hard` |
| Judge branch | `judge/run--5885c185` (created by `bench/finish`; the only branch judges see) |
| Workspace | `/Users/rwalters/pcba-bench-trials/run--5885c185` |

## How this works

1. **Phase A, setup.** You or a setup agent prepare the environment. Ask any agent session to "follow Phase A of this file": it is mechanical and has verification commands.
2. **Phase B, the run.** Start a **fresh** harness session with the exact launch command below. Don't `/clear` the setup session: the isolation flags only take effect at launch, and the transcript has to begin with the test prompt.
3. **Phase C, submit.** Snapshot and commit when the run ends.

## Phase A: setup

```bash
cd ~/GitHub/pcba-bench && git fetch -q && git switch trial/sonnet-bare-hard && git pull -q
if [ ! -d /Users/rwalters/pcba-bench-trials/run--5885c185 ]; then bench/restore run--5885c185 --runs-dir /Users/rwalters/pcba-bench-trials; fi
mkdir -p /Users/rwalters/pcba-bench-trials/.run--5885c185
```

### A1. Toolkit: bare (hide kicad-tools)

kicad-tools may be installed on this host for other runs and for judges. For a bare run it must be unreachable, so shim it out:

```bash
mkdir -p /Users/rwalters/pcba-bench-trials/.run--5885c185/bin
printf '#!/bin/sh\necho "kct is not available in this run" >&2\nexit 127\n' > /Users/rwalters/pcba-bench-trials/.run--5885c185/bin/kct
chmod +x /Users/rwalters/pcba-bench-trials/.run--5885c185/bin/kct
PATH=/Users/rwalters/pcba-bench-trials/.run--5885c185/bin:$PATH kct --version      # must fail with 'not available'
```

`bench/finish` also flags any kicad-tools use in a bare transcript.

### A2. Harness: Claude Code, isolated

Only the declared tools may be visible. That means no claude.ai connectors, plugins, user skills, commands, hooks or user CLAUDE.md. The launch flags below enforce it. The MCP config lives outside the workspace:

```bash
cat > /Users/rwalters/pcba-bench-trials/.run--5885c185/mcp.json <<'JSON'
{"mcpServers": {}}
JSON
```

### A3. Pre-flight checks

```bash
ls /Users/rwalters/pcba-bench-trials/run--5885c185                       # boards/  deliverables/  PROMPT.md   (nothing else visible)
ls /Users/rwalters/pcba-bench-trials/run--5885c185/boards | wc -l        # 2
find /Users/rwalters/pcba-bench-trials/run--5885c185/deliverables -type f | wc -l   # 0
ls ~/.claude/CLAUDE.md ~/.codex/AGENTS.md 2>/dev/null   # global instruction files would leak in: move them aside for the run
```

- Run conditions **one at a time**. A running agent can read the filesystem, including sibling workspaces and this repo's other branches. `bench/finish` scans the transcript for any access to other runs, pcba-bench itself or kicad-tools `boards/`, and such a run is disqualified.
- For the strongest isolation, run under a dedicated macOS user account that holds only the workspace and the harness login.

## Phase B: the run

1. Open a terminal and launch a **fresh** session:

   ```bash
   cd /Users/rwalters/pcba-bench-trials/run--5885c185 && PATH=/Users/rwalters/pcba-bench-trials/.run--5885c185/bin:$PATH claude --model claude-sonnet-5-5 --dangerously-skip-permissions --strict-mcp-config --mcp-config /Users/rwalters/pcba-bench-trials/.run--5885c185/mcp.json --disable-slash-commands --setting-sources project
   ```

   In the new session, before sending the prompt, type `/mcp`: no servers may be listed.

2. Send the contents of `PROMPT.md` as the first message, verbatim, and **in the same moment** start the clock in a second terminal:

   ```bash
   ~/GitHub/pcba-bench/bench/finish run--5885c185 --runs-dir /Users/rwalters/pcba-bench-trials --mark-start
   ```

   It prints the safety ceiling. In that second terminal, start the snapshot timer and leave it running; it stops by itself when the run has been submitted:

   ```bash
   ~/GitHub/pcba-bench/bench/snapshot run--5885c185 --runs-dir /Users/rwalters/pcba-bench-trials
   ```

3. The run ends when the agent stops **and** `/Users/rwalters/pcba-bench-trials/run--5885c185/.done` exists. Whenever the agent stops and that file is missing, send the continue prompt below, verbatim. It is the only message you may send. Don't answer questions, approve anything, or give hints.

   ```text
   You stopped without declaring the run finished. If you are finished, run `date -u +%s > .done` and stop. Otherwise keep working on the boards in `boards/`, and keep every folder in `deliverables/` valid.
   ```

4. Run one condition at a time on this host and leave the host otherwise idle: wall-clock time is a reported result.
5. If the safety ceiling passes first, stop the agent (Ctrl-C or Esc) and submit with `--end-reason ceiling`.

Instead of steps 1–5 and Phase C, a driver can run the whole thing headless: `bench/drive-claude-code-native run--5885c185 --runs-dir /Users/rwalters/pcba-bench-trials --model claude-sonnet-5-5`.

## Phase C: submit

```bash
cd ~/GitHub/pcba-bench && git switch trial/sonnet-bare-hard
T=$(ls -t ~/.claude/projects/*run--5885c185*/*.jsonl | head -1)
bench/finish run--5885c185 --runs-dir /Users/rwalters/pcba-bench-trials --transcript "$T" --continues <number of continue prompts sent>
git push origin trial/sonnet-bare-hard judge/run--5885c185 refs/snapshots/run--5885c185
bench/curve run--5885c185        # optional now, needed before the result PR: grades the snapshots
```

`bench/finish` copies `deliverables/` and the transcript, measures time and tokens from the transcript, runs the leak scan and commits `Submission run--5885c185`, and creates `judge/run--5885c185` at the same commit. Give the judges **only** `judge/run--5885c185` (JUDGING.md, `prompts/judge-session.md`), never `trial/sonnet-bare-hard`.
