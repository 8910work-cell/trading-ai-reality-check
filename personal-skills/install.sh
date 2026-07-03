#!/usr/bin/env bash
# Install the portable personal skills into ~/.claude/skills so they are
# available in EVERY project on this machine (repo-independent).
#
# Usage:  bash personal-skills/install.sh
# Re-run any time; existing copies are overwritten with the latest version.
set -euo pipefail

SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEST_DIR="${HOME}/.claude/skills"

mkdir -p "${DEST_DIR}"

installed=0
for skill in "${SRC_DIR}"/*/; do
  name="$(basename "${skill}")"
  [ -f "${skill}/SKILL.md" ] || continue
  rm -rf "${DEST_DIR:?}/${name}"
  cp -r "${skill}" "${DEST_DIR}/${name}"
  echo "installed: ${name} -> ${DEST_DIR}/${name}"
  installed=$((installed + 1))
done

echo
echo "${installed} personal skills installed."
echo "They now apply to all projects. Note: a personal skill overrides a"
echo "project skill of the same name (~/.claude/skills wins over .claude/skills)."
