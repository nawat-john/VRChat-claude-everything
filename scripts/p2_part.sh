#!/bin/sh
# one painted part alone, next to its drawing. usage: sh scripts/p2_part.sh NAME [paint]   -> work/p2/parts/NAME/sheet.png
cd "$(dirname "$0")/.." && n=$1 o=work/p2/parts/$1; e="MODEL|UV tris|ATLAS|^PART|Error|line [0-9]|assert"
[ "$2" = paint ] || { sh scripts/blender.sh scripts/p1_model.py; sh scripts/blender.sh scripts/p2_uv.py; } 2>&1 | grep -E "$e"
{ python scripts/p2_paint.py 4096 && sh scripts/blender.sh scripts/p1_render.py part "$n" "$o"; } 2>&1 | grep -E "$e"; python scripts/p1_parts.py "$n" "$o"
