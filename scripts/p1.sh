#!/bin/sh
# model -> renders -> IoU. usage: sh scripts/p1.sh [work/p1/outdir]
cd "$(dirname "$0")/.." && o=${1:-work/p1/render}
sh scripts/blender.sh scripts/p1_model.py 2>&1 | grep -E "MODEL|Error|error|line |assert" ; sh scripts/blender.sh scripts/p1_render.py "$o" 2>&1 | grep -E "TRIS|Error|line " ; python scripts/p1_compare.py "$o"
python scripts/p1_crops.py "$o"
