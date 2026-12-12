# Report: how far can Claude take a character sheet to a 3D avatar that works in VRChat?

Period: 2026-12-11 (plan and references) to 2026-12-12 (about 14 hours of sessions).

**This is an unofficial fan work of Drunken Goddess Reflux.** Character: **Femme Soule**, designed by **odyk**. ©Alliance Arts Inc. Full credits are in the [README](../README.md#credits).
The raw log of every attempt is [`LIMITS.md`](../LIMITS.md). Evidence files it cites under `work/` are not uploaded.

## Summary

**The whole path works.** A 2D sheet became a rigged, textured avatar that the user runs in VRChat Desktop, and the same model follows a webcam in the browser.

| | |
|---|---|
| Model | 69,834 triangles, 2 skinned meshes, 5 materials, 117 bones, 28 shape keys |
| Physics | 8 PhysBones, 7 colliders, 64 moving transforms (the limit) |
| PC Performance Rank | Good, the target set at the start |
| Made by hand | nothing; every step is a script that can be re-run |

Four things limited the result:
1. **Soft, layered shapes.** Claude is good at proportions, outlines and hard parts. It stalls on layered hair and cloth folds, whose look depends on many overlapping sheets seen from every side.
2. **References.** We worked from a cropped 1200 px copy and AI-made extra views. Official sheets at 2560 px existed all along, and we found them only while writing this report.
3. **Still pictures hide motion faults.** The worst bug, hair going through the head, passed every render and every critic. The user found it by walking backward in the game.
4. **Platform rules.** VRChat limits uploads by account rank, gives Desktop players no full-body tracking, and the publisher does not allow sharing the 3D data.

## The journey

![Five stages of the model](images/progress.png)

### P0 Survey the targets (Success, no human help)
- Wrote every limit into [`target-spec.md`](target-spec.md) before modelling: Unity 2022.3.22f1 only, 70,000 triangles for rank Good, 64 moving transforms, 8 colliders, 15 visemes.
- **Lesson:** as in the Live2D test, this was the cheapest and most valuable step. The 64-transform limit decided the bone layout of hair, skirt and tail.

### P0.5 Placeholder through the whole pipeline (Success, human logged in)
- A plain humanoid from primitives went through FBX, Unity, the SDK and into VRChat, and through VRM into the web page.
- Blockers it exposed early, while they were cheap:
  - The SDK refuses Unity's default blend-shape normals.
  - Unity drops the Chest bone on the first import of a new FBX.
  - The VRM add-on guesses the arm bones one joint off.
  - Unity finds its licence in batch mode only while Unity Hub is open.

### P1 Model the shape with code (Partial; the biggest cost)
- Every part was built from two helpers: a ring loft and a sweep along a curve. The first render was already recognisable, with a silhouette overlap (IoU) of 0.87.
- **Fixing the whole body at once failed.** Eight fixes per round hid faults behind other parts. The critic moved only from 5 to 6.
- **The user's advice fixed the method:** one part at a time, alone, against its own drawing, then assemble. That exposed faults nobody had seen, such as a neck detached from the skull.
- Scores by round: 5, 6, 6.5, 6, 6. A blind A/B then preferred the earlier version, so the loop stopped by its own rule, and the final shape merged the winning parts.
- **Numbers can lie.** IoU stayed near 0.91 while the look clearly changed. It is a good check on proportions and useless for appeal.

### P2 Paint the textures with code (Success as a method)
- Every texel knows its 3D position, so stitches, folds and borders are drawn in metres and cross UV seams unbroken. Right-hand parts reuse left-hand texels.
- Painted borders repaired faults the mesh could not, such as the zigzag edge of the pink hair.
- **Weak spot:** colour by eye. Claude painted one grey where the sheet uses two; the critic measured it. Sample colours per region first.

### P3 Rig, weights and faces with code (Success)
- Weights come from position only, so layered clothes never drift apart. Nobody cleaned weights by hand.
- 15 visemes, blinks, the faces from the sheet, and extra keys for camera tracking.
- **Bugs were found by looking at renders, not numbers:** shape keys that were on by default, and an iris sinking into the eye.
- **Not solved:** the short skirt when sitting. Following the thighs more folds the hem up; following them less lets the thigh through.

### P4 Assemble in Unity and export (Success)
- C# in batch mode imports, builds materials, physics, menus and face tracking, then reads VRChat's own performance rank.
- **Silent failure caught by a check:** the VRM add-on adds an outline modifier, and the FBX exporter then drops every shape key. Export the FBX first.

### P5 Into VRChat (Success, human checked)
- The user loaded it and reported that it works. They then asked for a second look at eyes, mouth, veil and outfit.
- **Look passes:** eyes 5.5 to 8, face veil 1 to 7.5, whole outfit 6 to 7.5. Sleeves, hair veil and skirt stayed flat, so three more rounds went to those alone.
- **Why those scores were flat:** not taste, but causes we had not looked for. The sleeves had the wrong shape under a repainted surface. The veil was inside out and drew its layers in the wrong order.
- **Build and Test runs from one command.** We first thought the menu had to be clicked. Running Unity with `-executeMethod` but without `-batchmode` is enough.
- **Upload is blocked** until the account's trust rank allows it, so the local test avatar has to be picked again each session.

### P5b Hair through the head (Success for the reported fault)
![Hair clipping before and after](images/clipping.png)

The user saw it when walking backward. We built a test that plays 17 movements with the real PhysBone code and counts vertices inside the body. It showed three causes:
1. The head had no collider.
2. No PhysBone had an end point, so the last bone of every chain neither bent nor collided.
3. The collision radius was 1.5 cm, while the hair mesh hangs up to 8 cm in front of its bones.

| Worst case over all movements | Before | After |
|---|---|---|
| Back hair in the head | 246 vertices, 117 mm | 2 vertices, 4 mm |
| Side locks in the head | 260 vertices, 59 mm | 44 vertices, 11 mm |
| Ear-like locks in the head | 17 vertices, 8 mm | 0 |
| Back hair in the torso | 801 vertices, 79 mm | 125 vertices, 45 mm |

Still open: hair brushes the arms, the face veil dips into the chest when looking straight down, the tail can cross a moving shin. More colliders would cost the Good rank.

### P6 Webcam motion capture (Success in the browser, Partial in VRChat)
![The avatar copying two hand poses](images/mocap.png)

- Pose, face and both hands take 29 ms per frame on an RTX 3050 laptop. Tested on videos and a fake camera; a real person at the webcam is still to be logged.
- A webcam usually crops at the waist. MediaPipe then invents hips, and the avatar fell over until hidden hips were ignored.
- **VRChat Desktop:** only the face can be sent, over OSC, and that is not confirmed in the game yet. Players report that full-body tracking stays off without a headset. Modified clients are blocked and against the rules, so we did not try that.

## Quality scores

**Output** (0–10). Scores come from a fresh critic agent each round unless marked. Half a point is within the noise between critics.

| Part | Score | Notes |
|---|---|---|
| Eyes | 8 | drawn features, sharp |
| Mouth | 7 | small meshes sharing one painted swatch |
| Blouse, bow, belt | 8 | |
| Socks, shoes | 8 | |
| Sleeves, gloves | 7 | |
| Face veil / hair veil | 7.5 / 6.5 | soft shine stays on the hair veil |
| Skirt | 6 | hem too regular, crushes when sitting |
| Web motion capture | 7 (Claude's own) | depth and hidden limbs are guesses |
| **Overall look** | **7.5** | recognisably the character, below professional work |

**Claude's capability by step** (Claude's own scores, given after the fact)

| Step | Expected | Real | What a human had to do |
|---|---|---|---|
| Survey, Unity setup, web code | 8–9 | 9 | log in, accept licences |
| Modelling with code | 4–5 | 7.5 | insist on one part at a time |
| Textures with code | 5–6 | 7.5 | point at details that looked wrong |
| Rig and shape keys | 7 | 7.5 | nothing |
| Into VRChat | 5 | 9 | log in, test in the game |
| Finding motion faults | not planned | 4 before the test existed | report the clipping |

## Doing this again

This is also written up as a Claude skill: [`avatar3d-from-art`](../.claude/skills/avatar3d-from-art/SKILL.md).

### The steps, in the order we would now use
1. **Rights and references (30 minutes).** Read the owner's guidelines in full. Search the official site for design sheets. Decide what may be shared.
2. **Survey the target.** Write down every limit, and plan the bone budget against them.
3. **Placeholder through the whole pipeline,** into the real app, before any real modelling.
4. **Pick one authority** for shape and one for colour. Write down each conflict and its answer.
5. **Model part by part,** each alone against its drawing. Assemble, then use blind A/B instead of absolute scores.
6. **Paint in 3D space,** with colours sampled per region.
7. **Rig from position, then render stress poses.** Look at every picture.
8. **Set up physics with colliders and end points from the start,** and run the movement test before anyone opens the game.
9. **Put it in the real app early,** and let the user walk, turn, sit and look around for five minutes.
10. **Polish last,** with a stop rule.

### Pay attention to
- **Reference quality.** It sets the ceiling. Use the largest official file, not the first copy at hand.
- **The tightest limit.** For us that was 64 moving transforms, not triangles.
- **Where the mesh sits relative to its bones.** Physics collides bones, so the radius must cover that distance.
- **When a score stays flat, look for a cause.** Check normals, draw order and the base shape before repainting the surface.
- **Critic noise.** Two fresh critics gave opposite advice on the same fingers. Measure against the reference before obeying either.

### Do not get these wrong
- **Do not publish model data, or scripts that rebuild it, without checking the rules.** Here the guidelines forbid sharing the character's 3D data, and we nearly committed it as code.
- **Do not trust a PASS you did not see being made.** Old logs, a file left by a failed build, and `build | grep` each showed success when there was none. Delete the log first and use `set -o pipefail`.
- **Do not judge a moving thing from still renders.**
- **Do not fix the whole model at once.**
- **Do not recreate the Unity scene without keeping the avatar's VRChat ID,** or the next upload becomes a second avatar.
- **Do not let two sessions edit the same files.** Ours both added the same fix.
- **Do not keep looping.** Three flat rounds means a wrong cause or a real limit.

### What we would try next
- Rebuild the weak parts (skirt, hair veil) from the official 2560 px sheets.
- Compare with VRoid Studio for body and hair, which this test skipped.
- Try a ready-made cloth approach for the skirt instead of rigid pleats.
