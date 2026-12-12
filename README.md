# VRChat 3D Avatar Limit Test

An experiment to see how far Claude can get on its own, from a 2D character sheet to a **3D avatar** that works in **VRChat** and can be driven by a **webcam** (MediaPipe).
Claude Code wrote every mesh, texture, bone and test as a script. Nobody sculpted, painted or rigged anything by hand.
The goal is **data on which steps work, work partly, or fail, and why**. A pretty model is not the goal.

It follows [live2d-claude-everything](https://github.com/nawat-john/live2d-claude-everything), the same question for Live2D.

<p align="center">
  <img src="result.gif" width="384" alt="The avatar turning around, walking backward, shaking her head and changing faces"><br>
  <sub>The finished avatar in Unity, with VRChat's own PhysBones moving the hair, skirt and tail.<br>
  <b>This is an unofficial fan work of Drunken Goddess Reflux.</b> Character: Femme Soule, designed by <b>odyk</b>. ©Alliance Arts Inc.</sub>
</p>

**Result:** the full path works.
- About 14 hours of sessions took it from the plan to a rigged avatar running in VRChat Desktop.
- 69,834 triangles, 117 bones, 28 shape keys, 8 PhysBones, PC Performance Rank **Good**.
- A fresh Claude critic, with no part in the building, scored the look 7.5/10. The skirt is the weakest part (6/10).
- The same model follows a webcam in the browser: body, hands, fingers, gaze and face. VRChat Desktop accepts only the face.

The full story, scores and advice for next time are in [`docs/REPORT.md`](docs/REPORT.md).

## Examples

**From first shape to final** (Blender renders, then Unity)
![Five stages of the model](docs/images/progress.png)

**Final model, with and without the nun veil**
![Front, three-quarter, back, head and veil views](docs/images/views.png)

**Hair going through the head: before and after the physics fix**
![Hair clipping before and after](docs/images/clipping.png)

**Webcam motion capture in the browser** (only the avatar side is shown)
![The avatar copying a pointing and a thumbs-up pose](docs/images/mocap.png)

## Credits
- **This is an unofficial fan work of [Drunken Goddess Reflux](https://store.steampowered.com/app/4150720/Drunken_Goddess_Reflux/).** It is not made, endorsed or checked by the game's creators.
- **Character:** Femme Soule (ファム・スール). **Character design, art direction and animation: odyk.**
- **Game:** developed by **Alliance Arts** and **WHO YOU** (Fuyuki Hayashi: producer, director, scenario), published by **Alliance Arts Inc.** The full staff list is on the [Steam page](https://store.steampowered.com/app/4150720/Drunken_Goddess_Reflux/).
- **©Alliance Arts Inc.** All rights to the character and the game belong to their owners.
- Made under the publisher's [Fan Content & Streaming Guidelines](https://alliance-arts.co.jp/en/news-detail/2794/), as read on 2026-12-12. Non-commercial.
- **Tools:** Blender, [VRM Add-on for Blender](https://github.com/saturday06/VRM-Addon-for-Blender), Unity, VRChat Avatars SDK, [three.js](https://threejs.org), [three-vrm](https://github.com/pixiv/three-vrm), [MediaPipe](https://ai.google.dev/edge/mediapipe/solutions/guide). This repo is not affiliated with VRChat or any of them.

## What is not in this repo, and why
The guidelines forbid **"distributing 3D model data of the Game's characters (including costumes, hairstyles, etc.)"** and reposting official assets. So this repo has **no**:
- model, texture or avatar files (`.blend`, `.fbx`, `.vrm`, `.vrca`)
- official or reference art
- `p1_model.py`, `p2_paint.py`, `p3_rig.py` and `p4_veil.py`. They hold the character's geometry and paint as code, so running them would rebuild the whole model.

Please do not ask for them. What remains is the method: the generic tools, the checks, the Unity automation, the web mocap and the log.

## Contents
```
README.md                     this file
CLAUDE.md                     the brief and rules given to Claude
LIMITS.md                     log of every attempt (result, how much a human helped, what blocked it)
docs/REPORT.md                the journey, quality scores, lessons, and steps for doing it again
docs/target-spec.md           VRChat limits, VRM and motion-capture facts, read before modelling
docs/breakdown-request.md     the prompts for the extra reference views
docs/p1-critic-brief.md       the instructions given to each fresh critic
scripts/                      Blender / Python / shell (rig_common = skeleton and exporters, p1-p5 = checks and renders)
scripts/unity/                C#: import check, avatar setup, physics test, Build and Test
web/                          MediaPipe -> VRM page, VRChat face sender, tests
.claude/skills/avatar3d-from-art/SKILL.md   Claude skill for doing this again
```
`work/` is ignored, so the evidence files that `LIMITS.md` points to there are not in the repo.

## Try it
**Webcam motion capture** needs Node and Chrome. The video is processed on your PC only.
```sh
cd web && npm ci && mkdir -p models
b=https://storage.googleapis.com/mediapipe-models
curl -o models/pose.task $b/pose_landmarker/pose_landmarker_full/float16/latest/pose_landmarker_full.task
curl -o models/face.task $b/face_landmarker/face_landmarker/float16/latest/face_landmarker.task
curl -o models/hand.task $b/hand_landmarker/hand_landmarker/float16/latest/hand_landmarker.task
npm test && npm start      # then open http://127.0.0.1:8123/web/ , pick your own .vrm file and press "Open webcam"
```
To send your face to VRChat, turn OSC on in the game's Action Menu and tick the box on the page. This path has not been confirmed in the game yet.

**Placeholder avatar:** `sh scripts/blender.sh scripts/p05_placeholder.py` builds a plain humanoid with visemes as `.fbx` and `.vrm`.
It needs Blender 5.1 and the VRM add-on zip in `work/ext/vrm/`.

**Reuse:** copy `.claude/skills/avatar3d-from-art/` to `~/.claude/skills/`. The `p1`–`p5` scripts expect the private model in `work/`, so read them as examples.
