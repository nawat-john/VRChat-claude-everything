// Editor script (Unity 2022.3 or newer): import an FBX as Humanoid and check it against docs/target-spec.md.
// Unity.exe -batchmode -quit -projectPath P -executeMethod AvatarImport.Check -fbx Assets/x.fbx
using System;
using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEngine;

public static class AvatarImport
{
    public static readonly string[] Visemes = "sil pp ff th dd kk ch ss nn rr aa e ih oh ou".Split(' ').Select(v => "vrc.v_" + v).ToArray();

    /// Humanoid mapping by name: rig_common.py names bones after HumanBodyBones, fingers without spaces.
    public static void SetHumanoid(string path)
    {
        var imp = (ModelImporter)AssetImporter.GetAtPath(path);
        imp.animationType = ModelImporterAnimationType.Human;
        imp.avatarSetup = ModelImporterAvatarSetup.CreateFromThisModel;
        imp.importBlendShapes = true;
        imp.importBlendShapeNormals = ModelImporterNormals.None; // the SDK rejects Calculate, and toon shading does not need them
        imp.isReadable = true; // the VRChat SDK requires Read/Write on avatar meshes
        // Import once before mapping: without a stored skeleton Unity ignores part of our mapping (Chest comes back empty).
        imp.SaveAndReimport();
        var names = new HashSet<string>(AssetDatabase.LoadAssetAtPath<GameObject>(path).GetComponentsInChildren<Transform>(true).Select(t => t.name));
        var desc = imp.humanDescription;
        desc.human = HumanTrait.BoneName.Select(h => new HumanBone { humanName = h, boneName = h.Replace(" ", ""), limit = new HumanLimit { useDefaultValues = true } })
            .Where(b => names.Contains(b.boneName)).ToArray();
        imp.humanDescription = desc;
        imp.SaveAndReimport();
    }

    public static void Check()
    {
        var args = Environment.GetCommandLineArgs();
        var path = args[Array.IndexOf(args, "-fbx") + 1];
        SetHumanoid(path);
        var go = UnityEngine.Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(path));
        var anim = go.GetComponent<Animator>();
        var errors = new List<string>();
        void Need(bool ok, string msg) { if (!ok) errors.Add(msg); }

        Need(anim.avatar != null && anim.avatar.isValid && anim.avatar.isHuman, "avatar is not a valid humanoid");
        if (errors.Count == 0)
        {
            Transform B(HumanBodyBones b) => anim.GetBoneTransform(b);
            foreach (HumanBodyBones b in Enum.GetValues(typeof(HumanBodyBones)))
                if (b != HumanBodyBones.LastBone && b != HumanBodyBones.Jaw && b != HumanBodyBones.UpperChest)
                    Need(B(b) != null && B(b).name.StartsWith(b.ToString().Replace("Proximal", "").Replace("Intermediate", "").Replace("Distal", "")), $"bone {b} is mapped to {(B(b) == null ? "nothing" : B(b).name)}");
            Need(B(HumanBodyBones.UpperChest) == null, "UpperChest must stay unmapped");
            foreach (var b in new[] { HumanBodyBones.LeftShoulder, HumanBodyBones.RightShoulder, HumanBodyBones.Neck })
                Need(B(b).parent == B(HumanBodyBones.Chest), b + " is not a child of Chest");
            foreach (var s in new[] { "Left", "Right" })
                foreach (var p in new[] { "UpperArm>LowerArm", "LowerArm>Hand", "UpperLeg>LowerLeg", "LowerLeg>Foot" })
                {
                    var pc = p.Split('>').Select(n => B((HumanBodyBones)Enum.Parse(typeof(HumanBodyBones), s + n))).ToArray();
                    Need(pc[0].GetChild(0) == pc[1], s + p + ": not the first child");
                }
            Need(B(HumanBodyBones.LeftHand).position.x < B(HumanBodyBones.RightHand).position.x, "avatar does not face +Z");
            var h = B(HumanBodyBones.Head).position.y;
            Need(h > .5f && h < 3f, "head height " + h + " m: wrong import scale");
            Debug.Log($"EYES up={B(HumanBodyBones.LeftEye).up} forward={B(HumanBodyBones.LeftEye).forward} (want up=+Y forward=+Z)");
        }
        var smr = go.GetComponentsInChildren<SkinnedMeshRenderer>();
        var shapes = smr.SelectMany(r => Enumerable.Range(0, r.sharedMesh.blendShapeCount).Select(r.sharedMesh.GetBlendShapeName)).ToArray();
        foreach (var v in Visemes.Append("blink")) Need(shapes.Contains(v), "missing blend shape " + v);
        var tris = smr.Sum(r => r.sharedMesh.triangles.Length / 3);
        Debug.Log($"STATS tris={tris} meshes={smr.Length} materials={smr.Sum(r => r.sharedMaterials.Length)} bones={smr.SelectMany(r => r.bones).Distinct().Count()} shapes={shapes.Length}");
        Need(tris <= 70000, "over the Good triangle budget");
        foreach (var e in errors) Debug.LogError("CHECK " + e);
        Debug.Log("AVATAR_CHECK " + (errors.Count == 0 ? "PASS" : "FAIL"));
        EditorApplication.Exit(errors.Count == 0 ? 0 : 1);
    }
}
