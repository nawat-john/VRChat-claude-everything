# VRChat 3D Avatar Limit Test

## Goal
Test how far Claude can go from a character sheet to a **3D avatar** that:
1. loads and moves in **VRChat** (PC), and
2. can be driven by **MediaPipe full-body motion capture** from a single webcam.

A pretty result is not the goal. What we want is **data on which steps work, work partly, or fail, and why**.
This is the follow-up to `D:\Code\live2D` (2D → Live2D, overall 6.5/10). Read its `docs/REPORT.md` and
`.claude/skills/live2d-from-art/SKILL.md` before starting; their lessons are summarised below.

## Character and rights
- **Femme Soule** from the game **Drunken Goddess Reflux** (developed by Alliance Arts and WHO YOU, published by Alliance Arts). Character design: **odyk**. ©Alliance Arts Inc.
- Rules: the publisher's [Fan Content & Streaming Guidelines](https://alliance-arts.co.jp/en/news-detail/2794/), read 2026-12-12. Personal fan works need no permission. The user keeps this **non-commercial**.
  - **Never distribute the 3D model data,** costume and hair included. No `.blend` / `.fbx` / `.vrm` / textures in git, and none of the scripts that rebuild the character (`p1_model.py`, `p2_paint.py`, `p3_rig.py`, `p4_veil.py`). `.gitignore` enforces it.
  - Never repost official art. Never train generative AI on official assets.
  - State clearly, wherever it is shown: "This is an unofficial fan work of Drunken Goddess Reflux", with odyk and ©Alliance Arts Inc.
- Official design sheets (2560 px, feet, hands, separate clothes) are linked on the same page as drawing references. `character-sheet.png` is a cropped 1200 px copy of the first one. Use the official ones for any new work.
- Uploads to VRChat stay **Private**. Never upload to a public avatar world or sell anything. Ask the publisher first if an upload should be seen or copied by others.
- Uploading the art to an outside AI service (approach P1-A cloud) needs the user's OK first, every time.

## Known so far
- **Art:** `character-sheet.png` is 1200x675 RGB with no layers. It has a front view (~640 px tall, face ~90 px wide), a side view,
  4 expression heads and 2 bust views. **The feet are cut off at the bottom and there is no back view.** Lower resolution than the live2D source.
  Design notes: two curled horns, a long dark tail, pink hair with hot-pink lower layer, hair locks that "move like ears" (耳のように動く髪),
  odd eyes (one dark with a "+" pupil, one pink), gothic maid-like dress with corset belt and cross, white gloves, thigh-high socks.
- **Reference priority (reviewed 2026-12-11, crops in `work/review/`):**
  1. `breakdown.png` (1312x1199, AI-made, all 7 sections in one image) is **the authority for shape**.
     Turnaround front / side / back are all ~450 px tall and line up (head, shoulders, sock band, feet within a few px).
     Side view shows the character's left side. Tail comes out on the character's right in both front and back views.
  2. `character-sheet.png` is the authority for **colours, the face and expressions**, and for any detail the breakdown contradicts.
  3. `nun_accessories.png` is used **only** for the nun veil (worn in 3 views) and the face cover (1 small view).
     Its other sections differ from `breakdown.png` and have wrong labels; ignore them.
     The veil is canon: the top-right bust of `character-sheet.png` shows a dark veil with a frilled headband and a zigzag hem band.
- **Known conflicts and the default decisions:**
  - Hair clip on the ear-like locks: 06 draws a cross; the sheet and the side view show a dark notched rectangle → **rectangle**.
  - Apron: 06 draws a light-gray apron with white frill; the turnaround and the sheet show a dark panel → **dark**.
  - Turnaround side view has no arm drawn (it would overlap the body) → mask the arm region out of the side silhouette IoU.
  - Face cover: `nun_accessories.png` draws a mouth mask; the user says it is a **sheer black veil over the face** (as in the sheet's top-right bust) → sheer veil, toggle "FaceVeil".
  - Tail base ruffle (05 only) sits under the skirt and is never visible → optional, build last.
  - 04 mouth shapes are ~10–15 px each → shape guide only; redraw visemes as SVG.
  - Turnaround figures are ~450 px tall (below the 2000 px asked for), face ~55 px wide → fine for silhouettes;
    textures will be flat colours + SVG details rather than projected pixels.
- **Tools on this PC:**
  - Blender 5.1 (`C:\Program Files\Blender Foundation\Blender 5.1\blender.exe`, not on PATH). Fully scriptable headless with `--background --python`.
  - Unity 6000.3.26f1, no active licence. **VRChat needs 2022.3.22f1 (confirmed in P0), so this one cannot be used.**
  - VRChat Creator Companion (VCC): not installed (`winget install VRChat.CreatorCompanion`, the user runs it).
  - VRChat: installed in Steam.
  - Python 3.12 with numpy, opencv, torch (cu126). MediaPipe runs in the browser (`web/`), so the Python package is not needed.
  - GPU: RTX 3050 Laptop, **4 GB VRAM**. Too small for most local image-to-3D models (TRELLIS / Hunyuan3D need 12–24 GB).
- **Image generation:** Claude has no image-generation service here. Extra reference art comes from the user (see `docs/breakdown-request.md`).

## Commands
```
sh scripts/blender.sh scripts/p05_placeholder.py     # any Blender script, headless, project-local config
sh scripts/p1.sh [work/p1/outdir]                     # P1-B model -> renders -> silhouette IoU sheets
sh scripts/p1_part.sh NAME [NAME...]                  # P1-B one part alone -> work/p1/parts/NAME/sheet.png (names: scripts/p1_parts.py)
python scripts/p1_zoom.py PART VIEW a b z0 z1         # zoom of one part next to the references, same scale
sh scripts/p2.sh work/p2/outdir [paint]               # P2 model -> UV -> texture -> renders ("paint" = texture only)
sh scripts/build.sh                                   # all of it: model -> UV -> paint -> rig -> export -> check_vrm, stops at the first failure
sh scripts/p2_part.sh NAME [paint]                    # one painted part -> work/p2/parts/NAME/
sh scripts/blender.sh scripts/p3_rig.py               # P3 rig -> work/p3/rig.blend
sh scripts/blender.sh scripts/p1_render.py [face] work/p3/outdir && python scripts/p3_sheet.py work/p3/outdir   # stress poses and faces
sh scripts/blender.sh scripts/p4_export.py            # P4 -> work/p4/avatar.{blend,fbx,vrm}
sh scripts/p4_unity.sh work/p4/outdir                 # Unity import check, scene setup, rank, previews (Unity Hub open, editor closed)
sh scripts/p5_phys.sh work/p5/outdir                  # does hair / cloth go into the body? 17 movements in Unity play mode (editor closed)
sh scripts/p5_try.sh work/p5/outdir                   # same, after editing Physics() in AvatarBuild.cs; also writes sheet.png
sh scripts/p5_build.sh                                # Build and Test by command, local only (run p4_unity.sh first, editor closed)
python scripts/check_vrm.py work/p05/placeholder.vrm # static VRM check
cd web && npm start                                  # mocap page at http://127.0.0.1:8123/web/ (?vrm=/path ?video=/path)
cd web && npm test                                   # solver, hands, VRChat face payload
cd web && node live.js <video.mjpeg>                 # real command + fake camera + OSC on port 9000 (close VRChat first)
cd web && node capture.js <video> <vrm> <outDir> 3   # headless run over a video, saves frames + stats.json
```
Budgets and VRChat rules: `docs/target-spec.md`. Skeleton and exporters to reuse: `scripts/rig_common.py`.

## Lessons carried from live2D
1. **Survey the target first (P0).** It was the cheapest and most valuable step there.
2. **Prove the whole path with a placeholder before real work (P0.5).** Same idea as "export For SDK 5.0 right after import".
3. **Source resolution sets the quality ceiling.** Ask for better art before cutting corners on it.
4. **Decide one authoritative reference up front.** Switching mid-way cost 2 rounds.
5. **Real pixels beat synthetic fill** for hidden areas.
6. **Critic → fixer loop rules:** a fresh critic every round, judge from images not only numbers, list what counts as gaming
   for every test, fixers get at most 3 attempts per item, stop after 2 rounds with no visible gain.
7. **Open formats let Claude work alone.** In 3D the main tool (Blender) is open and scriptable, so "build it with code"
   is the main path here, not a fallback.

## Rules
- Record every attempt in `LIMITS.md` using the format below, both successes and failures.
- Do not modify files in the VRChat or Steam folders. Copy things into `work/` first.
- Work in small steps. If an approach is stuck more than 3 times, record it and switch approaches.
- Every Blender step is a script in `scripts/` run headless, so it can be re-run. No hand edits in a GUI without logging them.
- Every visual step leaves evidence renders in `work/` (front / side / back ortho, plus a comparison against the sheet).
- Human-only steps (installs, licence/EULA acceptance, logins, uploads) are done or approved by the user. Log them as "Human help".

## Plan

### P0: Survey the targets
- **VRChat:** required Unity + SDK version, Humanoid bone requirements, the 15 viseme shape keys (`vrc.v_sil` … `vrc.v_ou`) and blink,
  Performance Rank limits for PC (tris, materials, bones, PhysBones, skinned meshes), and the trust rank needed to upload avatars.
- **Mocap:** whether VRChat OSC trackers (`/tracking/trackers/1-8`) work in desktop mode or only in VR,
  the VRM 1.0 spec (humanoid, expressions, spring bones), and MediaPipe Tasks (Pose / Hand / Face Landmarker) outputs.
- Output: `docs/target-spec.md` with the budgets (tris, materials, bones, PhysBones, shape keys) every later step must fit.

### P0.5: Smoke test the whole pipeline with a placeholder (do before any real modelling)
- Blender script builds a primitive humanoid: Humanoid-named armature, skinned mesh, viseme + blink shape keys.
- Path 1: FBX → Unity → VRC Avatar Descriptor → SDK build → loads in VRChat (Build & Test or Private upload).
- Path 2: VRM → a small three.js + three-vrm page driven by MediaPipe from the webcam.
- Pass: the placeholder moves in both. Every blocker found here (Unity version, SDK login, rank, exporter add-ons) is logged.

### P1: Model the shape (expected to be the biggest limit)
Try these and compare them on the same tests.
- **B Model with Blender code:** primitives, curves, skin modifier, subdivision, fitted to the front + side silhouettes. Measures Claude's own modelling skill. Main approach.
- **C VRoid Studio through computer use:** body, face and hair in VRoid, exported as VRM. Measures the GUI-tool route (like Cubism Editor). Needs the Claude desktop app and a human install.
- **A Image-to-3D AI:** TripoSR / Hunyuan3D-mini locally (4 GB VRAM may not be enough) or a cloud service (needs user OK). Expect one fused mesh that needs retopology.
- **C2 Hybrid:** best body/face/hair from B or C, plus horns, tail, ear-like hair locks and clothes built with code.
- Tests:
  - **Silhouette IoU:** orthographic renders from cameras matched to the sheet's front and side views vs the sheet figure (numeric).
  - **Critic image:** sheet | render | overlay, per region (head, hair, torso, skirt, legs, horns, tail).
  - Budget: within the P0 tris target.

### P2: Texture and materials
- Project the sheet onto the mesh from the front and side cameras (the 3D form of "cut visible pixels from the real art").
- Hidden areas (back, under hair, under skirt) are filled from the breakdown art if provided, else flat colours sampled from the sheet.
- Eyes and mouth (odd eyes, "+" pupil) drawn as SVG and baked to texture, as in live2D P1-B.
- Shaders: lilToon for VRChat, MToon for VRM.
- Pass: no seams or stretched texels visible in front / side / back / 3-4 renders; a static test that every face has non-empty UVs.

### P3: Rig, weights and shape keys (code only)
- Humanoid armature (Hips … Head, eyes, fingers), auto weights, then weight clean-up by code.
- Extra bone chains for PhysBones: ear-like hair locks, side locks, back hair, tail, skirt, ribbon.
- Shape keys: 15 visemes, blink L/R, and the 4 expressions from the sheet.
- Pass:
  - Stress-pose renders (T-pose, A-pose, arms up, sit, squat, twist, head turn) with no tearing or clipping through the body.
  - Numeric: max edge stretch per pose under a threshold, every vertex weighted, max 4 influences.

### P4: Assemble in Unity and export VRM
- C# editor scripts run in `-batchmode`: import FBX as Humanoid, add VRC Avatar Descriptor (viewpoint, visemes, eye look),
  PhysBones, Expressions Menu + Parameters + FX controller for the 4 expressions, the ear-like hair motion,
  and toggles for the nun veil (with its own PhysBones) and the face cover.
- VRM 1.0 export with the VRM Add-on for Blender: expressions mapped, spring bones on the same chains.
- Pass: SDK validation has no errors, Performance Rank at or above the P0 target, VRM opens in a viewer.

### P5: Into VRChat
- Build & Test, then Private upload. The user logs in and presses upload.
- Pass: the avatar loads, visemes and blink work, PhysBones move, expressions menu works.

### P6: MediaPipe full-body mocap
- **6a Web:** MediaPipe Pose + Hand + Face Landmarker → bone rotations (Kalidokit-style solver) → VRM in three.js.
  Face blendshapes (52, ARKit names) mapped to VRM expressions.
- **6b VRChat:** the same solver sends hip, chest, knee and foot trackers to VRChat through OSC (if P0 says it works in the user's mode).
- Leave calibration knobs, not fixed constants: body scale, floor height, yaw offset, One-Euro filter min-cutoff / beta.
- Pass: walking in place, squatting, raising arms and turning are recognisable in 6a; in 6b the avatar's legs follow.
  Log jitter and depth errors as limits of a single camera.

## Predictions (fill in the real scores at the end)
Real scores so far are Claude's own unless marked "critic".

| Step | Expected (0–10, on its own) | Expected blocker | Real |
|---|---|---|---|
| P0 survey, P4 config, P6 code | 8–9 | – | 9 |
| P3 rig and shape keys | 7 | shoulder / hip weights | 7.5 (skirt when sitting) |
| P1-B model with code | 4–5 | anime hair, face likeness | 7.5 (critic, whole look; weakest parts after 3 more rounds: sleeves 7, veil 6.5, skirt 6) |
| P1-C VRoid via computer use | 6 | GUI tool limits, human install | not tried |
| P2 textures | 5–6 | no back view, low-res sheet | 7.5 (critic, whole look; eyes 8) |
| P5 upload | 5 | rank, login, upload click by human | 9 (works in VRChat per the user; the second look pass still needs a new Build and Test) |
| P6 tracking quality | 5–6 | no depth from one camera, leg jitter | 7 in the web page; no full body in VRChat Desktop |

## Open questions for the user
- When the VRChat account's rank allows uploads: upload Private, or ask the publisher first? (Desktop player; no upload right on 2026-12-12.)
- OK to use computer use with VRoid Studio (P1-C), and to send the art to a cloud image-to-3D service (P1-A)?

## LIMITS.md format
```
## <phase> / <method> / <date>
Result: Success | Partial | Failed
Human help: None | Advised | Did it
Evidence: <files or images>
Blocked by: <the real cause, e.g. tools, capability, license or not enough data>
```

## Folder layout
```
README.md             public front page with examples and credits
character-sheet.png   original design art (do not modify)
breakdown.png         main AI-made breakdown: turnaround, hair, head, eyes/mouth, horns/tail, outfit, base body
nun_accessories.png   variant sheet, used only for the nun veil and face cover
CLAUDE.md             this file
LIMITS.md             results log
docs/                 REPORT.md (journey and lessons), specs, requests, images for the README
.claude/skills/       avatar3d-from-art: the method as a skill
scripts/              Blender / Python / C# scripts
web/                  MediaPipe -> VRM page (P6a) and its tests
work/                 generated meshes, renders, Unity project, exports
```
