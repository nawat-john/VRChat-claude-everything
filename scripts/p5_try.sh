#!/bin/sh
# after a change in Physics() of AvatarBuild.cs: set the scene up again, then run the physics test. usage: sh scripts/p5_try.sh work/p5/outdir
cd "$(dirname "$0")/.." && sh scripts/p4_unity.sh work/p5/preview | grep -E "FAIL|error|Exception|AVATAR_|Overall|PERF Phys" && sh scripts/p5_phys.sh "$1" && python scripts/p5_sheet.py "$1"
