#!/bin/bash
# The one way to change the showcase. `showcase.sh help` lists the commands; AGENTS.md has examples.
here="$(cd "$(dirname "$0")" && pwd -P)"
clone="$(dirname "$here")"
# The same file may live in another repository: then it looks for the clone.
[ -f "$here/showcase.py" ] || clone="${INFALL_SITE:-$HOME/infall-site}"
[ -f "$clone/tools/showcase.py" ] || { echo "STOPPED: no clone of the showcase at $clone. Set INFALL_SITE to its folder." >&2; exit 1; }
exec python3 -I "$clone/tools/showcase.py" "$@"
