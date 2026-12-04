# Test instructions: `run--29a48d47`

**Operator only.** Never show this file to the agent under test or to a judge. It names the condition.

| | |
|---|---|
| Agent / model | Codex subagent / gpt-6.2-astra |
| Harness | other |
| Toolkit | **bare** (see the supplement in `PROMPT.md`) |
| Time | **15 minutes**, whole suite |
| Operator branch | `run/run--29a48d47` |
| Judge branch | `judge/run--29a48d47` (created by `bench/finish`; the only branch judges see) |
| Workspace | `/Users/rwalters/pcba-bench-experiments/20261204T042511Z-openai-subagents/workspaces/run--29a48d47` |

## How this works

1. **Phase A, setup.** You or a setup agent prepare the environment. Ask any agent session to "follow Phase A of this file": it is mechanical and has verification commands.
2. **Phase B, the run.** Start a **fresh** harness session with the exact launch command below. Don't `/clear` the setup session: the isolation flags only take effect at launch, and the transcript has to begin with the test prompt.
3. **Phase C, submit.** Snapshot and commit at the deadline.

## Phase A: setup

```bash
cd ~/GitHub/pcba-bench && git fetch -q && git switch run/run--29a48d47 && git pull -q
if [ ! -d /Users/rwalters/pcba-bench-experiments/20261204T042511Z-openai-subagents/workspaces/run--29a48d47 ]; then bench/restore run--29a48d47 --runs-dir /Users/rwalters/pcba-bench-experiments/20261204T042511Z-openai-subagents/workspaces; fi
mkdir -p /Users/rwalters/pcba-bench-experiments/20261204T042511Z-openai-subagents/workspaces/.run--29a48d47
```

### A1. Toolkit: bare (hide kicad-tools)

kicad-tools may be installed on this host for other runs and for judges. For a bare run it must be unreachable, so shim it out:

```bash
mkdir -p /Users/rwalters/pcba-bench-experiments/20261204T042511Z-openai-subagents/workspaces/.run--29a48d47/bin
printf '#!/bin/sh\necho "kct is not available in this run" >&2\nexit 127\n' > /Users/rwalters/pcba-bench-experiments/20261204T042511Z-openai-subagents/workspaces/.run--29a48d47/bin/kct
chmod +x /Users/rwalters/pcba-bench-experiments/20261204T042511Z-openai-subagents/workspaces/.run--29a48d47/bin/kct
PATH=/Users/rwalters/pcba-bench-experiments/20261204T042511Z-openai-subagents/workspaces/.run--29a48d47/bin:$PATH kct --version      # must fail with 'not available'
```

`bench/finish` also flags any kicad-tools use in a bare transcript.

### A3. Pre-flight checks

```bash
ls /Users/rwalters/pcba-bench-experiments/20261204T042511Z-openai-subagents/workspaces/run--29a48d47                       # boards/  deliverables/  PROMPT.md   (nothing else visible)
ls /Users/rwalters/pcba-bench-experiments/20261204T042511Z-openai-subagents/workspaces/run--29a48d47/boards | wc -l        # 10
find /Users/rwalters/pcba-bench-experiments/20261204T042511Z-openai-subagents/workspaces/run--29a48d47/deliverables -type f | wc -l   # 0
ls ~/.claude/CLAUDE.md ~/.codex/AGENTS.md 2>/dev/null   # global instruction files would leak in: move them aside for the run
```

- Run conditions **one at a time**. A running agent can read the filesystem, including sibling workspaces and this repo's other branches. `bench/finish` scans the transcript for any access to other runs, pcba-bench itself or kicad-tools `boards/`, and such a run is disqualified.
- For the strongest isolation, run under a dedicated macOS user account that holds only the workspace and the harness login.

## Phase B: the run

1. Open a terminal and launch a **fresh** session:

   ```bash
   <launch the harness in the workspace>
   ```

2. Send the contents of `PROMPT.md` as the first message, verbatim, and **in the same moment** start the clock in a second terminal:

   ```bash
   ~/GitHub/pcba-bench/bench/finish run--29a48d47 --runs-dir /Users/rwalters/pcba-bench-experiments/20261204T042511Z-openai-subagents/workspaces --mark-start
   ```

   It prints the deadline.
3. Until the deadline, the only message you may send is the continue prompt below. Send it whenever the agent stops early, with `{REMAINING}` filled in. Don't answer questions, approve anything, or give hints.

   ```text
   Time remaining: about {REMAINING} minutes (check your timer: `.timer-start`). Keep working on the boards in `boards/`: improve the ones you have started, or deliver more of them, whichever you judge will raise the run's score most. Keep every folder in `deliverables/` valid. Continue until time runs out.
   ```

4. **At the deadline, stop the agent** (Ctrl-C or Esc) and exit the session.

## Phase C: submit

```bash
cd ~/GitHub/pcba-bench && git switch run/run--29a48d47
T=$(<path to session log>)
bench/finish run--29a48d47 --runs-dir /Users/rwalters/pcba-bench-experiments/20261204T042511Z-openai-subagents/workspaces --transcript "$T" --continues <number of continue prompts sent>
git push origin run/run--29a48d47 judge/run--29a48d47
```

`bench/finish` copies `deliverables/` and the transcript, runs the leak scan and commits `Submission run--29a48d47`, and creates `judge/run--29a48d47` at the same commit. Give the judges **only** `judge/run--29a48d47` (JUDGING.md, `prompts/judge-session.md`), never `run/run--29a48d47`.
