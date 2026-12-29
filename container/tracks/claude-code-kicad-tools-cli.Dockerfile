# Track: Claude Code + kicad-tools, command line only (tools supplement: prompts/tools/kicad-tools-cli.md).
#
#   docker build --platform linux/amd64 -t pcba-bench/claude-code-kicad-tools-cli \
#     -f container/tracks/claude-code-kicad-tools-cli.Dockerfile .
#
# No MCP server is registered with Claude Code (PROTOCOL.md §3).

FROM pcba-bench/claude-code-bare
ARG KCT_VERSION=0.39.0
USER root
RUN apt-get update \
 && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends g++ make python3-dev \
 && rm -rf /var/lib/apt/lists/*
USER kicad
ENV PATH="/home/kicad/kct/bin:${PATH}"
RUN python3 -m venv /home/kicad/kct \
 && pip install --no-cache-dir --only-binary kicad-tools "kicad-tools[native,parts]==${KCT_VERSION}" \
 && kct build-native \
 && kct build-native --check
