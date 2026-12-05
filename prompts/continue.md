<!--
CONTINUE PROMPT — prompt version 4 (suite run, no deadline).
This is the ONLY other message a run may send to the agent. Send it verbatim
whenever the agent stops without having declared the run finished (no `.done`
file in the workspace). It may instead be set as the agent's built-in goal or
loop input (for example a Claude Code Stop hook or /loop, or a Codex goal),
with the same text. Nothing else may be added: no grades, no hints, no error
excerpts, no encouragement.
-->
You stopped without declaring the run finished. If you are finished, run `date -u +%s > .done` and stop. Otherwise keep working on the boards in `boards/`, and keep every folder in `deliverables/` valid.
