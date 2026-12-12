# LIMITS

## P0 / Survey VRChat, VRM and MediaPipe specs / 2026-12-12
Result: Success
Human help: None
Evidence: docs/target-spec.md, work/p0/*.md
Blocked by: - (`creators.vrchat.com` refuses clients that send no contact details, so the official docs repo on GitHub was read instead. Whether OSC body trackers work in desktop mode has no official answer; community reports say no. It must be tested in the client)

## P0.5 / Placeholder humanoid with Blender code, exported to FBX and VRM / 2026-12-12
Result: Success
Human help: None
Evidence: scripts/rig_common.py, scripts/p05_placeholder.py, scripts/check_vrm.py (PASS: 53 humanoid bones, 9 expressions, tail spring), work/p05/placeholder.{blend,fbx,vrm}
Blocked by: - (the VRM add-on guesses the arm bones one joint off, Shoulder -> UpperArm, so every bone is assigned by name in code)

## P0.5 / Path 2: VRM driven by MediaPipe in the browser / 2026-12-12
Result: Success on video files and a fake camera; not yet tried with a real person at the webcam
Human help: None
Evidence: web/ (solver.js, solver.test.js, main.js, capture.js), work/p05/mocap_sheet2.png, work/p05/live_fakecam.png
Blocked by: - Squat, arm raise, crossed arms, back view, smile and tail physics all follow. Pose found in 100% (squat), 97% (crowd) and 100% (portrait) of sampled frames. Live mode: median 17 ms per frame on the RTX 3050.
Limits seen: the face is not found in profile or when small in the frame (0% in both exercise clips, 100% in the portrait); in a crowd the tracker jumps between people; no jumping or walking, because the lower foot is pinned to the floor; fingers are not driven yet (P6).
Bugs that only showed up by looking at renders or running the real command: an occluded leg froze mid-squat (visibility threshold too strict), and `python -m http.server` sends .mjs as text/plain so the page never loaded.

## P0.5 / Path 1: FBX -> Unity -> VRChat / 2026-12-12
Result: Success (Build and Test rejected by SDK validation at 08:40, fixed, PASS at 08:43 -> placeholder.vrca, 118 KB; the user then uploaded it and reports that it works normally in VRChat)
Human help: Advised (approved the installs, which Claude ran through winget) and Did it (Unity licence, VRChat SDK login); the upload and the in-game check
Evidence: scripts/unity/AvatarImport.cs, scripts/unity/AvatarBuild.cs, work/unity/check.log (AVATAR_CHECK PASS: 2536 tris, 1 mesh, 3 materials, 58 bones, 19 shapes), work/unity/setup.log (AVATAR_SETUP PASS)
Blocked by: Account login, which Claude may not do. SDK validation refused Blendshape Normals = Calculate (Unity's default), now None.
Also found: on the first import of a new FBX, Unity drops the Chest mapping every time; importing once before mapping fixes it. `-executeMethod` + delayCall is lost to a domain reload on the first GUI open, so the build runs from a menu. VRChat accepts only Unity 2022.3.22f1; the Unity 6 pre-check had stopped at "No valid Unity Editor license found".
SDK panel estimate after the fix: Performance "Excellent" (read on screen by the computer-use session).
A .vrca on disk does not prove a pass: the rejected 08:40 run left one too (127 KB). Trust the BUILD_AND_TEST line in editor.log.
Computer use notes (second Claude session, desktop app): asking for "Unity" granted the Unity 6 exe, so the full path of the 2022 exe was needed. With the editor minimized, menu items are listed but cannot be pressed and no screenshot is possible; with the window restored, the same background menu call worked first try (Build and Test twice, Refresh once), without full-screen control.
Two sessions editing the same files at once added the same fix twice; they then split the work, one owning files and one pressing menus.

## P1 / B: model the character with Blender code only / 2026-12-12
Result: Partial (shape matches the turnaround well; hair at the back and side, and the likeness of the face, are clearly below the art)
Human help: None
Evidence: scripts/p1_model.py, mesh_common.py, p1_render.py, p1_compare.py (run all: `sh scripts/p1.sh`), work/p1/render/{cmp_front,cmp_side,cmp_back,views}.png, earlier rounds in work/p1/r0..r2
Numbers: silhouette IoU front 0.909, side 0.925, back 0.908, mean 0.914. By round: 0.871, 0.902, 0.914, 0.914 (stopped: no gain). 55,690 of 70,000 tris, 173 separate objects (to be merged in P3).
What the IoU leaves out, so it is not read as better than it is: below the skirt the front view skips everything outside and between the legs, and the back view scores one leg only, because the drawn tail covers the rest; the arm, which the side view does not draw, is hidden. Tail match is measured in the side view only. IoU says nothing about the face or about hair inside the outline.
Judged by Claude from its own renders, no independent critic.
Worked: reading measurements off a pixel grid and building everything from two helpers (ring loft, sweep along a curve). The first render was already recognisable.
Weak spots seen in the renders: small flick tips on the back hair read as stray marks, not as locks (2 attempts); side hair reads as separate slabs; the collar flaps look like petals; shirt/jacket borders are straight steps along mesh faces (P2 texture should fix); hands are slimmer than drawn.
Blocked by: hair is the hard part: hand-placed clumps give the outline but not the flow. The references also disagree with each other: the tail curls sideways in front/back but hangs straight back in the side view (side view used), and the skirt hem at the sides is higher in front view than in side view (compromise).

## P1 / B: critic -> fixer loop, whole model at once (rounds c1, c2) / 2026-12-12
Result: Partial. OVERALL 5 -> 6, both NOT YET (target: overall >= 8, no region below 7). Bangs (5), back hair (4 -> 5) and skirt (5) barely moved.
Human help: Advised (the user told Claude to stop fixing every part at once and to follow the breakdown sections one by one)
Evidence: `work/p1/review/c1.md`, `c2.md`, `work/p1/snapshots/c1`, `c2`
Blocked by: method. Eight fixes per round spread over the whole body hid faults behind other parts; silhouette IoU stayed at 0.914 -> 0.915 while the look clearly changed, so it cannot judge appearance.

## P1 / B: one part at a time, then assemble / 2026-12-12
Result: Partial (see the c3 entry for the score). All 12 parts were reworked alone against their breakdown drawing, then assembled: 68,834 tris, mean IoU 0.912.
Human help: None after the method change
Evidence: `work/p1/parts/*/sheet.png`, `work/p1/c3/`
Blocked by: nothing hard. Notes:
- Viewing a part alone exposed faults nobody saw before: neck detached from the skull, kinked forehead, slab ears, wrong idea of how the bangs fold.
- Tubes make bad anime hair: the flick at the tip kinks into a hook. Flat leaf-shaped sheets with a bulge work.
- A curl drawn in one view is edge-on in the other. A flat lock has to turn its broad side toward the view it was drawn from, and it then looks like a thin drip from the other view.
- No part was scored by a critic on its own; parts were judged by the same Claude that built them.

## P1 / B: critic round c3, then fixes one part at a time / 2026-12-12
Result: Partial. OVERALL 6.5, NOT YET (face 7, bangs 6.5, side hair 6, back hair 5, ears+horns 7, torso 6.5, arms 6.5, skirt 5, legs 7.5, tail 7.5). Fixes went into render c4 (69,002 tris, mean IoU 0.912).
Human help: None
Evidence: `work/p1/review/c3.md`, `work/p1/c3/`, `work/p1/c4/`
Blocked by: nothing hard. The skirt ruffle took 4 tries in the part-by-part stage: two before c3, then the critic's own recipe (deep sideways-swinging pleats), which made the jagged ends worse, then a rounded hem profile. Deep pleats on a flaring hem always show fins at the silhouette; letting the hem round over and hang down fixed it.

## P1 / B: critic round c4, fixes for round c5 (paused) / 2026-12-12
Result: Partial. c4 scored OVERALL 6, NOT YET (c3 was 6.5). Render c5 is built (67,802 tris, mean IoU 0.909) but NOT scored: the user paused the work near the usage limit, so critic c5 and the blind A/B (c3 vs c5) were stopped.
Human help: None
Evidence: `work/p1/review/c4.md`, `work/p1/c4/`, `work/p1/c5/`, `work/p1/snapshots/c5/`
Blocked by: critic noise. Fresh critics contradict each other (c3: curl the fingers, open the fringe; c4: relax the fingers, close the fringe), so half a point between rounds may mean nothing. Measuring against the reference first was more useful: shoulders were about 2 cm too wide, and the pale/pink hair border was straight where the sheet has three scallops.
Deep skirt pleats were tried again on c4's advice and made jagged ends again; reverted.
Next: score c5 with `docs/p1-critic-brief.md`, run the blind A/B on `work/p1/ab/{A,B}` (key: `work/p1/review/ab_key.json`). If c5 is not above 6.5 and the A/B shows no gain, stop P1-B and go to P2.

## P1 / B: final result of modelling with code / 2026-12-12
Result: Partial. Critic scores by round: 5, 6, 6.5, 6, 6 (target 8 was never reached). Blind A/B: c3 beats c5 slightly, so two rounds brought no gain and the loop was stopped by its own rule.
The final model is a merge of the parts that won: 66,890 tris, mean IoU 0.915, `work/p1/final/`. **The merge itself was not scored by a critic**, only checked by Claude.
Human help: Advised (work part by part)
Evidence: `work/p1/review/c5.md`, `work/p1/ab/`, `work/p1/review/ab_key.json`, `work/p1/final/`, `work/p1/snapshots/final/`
Blocked by: capability. Claude reliably gets proportions, outlines, hard parts and a likeable face (legs 7-7.5, tail 8, horns 7, face 7). It stalls on layered hair (back hair never above 5) and cloth folds (skirt 5-6): shapes whose look depends on many overlapping sheets seen from every side.
Method notes: a blind A/B of two renders was cheaper and more useful than absolute scores, which move about half a point with the critic. Use A/B from round 2 on next time.

## P2 / paint a texture atlas with code / 2026-12-12
Result: Success for the method, Partial for quality. A fresh critic gave the first version OVERALL 6.5, NOT YET (skirt 5, hair / collar / sleeves / tail 6, horns 8). All six of its fixes were applied (`work/p2/r4`); the fixed version was not scored again.
Human help: None
Evidence: `scripts/p2_uv.py`, `scripts/p2_paint.py`, `work/p2/atlas.png` (4096, 2.6 MB), `work/p2/r1..r4`, `work/p2/review/t1.md`
Worked: every texel knows its 3D place, so stitching, folds and borders are drawn in metres and cross UV seams unbroken. Right-hand parts share the left-hand texels. Painted borders repaired faults the mesh could not (shirt edge, pink hair zigzag).
Blocked by: Claude's eye for colour. It painted skirt, sleeves and apron one grey although the sheet uses two (#626262 and #4E4E4E); the critic measured it and was right. Sample colours by region before painting.
Known gaps: the bell clapper is painted but does not show; the hair inside the ear-like locks has no lines.

## P3 / rig, weights, shape keys with code / 2026-12-12
Result: Success. 105 bones (52 in spring chains), 23 shape keys (15 visemes, 3 blinks, happy, 4 expressions from the sheet), 67,106 tris, every vertex weighted with at most 4 bones.
Human help: None
Evidence: `scripts/p3_rig.py`, `work/p3/r1/poses1.png`, `poses2.png` (8 poses x 4 views; the faces there are broken by a bug fixed afterwards), `work/p3/r2/joints.png`, `work/p3/r4/faces.png`
Numbers: 99th percentile edge stretch, worst part per pose: relax 1.53, arms up 1.37, sit 1.84, squat 1.85, walk 1.91, twist 1.78, curled fingers 2.19. No threshold had been set beforehand, so these are a record, not a pass mark.
Worked: weights computed only from position (inverse distance to allowed bones), so layered clothes never drift apart. No hand clean-up was needed, better than predicted.
Bugs found by looking at renders, not by numbers: new shape keys were on by default; the iris sank into the eye white when the eye turned (fixed by fitting the pivot to the eye's curve and sinking the white 4 mm); the lids then followed the sunk surface.
Limits: eyes may turn about 7 degrees only; thighs come out from under the skirt when sitting (colliders in P4 may help).
Blocked by: nothing.

## P4 / Unity assembly, VRM export, veil and face cover / 2026-12-12
Result: Success. AVATAR_CHECK and AVATAR_SETUP pass; Performance Rank on PC = **Good**, the P0 target (68,940 tris, 2 skinned meshes, 3 materials, 115 bones, 5 PhysBones). SDK panel validation and an in-game check are still to come (P5).
Human help: None in this step (the Unity licence and login from P0.5 were reused)
Evidence: `scripts/p4_export.py`, `p4_veil.py`, `p4_unity.sh`, `scripts/unity/*.cs`, `work/p4/avatar.{fbx,vrm}`, `work/p4/r1/accessories.png`, `work/p4/unity2/sheet.png`, `work/p4/mocap_sheet.png`, `mocap_sheet2.png`
Contents: SDK toon shader with outline (lilToon was not needed), five PhysBones with leg and chest colliders, menu with 5 faces and 3 toggles (ears, veil, face cover). The VRM has the faces and the ears but no veil, because VRM has no object toggles.
Found on the way:
- Unity only finds its licence while Unity Hub is open; otherwise batchmode ends with "No valid Unity Editor license found".
- The VRM add-on silently adds an outline modifier, and the FBX exporter then drops every shape key. The import check caught it. Export the FBX first.
- Old log files showed PASS lines from the placeholder after a run that had not started. The script now deletes the log first.
- Default shadow settings made grey cloth black; `_ShadowBoost` .55 fixed it.
Not tested: PhysBone motion, menu toggles and lip sync inside VRChat.
Blocked by: nothing.

## P3 / Rig clean-up (second pass) / 2026-12-12
Result: Success for sleeves, fingers and walking; Partial for the skirt when sitting
Human help: None
Evidence: `scripts/p3_rig.py`, `work/p3/r5` (before), `r6` (rejected skirt), `r7` (final), `work/p3/r7/fix.png`, `work/p6/fingers.png`
Numbers (99th-percentile edge stretch, worst part): curled fingers 2.19 -> 1.28, walking 1.91 -> 1.49, squat 1.85, sit 1.84 (both the hidden hip mesh).
Worked: weighting a limb by soft planes across each joint instead of by distance to the bones. Added 4 shape keys for camera tracking (smile, sad, brows up, brows down).
Failed attempt: making the skirt follow the thighs more (weight .62 -> .85). The hem folded up and stretched 3.3x, because an A-line skirt already leans forward. Reverted.
Still visible: the skirt is short, so the outer thigh shows when sitting; puffed sleeves look wavy in the T-pose only.
Blocked by: linear-blend skinning on a short stiff skirt. PhysBones with leg colliders may help in VRChat (not tested).

## P6a / Web mocap: hands, fingers, gaze, more expressions / 2026-12-12
Result: Success on sample photos and a fake camera; no real person at the webcam yet
Human help: None
Evidence: `web/solver.js`, `main.js`, `live.js`, `work/p6/sheet.png`, `work/p6/fingers.png`
Numbers: pose + face + both hands take 29 ms per frame (median) on the RTX 3050. Pointing and thumbs-up are copied correctly.
Found on the way:
- A person cropped at the waist, the normal webcam view, could throw the avatar to the floor: the guessed hips were upside down. Without visible hips the avatar now stands and turns with the shoulders.
- With default confidence MediaPipe invented a person in a photo with the face behind the arms. Raised to .7; the avatar now rests instead.
- Springs kicked one ear up for a second after loading; they are reset on load and stepped at 60 Hz.
- `npm start` still ran the Python server, the one already known to break the page. It now runs `serve.js`, and `node live.js` tests the real command.
Limits: no hands in the squat clip (0%: small, or behind a kettlebell); a hidden arm is a guess; a blurred person is not detected at all; gaze direction was checked by numbers only.
Blocked by: what one camera can see.

## P6b / Motion capture into VRChat / 2026-12-12
Result: Partial. Face: built, not yet tested in VRChat. Full body: not possible in Desktop mode, so not built.
Human help: None
Evidence: `web/vrchat.js` (102 keys, order checked against the saved docs), `web/serve.js` (/osc/face), `FaceTracking` in `scripts/unity/AvatarBuild.cs`, `work/unity/setup.log` (22 keys mapped, rank still Good)
Worked: 129 OSC packets of the right size reached port 9000 in the live test.
Two ways to drive the face: VRChat's own Selfie Expression (needs VRC+, and also tracks arms and fingers), or the check box on our page (free).
Blocked by: VRChat. Users report that body tracking and its calibration stay off without a headset: https://feedback.vrchat.com/vrchat-ik-20/p/allow-fbt-calibration-in-desktop-mode , https://feedback.vrchat.com/feature-requests/p/fullbody-tracking-in-desktop-mode-with-osc . No official statement was found.

## P5 / Full avatar: Build and Test / 2026-12-12
Result: Partial (the SDK build passed on the first try; nothing checked inside VRChat yet, not uploaded)
Human help: Did it (switched away from the Unity window so the menu could be pressed); still needed: the in-game check and the Private upload
Evidence: work/unity/editor_p5.log (BUILD_AND_TEST PASS at 17:36), LocalLow/VRChat/VRChat/Avatars/avatar.vrca (3.56 MB)
Numbers: SDK panel "Overall Performance Estimate: Good", the same rank as the P4 script reported. No validation error; the other 4 items in the alert list were not read.
Computer use note: background menu presses are refused while Unity is the frontmost window, which it is right after Claude starts it. The SDK login survived an editor restart.
Blocked by: nothing so far.

## P5 / Full avatar in VRChat (version before the second look pass) / 2026-12-12
Result: Success. The user loaded it in VRChat Desktop and reported that it works normally.
Human help: Did it (ran the in-game check)
Evidence: the user's message; no list of what was tried, so lip sync, PhysBones and toggles are not confirmed one by one
User feedback: eyes and mouth had almost no detail, the mouth looked empty in emotes, the skirt was not pleated cloth, and the face cover should be a sheer black veil, not a mouth mask.
Blocked by: nothing.

## P1-B, P2, P3, P4 / Second look pass: whole outfit, eyes, mouth, face veil / 2026-12-12
Result: Success for eyes, mouth, face veil, blouse, bell; Partial for the skirt hem
Human help: Advised (the feedback above)
Evidence: `work/p4/unity6/sheet.png`, `work/p3/v2e/{faces8,joints}.png`, `work/p2/parts/skirt/v.png`, `work/p6/v3`
Critic scores (a fresh critic each round; before -> round 2 -> round 3): eyes 5.5 -> 8 -> 8; mouth 6.5 -> 7 (rounds 2, 3); face veil 1 -> 6.5 -> 7.5; hair veil 5 -> 7 -> 5.5; skirt 4 -> 6 -> 6.5; blouse, bow, belt 7 -> 7.5 -> 8; sleeves, gloves 6.5 -> 6.5 -> 6.5; socks, shoes 7 -> 7 -> 8; whole outfit 6 -> 7, then "overall likeness" 7.5.
After round 3 the hem, veil band, drool, shoulder stitches and face veil tint were changed again. **Those last changes were judged by Claude only.**
Numbers: 69,710 tris in Unity (70,000 is the limit for Good), 2 meshes, 5 materials, 117 bones, 6 PhysBones, rank still **Good**. Worst stretch: sit 1.84, squat 1.85 (hidden hip mesh), twist 1.78, walk 1.49. Web mocap runs with the new VRM: face 6 of 6 frames, pose and hands 5 of 6 (first frame empty).
Worked:
- The mouth as small meshes (cavity, teeth, tongue, drool) that share one painted swatch square.
- One pleat function used by both the mesh and the painter, so painted folds sit on the real folds.
- The face veil on its own bones and PhysBone, in Fade mode.
Failed attempts:
- Skirt hem: straight tabs, then petals, then a side lift that made thin pointed corners. The final hem has rounded lobes, but is still more regular than the hand-drawn ruffles.
- Skirt follows the thighs MORE at the front (weight .62 -> .75): the hem rode up, apron stretch 2.2. LESS (.50): the thigh came through in a squat. Kept .54, where a little still shows at the sock edge.
Still visible: the shoulder stitches are cleaner on the avatar's left than on its right in Unity; the thigh shows when sitting; manic drool hangs in front of the collar.
Not tested: the new version inside VRChat, including the sway of the face veil and the narrower gaze limits.
Blocked by: the triangle budget (a finer hem needs more rings) and Claude's modelling skill for irregular cloth.

## P1-B, P2, P3, P4 / Three more rounds on the parts that were stuck: sleeves, hair veil, skirt / 2026-12-12
Result: Partial. Sleeves and veil gained about half a point to one point; the skirt score did not rise. Stopped by the user's rule (3 rounds).
Human help: Advised (which parts to continue, and when to stop)
Evidence: `work/critic/r4`, `r5`, `r6` (final), `work/p4/unity9`, `work/p3/v6`, `work/p6/v4`
Models: the transcripts show that every fix and every critic so far ran on Opus 5.5, so there was no cheaper model to switch away from.
Critic scores (a fresh critic each round; before -> 1 -> 2 -> 3): sleeves and gloves 6.5 -> 7 -> 7.5 -> 7; hair veil 5.5 -> 6 -> 6 -> 6.5; skirt 6.5 -> 6 -> 6 -> 6. Differences of half a point are within the noise between critics. These three critics also saw stress poses; the one before them did not.
Numbers: 69,834 tris in Unity, 5 materials, 117 bones, rank still **Good**. Web mocap still runs. Worst stretch: squat 1.85, sit 1.84 (hidden hip mesh), walk 1.76 (sleeves; it was 1.49 before the elbow got a sharp corner).
What had kept the scores flat:
- Sleeves: earlier rounds repainted them, but the shape was wrong (a ball on a bent tube). Tracing the outline and the folds from the sheet fixed most of it.
- Veil: two real bugs, not taste. The cloth was inside out (the lining was seen from behind), and the see-through layers were drawn in the wrong order, so the lining covered the front panels. An assert now checks the first one.
- Skirt: the top was pleated evenly from the waist; the sheet has broad smooth panels and a ruffle only at the hem.
Failed attempts on the hem: long tabs with high arches, then a hanging band with half-moon holes. The final hem is one soft wave. Reading the weights from the smooth cone under the pleats made the sitting pose calmer, but not clean.
Still visible: front ruffles crush when sitting, squatting and walking; pointed ruffles at the left and right edge; the back hem looks torn above the tail when sitting (cause not checked; the skirt has no tail weights); soft shine on the veil; rings of folds on the outer side of the arm; faceted shoulder outline.
Mistake on the way: one Unity render used an old model because a failed build was piped into grep and looked like a success. Runs now use `set -o pipefail`.
Blocked by: linear-blend skinning on a short two-layer ruffle, and the triangle budget (166 left).

## P5 / Build and Test of the version after the look passes / 2026-12-12
Result: Partial (BUILD_AND_TEST PASS at 20:21; this version is not checked in VRChat yet, not uploaded)
Human help: Did it (opened the project from Unity Hub and built once at 20:18); still needed: the in-game check
Evidence: work/unity/editor_publish.log, LocalLow/VRChat/VRChat/Avatars/avatar.vrca (4.58 MB), same avatar.fbx as work/p4 (19:26)
Failed first: the menu gave BUILD_AND_TEST FAIL twice for the user, once because Unity was in Play mode, once because the SDK panel was not open and ready.
Publish note: the SDK panel only shows "Build & Publish" when Build Type is "Build & Publish Your Avatar Online"; it was on "Build & Test Your Avatar". The SDK also refuses to publish unless the account is "Allowed to publish avatars" (Authentication tab); that status was not read.
Computer use note: the menu bar works in the background, but clicks inside the SDK panel need the real mouse. The user chose to stay with the menu, so no full-screen control was used.
Blocked by: nothing for the local build.

## Test media credits
- work/p05/video/{thumbs_up,victory,pointing_up,woman_hands}.jpg: MediaPipe sample images
- work/p05/video/squat_raise.webm: "Squat and Frontal Raise", Wikimedia Commons, CC BY-SA 4.0
- work/p05/video/aerobic.webm: "Aerobic Exercises", Wikimedia Commons, CC0
- work/p05/video/portrait.jpg: MediaPipe sample image

## P4 / Hair, veil, ears and tail going through the body / 2026-12-12
Result: Success for the reported fault (hair through the head when walking backward), Partial for the rest. Measured in a Unity simulation, not yet looked at in VRChat.
Human help: Advised (the user saw the fault in VRChat)
Evidence: `work/p5/base` (before), `work/p5/final` (after): `report.txt` and `sheet.png`; `scripts/p5_phys.sh` re-runs it
Real cause, three parts: (1) the head had no collider in VRChat, and the ears collided with nothing; (2) no PhysBone had an end point, so the last bone of every chain neither bent nor collided; (3) the collision radius was 1.5 cm, but the hair mesh hangs up to 8 cm in front of its bones.
Fix: colliders for head, shoulders, bust and a flat wall along the back; end points; radius taken from the mesh; 75-92 % of the player's own movement ignored (was 20-50 %); narrower angle limits. Side locks got their own PhysBones.
Test: 17 movements in play mode (walk and run backward, strafe, spin, nod, shake, tilt, jump, sit, crouch), the real PhysBone code at 60 steps per second, counting cloth vertices more than 4 mm inside the body that were not inside at rest.
Worst count over all movements, before -> after: back hair in head 246 -> 2 (117 -> 4 mm); side locks in head 260 -> 44 (59 -> 11 mm); ears in head 17 -> 0; back hair in torso 801 -> 125 (79 -> 45 mm).
Still visible or not solved: hair brushes the arms (up to 32 mm; arms have no collider because all 8 are used or kept for the rank); the face veil still dips into the chest when looking straight down (76 vertices, 33 mm; it was 49 vertices, 54 mm); hair edges touch the sides of the torso when strafing; the tail can cross a moving shin (no shin colliders); skirt on thighs unchanged. Tail and arms were added to the test later, so they have no "before" number.
Trade-off: hair and tail now react less to walking; they still swing when the head or body turns.
Rank still **Good** (8 PhysBones, 7 colliders, 64 transforms).
Blocked by: the collider and transform limits of rank Good; PhysBones collide bones, not the mesh.

## P5 / Build and Test by command / 2026-12-12
Result: Success (BUILD_AND_TEST PASS at 20:42, editor opened and closed by the script)
Human help: None this time (it uses the login saved in the SDK panel earlier)
Evidence: `scripts/p5_build.sh`, `work/unity/editor_build.log`, `avatar.vrca` 4.58 MB
Works because: `-executeMethod` without `-batchmode` still opens the SDK panel; the method now waits for the saved login instead of failing at once. Earlier notes said the menu had to be pressed by hand; that was wrong.
Bug found on the way: setting the scene up again dropped the avatar's VRChat ID, so a later upload would have made a second avatar. The ID is now kept.
Not tested: uploading by command. Uploads stay with the user.

## P5 / Can this account upload? / 2026-12-12
Result: Failed for now: the SDK reports `canPublishAvatars=False` (login works)
Human help: None (read through the SDK with the saved login)
Evidence: `work/unity/who.log`
Effect: only Build and Test works, and the user has to pick the test avatar again in VRChat every time.
Blocked by: the account's trust rank (New User or higher is needed); it rises by playing.

## Publishing / What may go into a public repo / 2026-12-12
Result: Success (rules read from the publisher's own page, repo limited to what they allow)
Human help: Advised (the user named the game: Drunken Goddess Reflux)
Evidence: https://alliance-arts.co.jp/en/news-detail/2794/ , https://store.steampowered.com/app/4150720/Drunken_Goddess_Reflux/
Found: the character is Femme Soule, designed by odyk. The guidelines allow personal fan works, require saying that it is a fan work, and forbid distributing 3D model data of the characters, costumes and hair included.
Effect: model files, textures, reference art and the four scripts that rebuild the character stay out of git.
Mistake: the same page has official design sheets at 2560 x 1769, with feet, hands and separate clothes. This project used a cropped 1200 x 675 copy and AI-made views instead. Searching the official site first would have removed the biggest reference problem at no cost.
Blocked by: nothing.
