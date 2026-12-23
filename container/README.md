# Reference containers

Every track runs in a container built from one pinned base, so all tracks share the same KiCad version and every agent sees the same workspace view.

| Image | Dockerfile | Adds |
|---|---|---|
| `pcba-bench/base` | `container/Dockerfile` | KiCad **10.0.6** (official `kicad/kicad` image, pinned by digest), Python 3, poppler, ImageMagick and the grader (`package` and `selftest` on `PATH`). `judging/prepare`, `judging/finalize` and `bench/curve` call it automatically. To have them use a different image, set `PCBA_BENCH_GRADER_IMAGE` (JUDGING.md). |
| `pcba-bench/claude-code-bare` | `container/tracks/claude-code-bare.Dockerfile` | Claude Code CLI |
| `pcba-bench/claude-code-kicad-tools` | `container/tracks/claude-code-kicad-tools.Dockerfile` | The pinned `kct` CLI with its C++ router and the `kct` MCP server registered in Claude Code |
| `pcba-bench/claude-code-kicad-tools-cli` | `container/tracks/claude-code-kicad-tools-cli.Dockerfile` | The same `kct` CLI, with the `kct` MCP server removed: the command line only (PROTOCOL.md §9) |

```bash
docker build --platform linux/amd64 -t pcba-bench/base -f container/Dockerfile .
docker build --platform linux/amd64 -t pcba-bench/claude-code-bare -f container/tracks/claude-code-bare.Dockerfile .
docker build --platform linux/amd64 -t pcba-bench/claude-code-kicad-tools -f container/tracks/claude-code-kicad-tools.Dockerfile .
docker build --platform linux/amd64 -t pcba-bench/claude-code-kicad-tools-cli -f container/tracks/claude-code-kicad-tools-cli.Dockerfile .
```

The KiCad image is published for amd64 only. On Apple-silicon hosts it runs under emulation: slower, but the same binaries.

## Rules for track images

- **Install the toolkit before the clock starts.** Anything a tools supplement declares must already be installed in the image. Installing during a run counts against the run's time.
- **No reference designs.** The kicad-tools track installs the released wheel from PyPI. The upstream `2AMLogic/kicad-tools` reference designs stay outside the image. KiCad's stock `template/` and `demos/` directories are available to every track equally.
- **One image per track, the same for all ten boards.** A track's image is part of its declared toolkit; record its digest in the submission.
- **Only the declared servers.** A track image registers exactly the MCP servers its tools supplement declares: `kct` for `kicad-tools`, none for `bare` and `kicad-tools-cli`.

## Running

`bench/drive-claude-code <run-id> --image pcba-bench/claude-code-kicad-tools` runs an open-ended suite session end to end:

1. It mounts `boards/` (read-only) and `deliverables/` at `/work`.
2. It starts the clock, periodic deliverables snapshots, and sends the initial prompt.
3. It sends the continue prompt verbatim whenever the agent stops without writing `/work/.done`, and stops the session only when the agent declares it finished (or hits the safety ceiling or stalls).
4. It keeps the stream-json transcript on the host, out of the agent's reach.
5. It calls `bench/finish`.

Grading uses the base image:

```bash
docker run --rm --platform linux/amd64 -v "$PWD:/data" pcba-bench/base package /data/submissions/<run-id> -o /data/judging/out
docker run --rm --platform linux/amd64 -v /path/to/clean-submission:/data pcba-bench/base selftest /data
```
