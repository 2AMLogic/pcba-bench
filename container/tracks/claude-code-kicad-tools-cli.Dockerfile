# Track: Claude Code + kicad-tools, command line only (tools supplement: prompts/tools/kicad-tools-cli.md).
#
#   docker build --platform linux/amd64 -t pcba-bench/claude-code-kicad-tools-cli \
#     -f container/tracks/claude-code-kicad-tools-cli.Dockerfile .
#
# The same pinned `kct` install as the kicad-tools track. What this track leaves out is
# the `kct` MCP server: the registration the parent image adds at user scope is removed.
FROM pcba-bench/claude-code-kicad-tools
USER kicad
RUN claude mcp remove --scope user kct
