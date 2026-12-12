#!/bin/sh
# Build and Test by command: opens the editor window (the SDK panel cannot run with -batchmode), builds the avatar for this PC only, closes the editor. Nothing is uploaded.
# Needs: p4_unity.sh run first, the editor closed, and one earlier login in the SDK panel.
cd "$(dirname "$0")/.." && R=$(cygpath -m "$PWD"); l=work/unity/editor_build.log; rm -f $l; cp scripts/unity/*.cs work/unity/Assets/Editor/
timeout 900 "/c/Program Files/Unity 2022.3.22f1/Editor/Unity.exe" -projectPath "$R/work/unity" -logFile "$R/$l" -executeMethod AvatarBuild.BuildAndTest
grep -E "error CS|BUILD_AND_TEST" $l; ls -l --time-style=+%H:%M:%S "$LOCALAPPDATA/../LocalLow/VRChat/VRChat/Avatars/avatar.vrca"; grep -q "BUILD_AND_TEST PASS" $l
