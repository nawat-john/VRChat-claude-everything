// Editor script for the VRChat project (Unity 2022.3.22f1 + VRChat Avatars SDK 3.10).
// Scene setup: Unity.exe -batchmode -quit -projectPath P -executeMethod AvatarBuild.Setup -fbx Assets/x.fbx
// Build & Test: open the project, sign in to the VRChat SDK panel, then menu "Limit Test > Build and Test".
using System;
using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEditor.Animations;
using UnityEditor.SceneManagement;
using UnityEngine;
using VRC.SDK3.Avatars.Components;
using VRC.SDK3.Avatars.ScriptableObjects;
using VRC.Dynamics;
using VRC.SDK3.Dynamics.PhysBone.Components;
using VRC.SDK3A.Editor;
using VRC.SDKBase;
using VRC.SDKBase.Validation.Performance;
using VRC.SDKBase.Validation.Performance.Stats;

public static class AvatarBuild
{
    const string ScenePath = "Assets/Avatar.unity";

    public static void Setup()
    {
        var args = Environment.GetCommandLineArgs();
        var path = args[Array.IndexOf(args, "-fbx") + 1];
        AvatarImport.SetHumanoid(path);
        string id = null; // the avatar's VRChat ID lives in the scene; keep it, or every upload would become a new avatar
        if (System.IO.File.Exists(ScenePath)) { EditorSceneManager.OpenScene(ScenePath); id = UnityEngine.Object.FindObjectOfType<VRC.Core.PipelineManager>()?.blueprintId; }
        var scene = EditorSceneManager.NewScene(NewSceneSetup.DefaultGameObjects, NewSceneMode.Single);
        var go = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(path));
        Configure(go);
        if (!string.IsNullOrEmpty(id)) { go.GetComponent<VRC.Core.PipelineManager>().blueprintId = id; Debug.Log("AVATAR_ID kept"); }
        if (!EditorSceneManager.SaveScene(scene, ScenePath)) throw new Exception("scene not saved");
        Debug.Log("AVATAR_SETUP PASS " + ScenePath);
    }

    static void Configure(GameObject go)
    {
        var anim = go.GetComponent<Animator>();
        Transform B(HumanBodyBones b) => anim.GetBoneTransform(b);
        // The body is the mesh that carries the visemes; accessories are separate meshes.
        var face = go.GetComponentsInChildren<SkinnedMeshRenderer>().First(r => r.sharedMesh.GetBlendShapeIndex("vrc.v_aa") >= 0);

        var d = go.AddComponent<VRCAvatarDescriptor>();
        UnityEngine.Object.DestroyImmediate(Editor.CreateEditor(d)); // the SDK fills in default playable layers when its inspector opens

        Transform le = B(HumanBodyBones.LeftEye), re = B(HumanBodyBones.RightEye);
        d.ViewPosition = go.transform.InverseTransformPoint((le.position + re.position) / 2) + new Vector3(0, 0, .03f);
        d.lipSync = VRC_AvatarDescriptor.LipSyncStyle.VisemeBlendShape;
        d.VisemeSkinnedMesh = face;
        d.VisemeBlendShapes = AvatarImport.Visemes; // same order as VRC_AvatarDescriptor.Viseme

        // Rotations are local to each eye's parent; the axes are world axes while the avatar faces +Z.
        VRCAvatarDescriptor.CustomEyeLookSettings.EyeRotations Look(float pitch, float yaw)
        {
            // an eye turns less toward the nose, where the white is narrow
            Quaternion L(Transform t, int outward) => Quaternion.Inverse(t.parent.rotation) * Quaternion.Euler(pitch, yaw * outward < 0 ? yaw * .55f : yaw, 0) * t.rotation;
            return new VRCAvatarDescriptor.CustomEyeLookSettings.EyeRotations { linked = yaw == 0, left = L(le, -1), right = L(re, 1) };
        }
        d.enableEyeLook = true;
        var eyes = d.customEyeLookSettings;
        eyes.leftEye = le; eyes.rightEye = re;
        eyes.eyesLookingStraight = Look(0, 0);
        eyes.eyesLookingUp = Look(-6, 0); eyes.eyesLookingDown = Look(4.5f, 0); // the iris leaves the white beyond about 7 degrees
        eyes.eyesLookingLeft = Look(0, -7); eyes.eyesLookingRight = Look(0, 7);
        eyes.eyelidType = VRCAvatarDescriptor.EyelidType.Blendshapes;
        eyes.eyelidsSkinnedMesh = face;
        eyes.eyelidsBlendshapes = new[] { face.sharedMesh.GetBlendShapeIndex("blink"), -1, -1 };
        d.customEyeLookSettings = eyes;

        if (face.sharedMesh.GetBlendShapeIndex("trk_smile") >= 0) FaceTracking(d, face);
        Materials(go);
        Physics(go, B);
        if (face.sharedMesh.GetBlendShapeIndex("exp_daze") >= 0) Expressions(d, face, go.GetComponentsInChildren<SkinnedMeshRenderer>().FirstOrDefault(r => r.name == "Accessories"));

        if (!go.GetComponent<VRC.Core.PipelineManager>()) go.AddComponent<VRC.Core.PipelineManager>();
        EditorUtility.SetDirty(go);

        var stats = new AvatarPerformanceStats(false);
        AvatarPerformance.CalculatePerformanceStats(go.name, go, stats, false);
        foreach (AvatarPerformanceCategory c in Enum.GetValues(typeof(AvatarPerformanceCategory)))
            if (c != AvatarPerformanceCategory.None && c != AvatarPerformanceCategory.AvatarPerformanceCategoryCount)
                Debug.Log($"PERF {c}: {stats.GetPerformanceRatingForCategory(c)}");
    }

    /// Native face tracking (VRChat's own Selfie Expression webcam mode, or web/ over OSC). Visemes and blinks go through the same
    /// system, so voice and camera never fight over one blend shape. The eyes keep turning by bone.
    static void FaceTracking(VRCAvatarDescriptor d, SkinnedMeshRenderer face)
    {
        var map = new Dictionary<string, (string shape, float gain)> {
            ["EyeClosedLeft"] = ("blink_L", 1), ["EyeClosedRight"] = ("blink_R", 1), ["JawOpen"] = ("vrc.v_aa", 1.5f), ["TongueOut"] = ("vrc.v_th", 1),
            ["BrowInnerUpLeft"] = ("trk_brow_up", 1), ["BrowInnerUpRight"] = ("trk_brow_up", 1), ["BrowOuterUpLeft"] = ("trk_brow_up", 1), ["BrowOuterUpRight"] = ("trk_brow_up", 1),
            ["BrowLowererLeft"] = ("trk_brow_down", 1), ["BrowLowererRight"] = ("trk_brow_down", 1),
            ["MouthCornerPullLeft"] = ("trk_smile", 1), ["MouthCornerPullRight"] = ("trk_smile", 1), ["MouthFrownLeft"] = ("trk_sad", 1), ["MouthFrownRight"] = ("trk_sad", 1) };
        foreach (var side in new[] { "UpperLeft", "UpperRight", "LowerLeft", "LowerRight" }) { map["LipPucker" + side] = ("vrc.v_ou", 1); map["LipFunnel" + side] = ("vrc.v_oh", 1); }
        int n = (int)VRCAvatarDescriptor.FaceTrackingKey.Max;
        var set = new VRCAvatarDescriptor.FaceTrackingBlendshapesSet { setName = "Face", setWeight = 1, faceTrackingBlendshapeNames = Enumerable.Repeat("", n).ToArray(), faceTrackingBlendshapeMultipliers = Enumerable.Repeat(1f, n).ToArray(),
            visemeBlendshapeNames = AvatarImport.Visemes.ToArray(), visemeBlendshapeMultipliers = Enumerable.Repeat(1f, AvatarImport.Visemes.Length).ToArray() };
        foreach (var kv in map)
        {
            int i = (int)Enum.Parse(typeof(VRCAvatarDescriptor.FaceTrackingKey), kv.Key);
            set.faceTrackingBlendshapeNames[i] = kv.Value.shape; set.faceTrackingBlendshapeMultipliers[i] = kv.Value.gain;
        }
        foreach (var name in set.faceTrackingBlendshapeNames.Concat(set.visemeBlendshapeNames)) if (name != "" && face.sharedMesh.GetBlendShapeIndex(name) < 0) throw new Exception("no blend shape " + name);
        d.enableFaceTracking = d.useAllTrackingKeys = true;
        d.faceTrackingMeshes = new List<SkinnedMeshRenderer> { face };
        d.faceTrackingBlendshapesSetList = new List<VRCAvatarDescriptor.FaceTrackingBlendshapesSet> { set };
        d.lipSync = VRC_AvatarDescriptor.LipSyncStyle.VisemeBlendShapeFaceTracking;
        d.visemeDampenMode = VRCAvatarDescriptor.VisemeDampenMode.DampenVisemes; d.visemeDampenAmount = .7f;
        var eyes = d.customEyeLookSettings; eyes.eyelidType = VRCAvatarDescriptor.EyelidType.FaceTracking;
        eyes.eyeGazeMode = VRCAvatarDescriptor.CustomEyeLookSettings.EyeGazeMode.BoneRotation; d.customEyeLookSettings = eyes;
        Debug.Log($"FACE_TRACKING {map.Count} of {n} keys mapped");
    }

    /// Toon shader that ships with the SDK. Materials whose textures are absent (the placeholder) keep their import settings.
    static void Materials(GameObject go)
    {
        var slots = new[] { (name: "body", tex: "atlas", shade: "ShadowRampToon2Band", line: true), (name: "face_flat", tex: "atlas", shade: "ShadowRampFlat", line: false), (name: "veil", tex: "veil", shade: "", line: false), (name: "fx", tex: "fx", shade: "", line: false) };
        var made = new Dictionary<string, Material>();
        foreach (var s in slots)
        {
            var path = $"Assets/{s.tex}.png";
            if (!(AssetImporter.GetAtPath(path) is TextureImporter imp)) continue;
            imp.maxTextureSize = 4096; imp.streamingMipmaps = true; imp.textureCompression = TextureImporterCompression.CompressedHQ; imp.alphaIsTransparency = s.shade == ""; imp.SaveAndReimport();
            if (s.shade == "") // see-through cloth and blush: the built-in Standard shader in Fade mode, so it follows the world's light
            {
                var see = new Material(Shader.Find("Standard")) { name = s.name, mainTexture = AssetDatabase.LoadAssetAtPath<Texture2D>(path), renderQueue = s.name == "fx" ? 3001 : 3000 };
                see.SetOverrideTag("RenderType", "Transparent"); see.SetFloat("_Mode", 2); see.SetInt("_SrcBlend", 5); see.SetInt("_DstBlend", 10); see.SetInt("_ZWrite", 0); see.EnableKeyword("_ALPHABLEND_ON");
                see.SetFloat("_Glossiness", 0); see.SetFloat("_SpecularHighlights", 0); see.SetFloat("_GlossyReflections", 0); see.EnableKeyword("_SPECULARHIGHLIGHTS_OFF"); see.EnableKeyword("_GLOSSYREFLECTIONS_OFF");
                see.EnableKeyword("_EMISSION"); see.SetTexture("_EmissionMap", see.mainTexture); see.SetColor("_EmissionColor", Color.white * .4f); see.globalIlluminationFlags = MaterialGlobalIlluminationFlags.BakedEmissive; // keeps the drawn band readable on the shaded side
                AssetDatabase.CreateAsset(see, $"Assets/{s.name}.mat"); made[s.name] = see; continue;
            }
            var m = new Material(Shader.Find("VRChat/Mobile/Toon Standard" + (s.line ? " (Outline)" : ""))) { name = s.name };
            m.SetTexture("_MainTex", AssetDatabase.LoadAssetAtPath<Texture2D>(path));
            m.SetTexture("_Ramp", Resources.Load<Texture2D>("VRChat/" + s.shade));
            m.SetFloat("_ShadowBoost", .55f); m.SetFloat("_ShadowAlbedo", .35f); m.SetFloat("_MinBrightness", .05f); m.SetFloat("_MetallicStrength", 0); m.SetFloat("_GlossStrength", 0); m.SetFloat("_Reflectance", 0); m.SetFloat("_RimIntensity", 0); m.SetFloat("_MatcapStrength", 0);
            m.SetInt("_Culling", s.name == "face_flat" ? 2 : 0);
            if (s.line) { m.SetFloat("_OutlineThickness", OutlineThickness); m.SetColor("_OutlineColor", new Color(.14f, .12f, .14f)); }
            AssetDatabase.CreateAsset(m, $"Assets/{s.name}.mat"); made[s.name] = m;
        }
        foreach (var r in go.GetComponentsInChildren<SkinnedMeshRenderer>())
        {
            r.sharedMaterials = r.sharedMaterials.Select(m => m && made.TryGetValue(m.name, out var n) ? n : m).ToArray();
            r.localBounds = new Bounds(r.localBounds.center, Vector3.Max(r.localBounds.size, Vector3.one * 1.2f)); // veil and tail may swing outside the rest pose
        }
    }

    const float OutlineThickness = .11f; // centimetres

    /// One PhysBone per bone group (rig: p3_rig.py), so the avatar stays inside 8 components / 64 transforms.
    static void Physics(GameObject go, Func<HumanBodyBones, Transform> B)
    {
        var all = go.GetComponentsInChildren<Transform>().GroupBy(t => t.name).ToDictionary(g => g.Key, g => g.First());
        VRCPhysBoneCollider Capsule(HumanBodyBones bone, float radius, float from, float to, Transform end)
        {
            var t = B(bone); var c = t.gameObject.AddComponent<VRCPhysBoneCollider>(); var v = t.InverseTransformPoint(end.position); var k = t.lossyScale.x;
            c.shapeType = VRCPhysBoneColliderBase.ShapeType.Capsule; c.radius = radius / k; c.height = v.magnitude * (to - from) + 2 * radius / k;
            c.position = v * ((from + to) / 2); c.rotation = Quaternion.FromToRotation(Vector3.up, v); return c;
        }
        if (!all.ContainsKey("SkirtRoot")) { var t = all["Tail1"].gameObject.AddComponent<VRCPhysBone>(); t.pull = .2f; t.spring = .5f; t.gravity = .1f; return; }
        var legs = new List<VRCPhysBoneColliderBase> { Capsule(HumanBodyBones.LeftUpperLeg, .058f, .05f, .95f, B(HumanBodyBones.LeftLowerLeg)), Capsule(HumanBodyBones.RightUpperLeg, .058f, .05f, .95f, B(HumanBodyBones.RightLowerLeg)) };
        // Body shapes the hair and cloth slide over. Points are in avatar space (x right, y up, z forward), sizes in metres, read off the model.
        VRCPhysBoneColliderBase Ball(HumanBodyBones bone, float y, float z, float radius, float width = 0)
        {
            var t = B(bone); var c = t.gameObject.AddComponent<VRCPhysBoneCollider>(); var k = t.lossyScale.x;
            c.shapeType = width > 0 ? VRCPhysBoneColliderBase.ShapeType.Capsule : VRCPhysBoneColliderBase.ShapeType.Sphere; c.radius = radius / k; c.height = (width + 2 * radius) / k;
            c.position = t.InverseTransformPoint(go.transform.TransformPoint(new Vector3(0, y, z))); c.rotation = Quaternion.Inverse(t.rotation) * go.transform.rotation * Quaternion.Euler(0, 0, 90); return c;
        }
        var head = Ball(HumanBodyBones.Head, 1.365f, .004f, .090f);
        var shoulders = Ball(HumanBodyBones.Chest, 1.150f, .002f, .058f, .10f);
        var bust = Ball(HumanBodyBones.Chest, 1.125f, .048f, .080f);
        var back = Ball(HumanBodyBones.Chest, 1.10f, -.062f, 0); back.shapeType = VRCPhysBoneColliderBase.ShapeType.Plane; // a wall along the back: long hair and veil stay behind it
        back.rotation = Quaternion.Inverse(back.transform.rotation) * go.transform.rotation * Quaternion.Euler(-90, 0, 0);
        var ground = go.AddComponent<VRCPhysBoneCollider>(); ground.shapeType = VRCPhysBoneColliderBase.ShapeType.Plane; // faces local +Y, at the avatar's feet
        List<VRCPhysBoneColliderBase> Hit(params VRCPhysBoneColliderBase[] c) => c.ToList();
        // "still" is how much of the player's own walking is ignored: without it, walking backward blows everything through the body.
        // radius is the thickness of the cloth or hair around its bone. Rank Good allows 8 components, 64 transforms, 8 colliders, 128 checks.
        //        root        pull  spring gravity stiff still radius maxAngle colliders
        foreach (var (root, pull, spring, gravity, stiff, still, radius, angle, hit) in new[] {
            ("Tail1",      .20f, .40f, .05f, .15f, .90f, .035f,  20f, Hit(ground, legs[0], legs[1])),
            ("EarRoot",    .35f, .45f, .03f, .25f, .80f, .022f,  20f, Hit(head)),
            ("HairRoot",   .25f, .30f, .08f, .20f, .85f, .075f,  20f, Hit(head, back)),
            ("SideL1",     .40f, .30f, .08f, .35f, .90f, .032f,  12f, Hit(head, shoulders, bust)),
            ("SideR1",     .40f, .30f, .08f, .35f, .90f, .032f,  12f, Hit(head, shoulders, bust)),
            ("SkirtRoot",  .35f, .30f, .05f, .20f, .75f, .020f,  45f, legs),
            ("VeilRoot",   .25f, .30f, .08f, .20f, .85f, .055f,  20f, Hit(back)),
            ("VeilF1",     .45f, .30f, .10f, .30f, .92f, .015f,  30f, Hit(head, bust)) })
        {
            var p = all[root].gameObject.AddComponent<VRCPhysBone>();
            p.version = VRCPhysBoneBase.Version.Version_1_1; p.rootTransform = all[root]; p.multiChildType = VRCPhysBoneBase.MultiChildType.Ignore;
            p.pull = pull; p.spring = spring; p.gravity = gravity; p.gravityFalloff = 1; p.stiffness = stiff; p.immobileType = VRCPhysBoneBase.ImmobileType.World; p.immobile = still; p.radius = radius;
            p.limitType = VRCPhysBoneBase.LimitType.Angle; p.maxAngleX = angle; p.colliders = hit;
            var leaf = all[root]; while (leaf.childCount > 0) leaf = leaf.GetChild(leaf.childCount - 1);
            p.endpointPosition = leaf.localPosition; // without an end point the last bone of every chain neither bends nor collides
            if (root == "HairRoot") p.ignoreTransforms = new List<Transform> { all["SideL1"], all["SideR1"] };
        }
    }

    /// FX controller, parameters and menu: five faces (one at a time) plus ears, veil and face veil.
    static void Expressions(VRCAvatarDescriptor d, SkinnedMeshRenderer face, SkinnedMeshRenderer extra)
    {
        string[] faces = { "exp_daze", "exp_smirk", "exp_bored", "exp_manic", "happy" }, labels = { "Daze", "Smirk", "Bored", "Manic", "Smile" };
        AssetDatabase.DeleteAsset("Assets/FX.controller");
        var fx = AnimatorController.CreateAnimatorControllerAtPath("Assets/FX.controller");
        string Path(Component r) => AnimationUtility.CalculateTransformPath(r.transform, d.transform);
        AnimationClip Clip(string name, SkinnedMeshRenderer r, params (string key, float value)[] keys)
        {
            var c = new AnimationClip { name = name };
            foreach (var (key, value) in keys)
            {
                if (r.sharedMesh.GetBlendShapeIndex(key) < 0) throw new Exception("no blend shape " + key);
                c.SetCurve(Path(r), typeof(SkinnedMeshRenderer), "blendShape." + key, AnimationCurve.Constant(0, 1 / 60f, value));
            }
            AssetDatabase.AddObjectToAsset(c, fx); return c;
        }
        AnimatorStateMachine Layer(string name)
        {
            var sm = new AnimatorStateMachine { name = name, hideFlags = HideFlags.HideInHierarchy }; AssetDatabase.AddObjectToAsset(sm, fx);
            fx.AddLayer(new AnimatorControllerLayer { name = name, defaultWeight = 1, stateMachine = sm }); return sm;
        }
        void Go(AnimatorStateMachine sm, AnimatorState to, AnimatorConditionMode mode, float value, string param)
        {
            var t = sm.AddAnyStateTransition(to); t.hasExitTime = false; t.duration = .12f; t.canTransitionToSelf = false; t.AddCondition(mode, value, param);
        }

        fx.AddParameter("Face", AnimatorControllerParameterType.Int);
        var fl = Layer("Face");
        for (int i = 0; i <= faces.Length; i++)
        {
            var st = fl.AddState(i == 0 ? "Neutral" : labels[i - 1]);
            st.motion = Clip(st.name, face, faces.Select((f, k) => (f, k == i - 1 ? 100f : 0f)).ToArray());
            var tc = st.AddStateMachineBehaviour<VRCAnimatorTrackingControl>(); // a held face stops blinking and lip sync, or both would be added on top
            tc.trackingEyes = tc.trackingMouth = i == 0 ? VRC_AnimatorTrackingControl.TrackingType.Tracking : VRC_AnimatorTrackingControl.TrackingType.Animation;
            Go(fl, st, AnimatorConditionMode.Equals, i, "Face");
        }
        var toggles = new[] { (name: "Ears", r: face, key: "ears_up", off: 0f), (name: "Veil", r: extra, key: "veil_off", off: 100f), (name: "FaceVeil", r: extra, key: "face_veil_off", off: 100f) };
        foreach (var t in toggles)
        {
            fx.AddParameter(t.name, AnimatorControllerParameterType.Bool);
            var sm = Layer(t.name); var off = sm.AddState("Off"); var on = sm.AddState("On");
            off.motion = Clip(t.name + "Off", t.r, (t.key, t.off)); on.motion = Clip(t.name + "On", t.r, (t.key, 100 - t.off));
            Go(sm, on, AnimatorConditionMode.If, 0, t.name); Go(sm, off, AnimatorConditionMode.IfNot, 0, t.name);
            t.r.SetBlendShapeWeight(t.r.sharedMesh.GetBlendShapeIndex(t.key), t.off);
        }

        var ps = ScriptableObject.CreateInstance<VRCExpressionParameters>();
        ps.parameters = toggles.Select(t => new VRCExpressionParameters.Parameter { name = t.name, valueType = VRCExpressionParameters.ValueType.Bool, saved = true, networkSynced = true })
            .Prepend(new VRCExpressionParameters.Parameter { name = "Face", valueType = VRCExpressionParameters.ValueType.Int, saved = false, networkSynced = true }).ToArray();
        AssetDatabase.CreateAsset(ps, "Assets/Parameters.asset");
        var menu = ScriptableObject.CreateInstance<VRCExpressionsMenu>();
        VRCExpressionsMenu.Control Toggle(string label, string param, float value) => new VRCExpressionsMenu.Control { name = label, type = VRCExpressionsMenu.Control.ControlType.Toggle, parameter = new VRCExpressionsMenu.Control.Parameter { name = param }, value = value };
        menu.controls = labels.Select((l, i) => Toggle(l, "Face", i + 1)).Concat(toggles.Select(t => Toggle(t.name, t.name, 1))).ToList();
        AssetDatabase.CreateAsset(menu, "Assets/Menu.asset");

        d.customExpressions = true; d.expressionsMenu = menu; d.expressionParameters = ps; d.customizeAnimationLayers = true;
        int n = Array.FindIndex(d.baseAnimationLayers, l => l.type == VRCAvatarDescriptor.AnimLayerType.FX);
        d.baseAnimationLayers[n].isDefault = false; d.baseAnimationLayers[n].animatorController = fx;
        AssetDatabase.SaveAssets();
    }

    /// Renders the scene from a few angles, so the shaders can be judged without opening the editor. Needs -batchmode without -nographics.
    public static void Preview()
    {
        var args = Environment.GetCommandLineArgs(); var dir = args[Array.IndexOf(args, "-out") + 1]; System.IO.Directory.CreateDirectory(dir);
        EditorSceneManager.OpenScene(ScenePath);
        var go = UnityEngine.Object.FindObjectOfType<VRCAvatarDescriptor>().gameObject; var cam = new GameObject("cam").AddComponent<Camera>();
        cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = new Color(.75f, .78f, .82f); cam.fieldOfView = 20; cam.nearClipPlane = .05f;
        var rt = new RenderTexture(900, 1000, 24) { antiAliasing = 8 }; cam.targetTexture = rt; var tex = new Texture2D(900, 1000, TextureFormat.RGB24, false);
        void Shot(string name, float yaw, float y, float dist)
        {
            cam.transform.position = new Vector3(0, y, 0) + Quaternion.Euler(0, yaw, 0) * Vector3.forward * dist; cam.transform.LookAt(new Vector3(0, y, 0)); cam.Render();
            RenderTexture.active = rt; tex.ReadPixels(new Rect(0, 0, 900, 1000), 0, 0); System.IO.File.WriteAllBytes($"{dir}/{name}.png", tex.EncodeToPNG());
        }
        var sun = UnityEngine.Object.FindObjectOfType<Light>(); sun.color = Color.white;
        Shot("backlit", 20, .76f, 4.8f); // the new-scene sun stands behind an avatar that faces +Z: the hard case
        sun.transform.rotation = Quaternion.Euler(40, 200, 0);
        Shot("front", 0, .76f, 4.8f); Shot("q", 35, .76f, 4.8f); Shot("back", 150, .76f, 4.8f); Shot("head", 15, 1.32f, 1.7f);
        var acc = go.GetComponentsInChildren<SkinnedMeshRenderer>().FirstOrDefault(r => r.name == "Accessories");
        if (acc) { 
            for (int i = 0; i < acc.sharedMesh.blendShapeCount; i++) acc.SetBlendShapeWeight(i, 0);
            var baked = new Mesh(); acc.BakeMesh(baked, true); var still = new GameObject("still", typeof(MeshFilter), typeof(MeshRenderer)); // skinning is not refreshed within one batchmode frame
            still.transform.SetPositionAndRotation(acc.transform.position, acc.transform.rotation); still.transform.localScale = acc.transform.lossyScale;
            still.GetComponent<MeshFilter>().sharedMesh = baked; still.GetComponent<MeshRenderer>().sharedMaterials = acc.sharedMaterials; acc.enabled = false;
            Shot("veil", 25, 1.2f, 3f); Shot("veil_back", 160, 1.2f, 3f); }
        Debug.Log("PREVIEW PASS " + dir);
    }

    [MenuItem("Limit Test/Build and Test")]
    public static async void BuildAndTest()
    {
        bool command = Environment.GetCommandLineArgs().Contains("AvatarBuild.BuildAndTest"); int code = 1; // scripts/p5_build.sh: close the editor afterwards
        try
        {
            EditorSceneManager.OpenScene(ScenePath);
            EditorApplication.ExecuteMenuItem("VRChat SDK/Show Control Panel");
            IVRCSdkAvatarBuilderApi builder = null; // a panel that has just opened needs a few seconds to sign in with the saved login
            for (int i = 0; i < 90 && !(VRC.Core.APIUser.IsLoggedIn && VRCSdkControlPanel.TryGetBuilder(out builder)); i++) await System.Threading.Tasks.Task.Delay(1000);
            if (builder == null)
                throw new Exception("SDK panel is not ready. Open VRChat SDK > Show Control Panel, sign in, and try again.");
            await builder.BuildAndTest(UnityEngine.Object.FindObjectOfType<VRCAvatarDescriptor>().gameObject);
            Debug.Log("BUILD_AND_TEST PASS: look under Avatars > Other in VRChat"); code = 0;
        }
        catch (Exception e) { Debug.LogError("BUILD_AND_TEST FAIL " + e); }
        if (command) EditorApplication.Exit(code);
    }
}
