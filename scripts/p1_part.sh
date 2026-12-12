#!/bin/sh
# one part alone, next to its breakdown drawing. usage: sh scripts/p1_part.sh NAME [NAME...]   (NAMEs: see p1_parts.py)
cd "$(dirname "$0")/.."
sh scripts/blender.sh scripts/p1_model.py 2>&1 | grep -E "MODEL|Error|assert|line [0-9]"
for n in "$@"; do sh scripts/blender.sh scripts/p1_render.py part "$n" 2>&1 | grep -E "^PART|Error|line [0-9]"; python scripts/p1_parts.py "$n"; done
