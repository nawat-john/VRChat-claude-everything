#!/bin/sh
# Run a Blender script headless with a project-local config (never touches the user's own Blender settings).
# usage: scripts/blender.sh scripts/foo.py [args...]
root=$(cd "$(dirname "$0")/.." && pwd -W)
export BLENDER_USER_RESOURCES="$root/work/blender_user" PYTHONIOENCODING=utf-8
mkdir -p "$BLENDER_USER_RESOURCES"
s=$1; shift
exec "/c/Program Files/Blender Foundation/Blender 5.1/blender.exe" --background --factory-startup --python-exit-code 1 --python "$s" -- "$@"
