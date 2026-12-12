#!/bin/sh
# model -> UV -> paint -> renders. usage: sh scripts/p2.sh work/p2/outdir [paint]   ("paint" skips the model and UV steps)
cd "$(dirname "$0")/.." && o=${1:-work/p2/render}; e="MODEL|UV tris|TRIS|Error|line [0-9]|assert"
[ "$2" = paint ] || { sh scripts/blender.sh scripts/p1_model.py; sh scripts/blender.sh scripts/p2_uv.py; } 2>&1 | grep -E "$e"
python scripts/p2_paint.py 4096 && sh scripts/blender.sh scripts/p1_render.py "$o" 2>&1 | grep -E "$e"; python scripts/p1_compare.py "$o" | tail -1; python scripts/p1_crops.py "$o"
