#!/bin/sh
# physics test of the avatar in work/unity: which hair or cloth goes into the body, in 17 movements. usage: sh scripts/p5_phys.sh work/p5/outdir   (Unity editor closed)
cd "$(dirname "$0")/.." && o=${1:-work/p5/phys}; U="/c/Program Files/Unity 2022.3.22f1/Editor/Unity.exe"; R=$(cygpath -m "$PWD"); l=work/unity/phys.log
sh scripts/blender.sh scripts/p5_solids.py 2>&1 | grep -E "^SOLIDS|Error"; cp scripts/unity/*.cs work/unity/Assets/Editor/; rm -f $l
"$U" -batchmode -projectPath "$R/work/unity" -logFile "$R/$l" -executeMethod PhysTest.Run -solids "$R/work/p5/solids.json" -out "$R/$o"
grep -E "error CS|^PHYS" $l | sort -u -s -k1,2; grep -q "^PHYS DONE" $l || { echo "FAILED, see $l"; exit 1; }
