#!/bin/sh
# The runner mounts the workspace and the file-command directory into the container,
# so GITHUB_OUTPUT points at a file that is valid inside the container too.
set -eu
who="${1:-World}"
os="$(. /etc/os-release && echo "$PRETTY_NAME")"
echo "Hello, $who! (from $os, workdir $(pwd))"
echo "greeting=Hello, $who!" >> "$GITHUB_OUTPUT"
echo "os=$os" >> "$GITHUB_OUTPUT"
