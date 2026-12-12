#!/bin/sh
# export -> Unity import check -> scene setup -> preview images. usage: sh scripts/p4_unity.sh work/p4/outdir   (close the Unity editor first)
cd "$(dirname "$0")/.." && o=${1:-work/p4/unity}; U="/c/Program Files/Unity 2022.3.22f1/Editor/Unity.exe"; R=$(cygpath -m "$PWD")
cp work/p4/avatar.fbx work/p4/atlas.png work/p4/veil.png work/p4/fx.png work/unity/Assets/ && cp scripts/unity/*.cs work/unity/Assets/Editor/
run() { l=work/unity/$1.log; shift; rm -f "$l"; "$U" -batchmode -projectPath "$R/work/unity" -logFile "$R/$l" "$@"; grep -E "error CS|AVATAR_|CHECK |STATS|EYES|PERF|PREVIEW|Exception:" "$l" | sort -u | head -60; grep -qE "(AVATAR_CHECK|AVATAR_SETUP|PREVIEW) PASS" "$l" || { echo "FAILED, see $l"; exit 1; }; }
run check -quit -executeMethod AvatarImport.Check -fbx Assets/avatar.fbx
run setup -quit -executeMethod AvatarBuild.Setup -fbx Assets/avatar.fbx
run preview -quit -executeMethod AvatarBuild.Preview -out "$R/$o"
