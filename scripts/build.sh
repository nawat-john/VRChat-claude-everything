#!/bin/sh
# everything after a change of shape or paint: model -> UV -> paint -> rig -> export. usage: sh scripts/build.sh   (then p4_unity.sh)
cd "$(dirname "$0")/.." && mkdir -p work/log
step() { n=$1; ok=$2; shift 2; "$@" > work/log/$n.log 2>&1; grep -E "$ok|Error|line [0-9]|assert" work/log/$n.log; grep -qE "$ok" work/log/$n.log || { echo "FAILED at $n, see work/log/$n.log"; exit 1; }; }
step model "^MODEL" sh scripts/blender.sh scripts/p1_model.py; step uv "^UV tris" sh scripts/blender.sh scripts/p2_uv.py; step paint "^ATLAS" python scripts/p2_paint.py 4096
step rig "^RIG" sh scripts/blender.sh scripts/p3_rig.py; step export "^EXPORT" sh scripts/blender.sh scripts/p4_export.py; python scripts/check_vrm.py work/p4/avatar.vrm
