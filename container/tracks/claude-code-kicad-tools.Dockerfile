# Track: Claude Code + kicad-tools (tools supplement: prompts/tools/kicad-tools.md).
#
#   docker build --platform linux/amd64 -t pcba-bench/claude-code-kicad-tools \
#     -f container/tracks/claude-code-kicad-tools.Dockerfile .

FROM pcba-bench/claude-code-bare
ARG KCT_VERSION=0.30.0
USER root
RUN apt-get update \
 && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends g++ make python3-dev \
 && rm -rf /var/lib/apt/lists/*
USER kicad
ENV PATH="/home/kicad/kct/bin:${PATH}"
# The scored supplement grants the CLI and MCP server to every harness.
RUN python3 -m venv /home/kicad/kct \
 && pip install --no-cache-dir --only-binary kicad-tools "kicad-tools[mcp,native,parts]==${KCT_VERSION}" \
 && kct build-native \
 && kct build-native --check \
 && claude mcp add --scope user kct -- /home/kicad/kct/bin/kct mcp serve
