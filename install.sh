#!/usr/bin/env bash
# Install Claude Code Ollama Agents into ~/.claude/
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CLAUDE_DIR="${HOME}/.claude"
AGENTS_DIR="${CLAUDE_DIR}/agents"
SCRIPTS_DIR="${CLAUDE_DIR}/scripts"

echo "Installing Claude Code Ollama Agents..."
echo "  Source:  ${SCRIPT_DIR}"
echo "  Target:  ${CLAUDE_DIR}"
echo

mkdir -p "${AGENTS_DIR}" "${SCRIPTS_DIR}"

echo "Copying agents to ${AGENTS_DIR}/"
for f in "${SCRIPT_DIR}"/agents/ollama-*.md; do
    cp -v "$f" "${AGENTS_DIR}/"
done

echo
echo "Copying scripts to ${SCRIPTS_DIR}/"
for f in "${SCRIPT_DIR}"/scripts/*.py; do
    cp -v "$f" "${SCRIPTS_DIR}/"
done

echo
echo "Verifying Ollama is reachable..."
if curl -sf http://localhost:11434/api/tags > /dev/null 2>&1; then
    echo "  Ollama OK (localhost:11434)"
else
    echo "  WARNING: Ollama is not reachable at localhost:11434"
    echo "  Start it with: ollama serve"
fi

echo
echo "Done. The following agents are now available to Claude Code:"
ls -1 "${AGENTS_DIR}"/ollama-*.md | xargs -n1 basename | sed 's/\.md$//' | sed 's/^/  - /'

echo
echo "Next steps:"
echo "  1. Pull required models:"
echo "     ollama pull qwen3.5:35b-a3b"
echo "     ollama pull qwen2.5-coder:32b"
echo "     ollama pull qwen2.5vl:7b"
echo
echo "  2. (Optional) Add delegation rules to ~/.claude/CLAUDE.md — see README.md"
echo
echo "  3. Start Claude Code in any project and try:"
echo "     'Use the ollama-coder agent to write a palindrome function'"
