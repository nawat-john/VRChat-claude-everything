# Target spec (P0, 2026-12-12)

Source: VRChat's own docs repo (`vrchat-community/creator-docs`) and `docs.vrchat.com`, unless marked otherwise.
Items marked **unverified** were not confirmed by an official page and must be tested.

## VRChat
| Item | Value | Effect on us |
|---|---|---|
| Unity for creators | **2022.3.22f1** only. Newer versions make uploaded content fail to load | The installed 6000.3.26f1 **cannot** be used. Install 2022.3.22f1 through VCC |
| The game client | Already on Unity 6 (press reports) | Does not change the creator version |
| Build & Test | Works below New User rank. The avatar is visible only to its owner | P0.5 and P5 can pass without any rank |
| Upload | Needs a VRChat account with trust rank **New User** or higher | Human step |
| SDK scripting | Public API: `VRCSdkControlPanel.TryGetBuilder<IVRCSdkAvatarBuilderApi>` then `BuildAndTest(avatar)` | Needs the SDK panel open, so it runs in the open Editor, **not** in `-batchmode`. Scene setup can still be batchmode |
| Rig | Humanoid. Hips, Spine, Chest, Neck, Shoulders, Head, hands and feet mapped. Shoulders and Neck are direct children of Chest. Hips is the ancestor of all | Do **not** add UpperChest |
| Limb order | LowerArm / Hand / LowerLeg / Foot must be the *first* child of their parent | Add twist or prop bones after them |
| Eye bones | Y up, Z forward (in Unity) | Check after FBX import |
| Visemes | 15 blend shapes `vrc.v_sil pp ff th dd kk ch ss nn rr aa e ih oh ou` | `sil` must move one vertex slightly, or Unity deletes the empty shape |

### Performance budget, PC
| Stat | Excellent | **Good (our target)** | Medium | Poor |
|---|---|---|---|---|
| Triangles | 32,000 | **70,000** | 70,000 | 70,000 |
| Texture memory | 40 MB | **75 MB** | 110 MB | 150 MB |
| Skinned meshes | 1 | **2** | 8 | 16 |
| Material slots | 4 | **8** | 16 | 32 |
| Bones | 75 | **150** | 256 | 400 |
| PhysBone components | 4 | **8** | 16 | 32 |
| PhysBone affected transforms | 16 | **64** | 128 | 256 |
| PhysBone colliders | 4 | **8** | 16 | 32 |
| PhysBone collision checks | 32 | **128** | 256 | 512 |

Consequences:
- The veil and the face cover are toggles. With only 2 skinned meshes allowed, the body is mesh 1 and both accessories share mesh 2,
  each hidden with its own shrink blend shape.
- 64 PhysBone transforms is the tightest limit. Plan: tail 10, ear locks 2x4, back hair 4x4, side locks 2x3, skirt 6x2, veil 3x3 = 61.

## Motion capture into VRChat
- **Body, OSC trackers:** `/tracking/trackers/1..8/position` and `/rotation` (3 floats each), plus `head` for alignment.
  Metres, +Y up, left-handed, Euler degrees applied Z, X, Y. Supported: hip, chest, feet, knees, elbows. Sending only hip + feet is often better.
  - Community reports say full-body IK does **not** turn on in desktop mode (several reports, no official statement). P6b therefore sends the face only; full body needs a headset.
- **Face, works on desktop:**
  - Built in: **Selfie Expression** drives the face from a webcam (Tracking & IK > Camera Tracking).
  - Our own sender: `/tracking/face/v1`, one 102-byte OSC blob in Unified Expressions order.
  - Both need the descriptor's Face Tracking section with **Use All Tracking Keys** on.

## VRM and web
| Item | Version found |
|---|---|
| VRM Add-on for Blender | 4.10.5 (2026-11-11), supports up to Blender 5.3, so 5.1 is covered |
| `@pixiv/three-vrm` / `three` | 3.6.1 / 0.187.0 |
| `@mediapipe/tasks-vision` | 1.4.0 |

- VRM 1.0 uses a **T-pose** rest pose. Model in A-pose to match the art, then apply T-pose before export.
- Expression presets: aa ih ou ee oh, blink, blinkLeft, blinkRight, happy, angry, sad, relaxed, surprised, neutral, look*.
- VRM spring bones cover the same chains as PhysBones.

## This PC
Webcam present (USB2.0 HD UVC). VRChat installed and up to date in Steam. VCC missing. Unity 2022.3.22f1 missing.
