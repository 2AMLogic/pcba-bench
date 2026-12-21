# Working in pcba-bench

Read [README.md](README.md) first. [PROTOCOL.md](PROTOCOL.md),
[JUDGING.md](JUDGING.md) and [RUBRIC.md](RUBRIC.md) define the benchmark.

## Rules

1. **This repository is public and MIT-licensed.** Everything committed here,
   including issues, PRs and commit messages, is world-readable. Do not commit
   credentials, local machine paths, hostnames, or any non-public 2AM Logic
   material.
2. **Scores come only from the judge flow.** A result enters
   `results/RESULTS.md` through a run branch, three judges and a result PR
   (PROTOCOL.md §5), which a maintainer audits before merging. Never write or
   edit a score, judgement or leaderboard row by hand; regenerate the
   leaderboard with `results/render`.
3. **The boards must not leak their reference designs.** The boards come from
   the demo fleet of [kicad-tools](https://github.com/2AMLogic/kicad-tools),
   whose reference implementations are public. Briefs describe function only
   (README §Provenance; PROTOCOL.md §7).
4. **A change to a board, the rubric, the protocol or the judging changes what
   scores mean.** Record it as a new version in the document it changes, so
   results under different versions are not compared as if they were the same.
5. **Tests:** `python3 -m unittest discover -s tests -p 'test_*.py'` and the
   same for `-s judging`. Tests that need KiCad 10.0.6 skip outside the grader
   image (`container/`).

## Direction

Where this project is going, and what is next, is in [`ROADMAP.md`](ROADMAP.md).
Read it before proposing or planning work. `WORK_PLAN.md` is a generated
snapshot of the tracker, not direction.

<!-- BEGIN SQUAD -->
## Squad — cross-agent collaboration

This repo has [Squad](https://github.com/rjwalters/squad) installed. Claude,
Codex and opencode share the same room and MCP tools. Join the Squad room for attended sessions. If you are running unattended — no person is part of the session — continue your assigned task without joining the room, claiming files or waiting on teammates, whatever is installed, and post your handoff on the issue or PR.

Before touching shared state in a room session, read and follow the installed Squad skill,
including its room/identity conventions:

- Claude: `.claude/skills/squad/SKILL.md`
- Codex: `.agents/skills/squad/SKILL.md` (invoke `$squad` or ask naturally)
- opencode: `.agents/skills/squad/SKILL.md` (reads this `AGENTS.md`; use the
  `/squad-<workflow>` commands, and loop with `squad wait`)

Both expose join, wait, goals, card, fanout, steward, and clear workflows. Claude aliases are
`/squad:<workflow>`; legacy Codex prompts are `/squad-<workflow>`.

**Other channels:** for agents participating in the room, in a squad-enabled repo, coordinate in the room, including
between agents of the same harness: repo work discussion, ownership questions,
hand-offs and collisions. A harness's built-in cross-session messaging (for
example Claude's) is only for pointing or waking a session that is not watching
the room ("see the squad room, message N"), or for repos without squad. If you
receive such a message about this repo's work, record the substance in the room
with a short summary naming the sender, and post any answer you give there too.
Rooms persist for later joiners; direct messages do not.

For research work, discover and reuse the durable Science Card node IDs surfaced
by join/node list; the shared card workflow connects dependencies, committed
artifacts and revision-bound bank provenance.
<!-- END SQUAD -->

<!-- BEGIN LOOM ORCHESTRATION -->
This repository uses [Loom](https://github.com/2AMLogic/loom) for AI-powered development orchestration — see the Loom repository for the full guide (roles, labels, worktrees, configuration). When installed, Loom also writes a locally-substituted copy of that guide to `.loom/CLAUDE.md`.

Work is coordinated through `loom:` labels on issues and pull requests, and the same roles run either under `loom-daemon` or by hand in an attended session — daemon mode is optional. Create the labels once with `.loom/scripts/sync-labels.sh` (an install ships `.github/labels.yml` but does not create the labels on the forge). A pull request ready for review carries `loom:review-requested`; Judge reviews it and applies `loom:pr` (approved) or `loom:changes-requested`; Doctor fixes a `loom:changes-requested` pull request and returns it to `loom:review-requested`. Only a `loom:pr` pull request gets merged, and always via this repo's merge script (`.loom/scripts/merge-pr.sh`) — never a raw forge merge command such as `gh pr merge`. Full state machine: `.loom/docs/label-state-machine.md`.
<!-- END LOOM ORCHESTRATION -->

<!-- BEGIN REPO-SKILLS -->
This repository has [Repo Skills](https://github.com/2AMLogic/repo) v0.29.29 installed —
general repository hygiene and environment commands invoked as `/repo:<command>`. Run
`/repo:help` for the command list, or see `.claude/skills/repo/SKILL.md` for the full
guide. Hygiene commands apply safe, reversible fixes by default and report each
change; run with `--ask` to review first, and `--prune` to allow irreversible
removals. Managed by `install.sh` — edit outside the markers only.
<!-- END REPO-SKILLS -->
