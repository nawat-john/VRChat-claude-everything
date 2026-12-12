---
name: avatar3d-from-art
description: Turn a 2D character sheet into a rigged, textured 3D avatar (FBX for VRChat, VRM for web or VTuber apps) using only code - Blender headless, Unity batch mode, three-vrm. Use when the user wants a VRChat avatar from art, code-driven character modelling, PhysBone or clipping fixes, Build and Test from the command line, or webcam motion capture on a VRM. Distilled from an experiment (docs/REPORT.md, LIMITS.md).
---

# 3D avatar from character art

Pipeline: **rights and references → P0 target spec → P0.5 placeholder → P1 shape → P2 paint → P3 rig → P4 Unity / VRM → P5 physics test and app → P6 mocap**.
Log every attempt to `LIMITS.md`: phase / method / date, result, human help, evidence, what blocked it.
If an approach fails 3 times, log it and switch.

## 0. Before starting
- **Read the rights holder's guidelines yourself, in full.** Look for: 3D data, redistribution, AI, required credit wording. Ask the user only what the page does not answer.
  Many publishers allow fan art and still forbid sharing character 3D data. A script that rebuilds the model counts as model data; keep it out of public repos.
- **Search the official site for design sheets.** We used a cropped 1200 px copy while 2560 px sheets with feet, hands and separate clothes were public.
- **Ask for what is missing:** a front / side / back turnaround at the same scale, hair alone, clothes laid out. AI-made views work as a shape guide, not as truth.
- **Choose one authority for shape and one for colour and face.** List the conflicts and settle them once.
- **Human-only steps:** installs, licences, logins, the final upload, testing in the app.

## P0 Target spec
- VRChat PC, rank Good: 70,000 triangles, 2 skinned meshes, 8 PhysBones, **64 moving transforms**, 8 colliders, 128 collision checks. Check the current numbers.
- VRChat accepts only its own Unity version. Uploading needs an account trust rank; `APIUser.CurrentUser.canPublishAvatars` tells.
- Plan the bones per chain now (tail, hair, skirt, veil) and keep the sum under the transform limit.

## P0.5 Placeholder
Push a primitive humanoid with visemes through FBX → Unity → SDK → the app, and VRM → web, before modelling. Known traps:
- Blend Shape Normals must be None, or the SDK rejects the avatar.
- Import a new FBX once before mapping it as Humanoid, or Unity drops the Chest bone.
- Assign every VRM bone by name; the add-on guesses wrong.
- Batch mode finds the Unity licence only while Unity Hub runs.

## P1 Shape
- Two helpers go far: a ring loft, and a sweep along a curve. Read measurements off a pixel grid over the reference.
- **One part at a time,** rendered alone next to its drawing, then assemble.
- Hair: flat leaf-shaped sheets with a bulge. Tubes kink at the tip.
- Hem: round it over and let it hang. Deep pleats on a flaring hem always show fins.
- Silhouette IoU checks proportions only. Stop tuning it once it is flat.

## P2 Paint
- Bake the 3D position of every texel, then draw in metres. Lines cross UV seams unbroken.
- Mirror left and right, except odd eyes and horns.
- Sample colours **per region** from the sheet before painting.
- Painted folds must use the same function as the mesh folds.

## P3 Rig
- Compute weights from position only, with soft planes across joints. Layered clothes then move together.
- T-pose for VRM and VRChat. Check that every shape key is 0 by default.
- Render stress poses (arms up, sit, squat, twist, walk) and all faces. Look at them.

## P4 Export and Unity
- Export the FBX **before** the VRM; the VRM add-on adds a modifier that makes the FBX exporter drop shape keys.
- Do setup, materials, menus and PhysBones in one C# method that can be re-run. Keep `PipelineManager.blueprintId` when the scene is recreated.
- Read the rank with the SDK's own performance calculation.
- Build and Test by command: `Unity.exe -projectPath P -executeMethod X.BuildAndTest` **without** `-batchmode`. Open the SDK panel, wait for `APIUser.IsLoggedIn` and `TryGetBuilder`, build, then exit. It needs one earlier login.

## P5 Physics: the part still pictures hide
- **Head collider first.** Then shoulders, bust, legs and a plane along the back, so long hair and veils lie on the back.
- **Set `endpointPosition`.** Without it the last bone of each chain neither bends nor collides.
- **Radius = distance from the bone to the farthest mesh it moves,** not the thickness of a strand.
- **`immobile` (World) 0.75–0.9** stops walking from blowing hair through the body. Angle limits of 12–25 degrees per bone are enough for hair.
- **Test in play mode:** walk and run backward, strafe, spin, nod, shake, look up and down, jump, sit. Bake the skinned mesh, cast rays from inside the body, count vertices more than 4 mm inside that were not there at rest. See `scripts/unity/PhysTest.cs`.
- Then have the user move around in the app for five minutes.

## P6 Webcam motion capture
- MediaPipe Pose + Face + Hand → bone rotations → three-vrm, with a One-Euro filter. Leave sliders for yaw, floor, smoothing.
- A webcam crops the hips. Ignore landmarks with low visibility, and raise detection confidence to .7, or it invents people.
- Serve `.mjs` files as JavaScript; Python's simple server may not.
- VRChat Desktop takes the face over OSC. Full body needs a headset. Do not modify the client.

## Critic → fixer loop
- A fresh critic every round, judging images, with a list of what counts as cheating. Half a point is noise.
- Prefer a **blind A/B** against the previous version from round 2.
- Three flat rounds: look for a structural cause (normals, draw order, base shape). Three more: stop and log it.

## Never trust a stale PASS
Delete the log before each run, use `set -o pipefail`, and check timestamps. A rejected build still leaves its output file.

## Expected outcome and cost
About one long day for a 7–7.5/10 avatar that works. Hard parts, proportions and faces come out well; layered hair and skirts stay near 6.
