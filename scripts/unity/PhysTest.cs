// Physics test: plays the scene without a window, moves the avatar like a player would, and measures how deep hair, ears, skirt and veil go into the body.
// Unity.exe -batchmode -projectPath P -executeMethod PhysTest.Run -solids work/p5/solids.json -out dir      (no -quit; see scripts/p5_phys.sh)
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using VRC.SDK3.Avatars.Components;

public static class PhysTest
{
    [Serializable] class Solid { public string name, bone; public float[] a, b, v; public float lo, hi; public int[] t; [NonSerialized] public Transform at; [NonSerialized] public MeshCollider hit; }
    [Serializable] class Solids { public Solid[] solids; }
    class Cloth { public string name; public SkinnedMeshRenderer mesh; public int[] verts; }
    const float Tol = .004f; // metres; less than this is contact, not a hole
    static readonly string[] Groups = { "Back", "Side", "Ear", "Skirt", "VeilF", "Veil", "Tail" };

    static string Arg(string key) { var a = Environment.GetCommandLineArgs(); return a[Array.IndexOf(a, key) + 1]; }

    public static void Run()
    {
        EditorSceneManager.OpenScene("Assets/Avatar.unity"); SessionState.SetBool("PhysTest", true); EditorApplication.EnterPlaymode();
    }

    [InitializeOnLoadMethod] // entering play mode reloads the code, so the test starts itself again here
    static void Resume() { if (SessionState.GetBool("PhysTest", false)) EditorApplication.playModeStateChanged += s => { if (s == PlayModeStateChange.EnteredPlayMode) { SessionState.SetBool("PhysTest", false); try { Begin(); } catch (Exception e) { Fail(e); } } }; }
    static void Fail(Exception e) { Debug.LogError("PHYS FAIL " + e); EditorApplication.Exit(1); }

    static GameObject go; static Animator anim; static Solid[] solids; static List<Cloth> cloths; static Dictionary<(int, int), bool> rest; static Camera cam; static string dir;
    static Dictionary<Transform, Quaternion> pose0; static int last, frame, step; static Vector3 vel; static Dictionary<string, (int n, float depth, int at)> worst; static List<string> rows = new List<string>();

    static Transform B(HumanBodyBones b) => anim.GetBoneTransform(b);
    static void Turn(HumanBodyBones b, float x, float y, float z) { var t = B(b); t.rotation = go.transform.rotation * Quaternion.Euler(x, y, z) * Quaternion.Inverse(go.transform.rotation) * t.rotation; }

    // name, frames, what happens on each frame (60 per second)
    static (string name, int frames, Action<int> act)[] Moves = {
        ("idle",     90, f => { }),
        ("back2",   150, f => Walk(f, 0, -2f)), ("back4", 150, f => Walk(f, 0, -4f)), ("fwd4", 150, f => Walk(f, 0, 4f)), ("strafe3", 150, f => Walk(f, 3f, 0)),
        ("spin",    120, f => { if (f < 60) go.transform.Rotate(0, 6, 0); }), ("spinstop", 120, f => { if (f < 30) go.transform.Rotate(0, -12, 0); }),
        ("nod",     180, f => Turn(HumanBodyBones.Head, 35 * Mathf.Sin(f * Mathf.PI / 60), 0, 0)), ("lookup", 120, f => Turn(HumanBodyBones.Head, -35 * Mathf.Min(1, f / 20f), 0, 0)), ("lookdown", 120, f => Turn(HumanBodyBones.Head, 40 * Mathf.Min(1, f / 20f), 0, 0)),
        ("shake",   180, f => Turn(HumanBodyBones.Head, 0, 60 * Mathf.Sin(f * Mathf.PI / 30), 0)), ("tilt", 120, f => Turn(HumanBodyBones.Head, 0, 0, 25 * Mathf.Min(1, f / 20f))),
        ("jump",    120, f => { if (f == 0) vel.y = 3.5f; vel.y -= 9.8f / 60; var p = go.transform.position + vel / 60; if (p.y < 0) { p.y = 0; vel.y = 0; } go.transform.position = p; }),
        ("walkback",180, f => { Walk(f, 0, -2f); Legs(f); }), ("walk", 180, f => { Walk(f, 0, 2f); Legs(f); }),
        ("sit",     120, f => Sit(f, 85, 85, 0)), ("crouch", 120, f => Sit(f, 95, 125, 22)) };
    static bool film; // -film: no test, only the frames for result.gif (one turn, walking backward, shaking the head, faces)
    static void Film(int f)
    {
        if (f < 120) go.transform.Rotate(0, 3, 0);
        else if (f < 240) { Walk(f - 120, 0, -2f); Legs(f - 120); }
        else if (f < 330) Turn(HumanBodyBones.Head, 0, 45 * Mathf.Sin((f - 240) * Mathf.PI / 30), 0);
        else { var r = go.GetComponentsInChildren<SkinnedMeshRenderer>().First(x => x.name == "Body"); int n = (f - 330) / 30; string[] keys = { "exp_daze", "exp_smirk", "exp_manic", "happy" }; for (int k = 0; k < 4; k++) r.SetBlendShapeWeight(r.sharedMesh.GetBlendShapeIndex(keys[k]), k == n ? 100 : 0); }
    }
    static void Walk(int f, float x, float z) { var v = f < 90 ? Mathf.Min(1, f / 8f) : 0; go.transform.position += go.transform.rotation * new Vector3(x, 0, z) * v / 60; }
    static void Legs(int f) { var s = Mathf.Sin(f * Mathf.PI / 18) * (f < 90 ? 1 : 0); Turn(HumanBodyBones.LeftUpperLeg, -32 * s, 0, 0); Turn(HumanBodyBones.RightUpperLeg, 32 * s, 0, 0); Turn(HumanBodyBones.LeftLowerLeg, 30 * Mathf.Max(0, -s), 0, 0); Turn(HumanBodyBones.RightLowerLeg, 30 * Mathf.Max(0, s), 0, 0); }
    static void Sit(int f, float hip, float knee, float lean) { var k = Mathf.Min(1, f / 30f); go.transform.position = new Vector3(go.transform.position.x, -.36f * k, go.transform.position.z); foreach (var (u, l) in new[] { (HumanBodyBones.LeftUpperLeg, HumanBodyBones.LeftLowerLeg), (HumanBodyBones.RightUpperLeg, HumanBodyBones.RightLowerLeg) }) { Turn(u, -hip * k, 0, 0); Turn(l, knee * k, 0, 0); } Turn(HumanBodyBones.Spine, lean * k, 0, 0); }

    static void Begin()
    {
        Time.captureDeltaTime = 1 / 60f; Physics.queriesHitBackfaces = true; dir = Arg("-out"); Directory.CreateDirectory(dir); film = Environment.GetCommandLineArgs().Contains("-film"); if (film) Moves = new (string, int, Action<int>)[] { ("film", 450, Film) };
        go = UnityEngine.Object.FindObjectOfType<VRCAvatarDescriptor>().gameObject; anim = go.GetComponent<Animator>();
        solids = JsonUtility.FromJson<Solids>(File.ReadAllText(Arg("-solids"))).solids; var bones = go.GetComponentsInChildren<Transform>().GroupBy(t => t.name).ToDictionary(g => g.Key, g => g.First());
        foreach (var s in solids)
        {
            var m = new Mesh { indexFormat = UnityEngine.Rendering.IndexFormat.UInt32, vertices = Enumerable.Range(0, s.v.Length / 3).Select(i => new Vector3(s.v[3 * i], s.v[3 * i + 1], s.v[3 * i + 2])).ToArray() }; m.triangles = s.t;
            var o = new GameObject("solid_" + s.name); s.hit = o.AddComponent<MeshCollider>(); s.hit.sharedMesh = m; s.at = o.transform; s.at.SetParent(bones[s.bone], true);
        }
        cloths = new List<Cloth>();
        foreach (var r in go.GetComponentsInChildren<SkinnedMeshRenderer>())
        {
            for (int k = 0; k < r.sharedMesh.blendShapeCount; k++) if (r.name == "Accessories") r.SetBlendShapeWeight(k, film ? 100 : 0); // veils on, off in the film
            var w = r.sharedMesh.boneWeights; int G(int b) => Array.FindIndex(Groups, g => r.bones[b].name.StartsWith(g));
            var by = new Dictionary<int, List<int>>();
            for (int i = 0; i < w.Length; i++)
            {
                var c = new Dictionary<int, float>(); foreach (var (b, x) in new[] { (w[i].boneIndex0, w[i].weight0), (w[i].boneIndex1, w[i].weight1), (w[i].boneIndex2, w[i].weight2), (w[i].boneIndex3, w[i].weight3) }) { int g = G(b); if (g >= 0) c[g] = (c.TryGetValue(g, out var y) ? y : 0) + x; }
                if (c.Count == 0) continue; var top = c.OrderByDescending(e => e.Value).First(); if (top.Value < .25f) continue;
                if (!by.TryGetValue(top.Key, out var l)) by[top.Key] = l = new List<int>(); l.Add(i);
            }
            foreach (var kv in by) cloths.Add(new Cloth { name = Groups[kv.Key], mesh = r, verts = kv.Value.ToArray() });
        }
        Debug.Log("PHYS groups " + string.Join(" ", cloths.Select(c => c.name + "=" + c.verts.Length)));
        pose0 = go.GetComponentsInChildren<Transform>().ToDictionary(t => t, t => t.localRotation);
        Turn(HumanBodyBones.LeftUpperArm, 0, 0, 62); Turn(HumanBodyBones.RightUpperArm, 0, 0, -62); pose0[B(HumanBodyBones.LeftUpperArm)] = B(HumanBodyBones.LeftUpperArm).localRotation; pose0[B(HumanBodyBones.RightUpperArm)] = B(HumanBodyBones.RightUpperArm).localRotation;
        rest = new Dictionary<(int, int), bool>(); Measure((c, v, s, d) => rest[(c * 1000000 + v, s)] = true, 0);
        cam = new GameObject("cam").AddComponent<Camera>(); cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = new Color(.75f, .78f, .82f); cam.fieldOfView = 20; cam.nearClipPlane = .05f; cam.enabled = false;
        var sun = UnityEngine.Object.FindObjectOfType<Light>(); sun.transform.rotation = Quaternion.Euler(40, 200, 0); sun.color = Color.white;
        worst = new Dictionary<string, (int, float, int)>(); last = Time.frameCount; frame = -60; step = 0; EditorApplication.update += Tick;
    }

    static void Measure(Action<int, int, int, float> found, float tol)
    {
        Physics.SyncTransforms(); var baked = new Dictionary<SkinnedMeshRenderer, Vector3[]>();
        for (int c = 0; c < cloths.Count; c++)
        {
            var cl = cloths[c]; if (!baked.TryGetValue(cl.mesh, out var P)) { var m = new Mesh(); cl.mesh.BakeMesh(m, true); P = m.vertices; UnityEngine.Object.Destroy(m); baked[cl.mesh] = P; }
            var M = cl.mesh.transform.localToWorldMatrix;
            for (int s = 0; s < solids.Length; s++)
            {
                var S = solids[s]; var A = new Vector3(S.a[0], S.a[1], S.a[2]); var D = new Vector3(S.b[0], S.b[1], S.b[2]) - A;
                foreach (var v in cl.verts)
                {
                    var p = M.MultiplyPoint3x4(P[v]); var q = S.at.InverseTransformPoint(p); float k = D == Vector3.zero ? 0 : Vector3.Dot(q - A, D) / D.sqrMagnitude; if (k < S.lo || k > S.hi) continue;
                    var o = A + D * Mathf.Clamp01(k); var d = q - o; float n = d.magnitude; if (n > .14f || n < 1e-5f) continue;
                    var O = S.at.TransformPoint(o); if (S.hit.Raycast(new Ray(O, p - O), out var h, .2f) && h.distance - n > tol) found(c, v, s, h.distance - n);
                }
            }
        }
    }

    static void Shot(string name, float yaw, float y, float dist)
    {
        var rt = new RenderTexture(700, 700, 24) { antiAliasing = 4 }; cam.targetTexture = rt; var c = go.transform.position + Vector3.up * y;
        cam.transform.position = c + go.transform.rotation * Quaternion.Euler(0, yaw, 0) * Vector3.forward * dist; cam.transform.LookAt(c); cam.Render(); RenderTexture.active = rt;
        var t = new Texture2D(700, 700, TextureFormat.RGB24, false); t.ReadPixels(new Rect(0, 0, 700, 700), 0, 0); File.WriteAllBytes($"{dir}/{name}.png", t.EncodeToPNG()); RenderTexture.active = null; cam.targetTexture = null; rt.Release();
    }

    static void Tick()
    {
        if (Time.frameCount == last) return; last = Time.frameCount;
        try
        {
            var mv = Moves[step];
            if (film && frame >= 0 && frame % 4 == 0) { var q = go.transform.rotation; Shot($"f{frame / 4:000}", 15 - q.eulerAngles.y, frame < 240 ? .76f : 1.28f, frame < 240 ? 4.8f : 2.4f); }
            if (!film && frame >= 0 && frame % 3 == 0)
            {
                var now = new Dictionary<string, (int n, float depth)>();
                Measure((c, v, s, d) => { if (rest.ContainsKey((c * 1000000 + v, s))) return; var k = cloths[c].name + ">" + solids[s].name.TrimEnd('L', 'R'); now[k] = now.TryGetValue(k, out var o) ? (o.n + 1, Mathf.Max(o.depth, d)) : (1, d); }, Tol);
                foreach (var kv in now) if (!worst.TryGetValue(kv.Key, out var o) || kv.Value.n > o.n) worst[kv.Key] = (kv.Value.n, Mathf.Max(kv.Value.depth, o.depth), frame);
            }
            if (!film && frame == Mathf.Min(60, mv.frames - 1)) { if (mv.name == "sit" || mv.name == "crouch" || mv.name.StartsWith("walk")) { Shot(mv.name, 40, .80f, 3.2f); Shot(mv.name + "_b", 150, .80f, 3.2f); } else { Shot(mv.name, 35, 1.15f, 2.6f); Shot(mv.name + "_b", 110, 1.15f, 2.6f); } }
            if (++frame >= mv.frames)
            {
                var row = $"PHYS {mv.name,-9} " + (worst.Count == 0 ? "clean" : string.Join("  ", worst.OrderByDescending(k => k.Value.n).Select(k => $"{k.Key} {k.Value.n} ({k.Value.depth * 1000:0} mm, f{k.Value.at})"))); rows.Add(row); Debug.Log(row);
                worst.Clear(); frame = -60; vel = Vector3.zero; if (++step >= Moves.Length) { File.WriteAllLines(dir + "/report.txt", rows); Debug.Log("PHYS DONE"); EditorApplication.update -= Tick; EditorApplication.Exit(0); return; }
            }
            foreach (HumanBodyBones b in new[] { HumanBodyBones.Head, HumanBodyBones.Spine, HumanBodyBones.LeftUpperLeg, HumanBodyBones.RightUpperLeg, HumanBodyBones.LeftLowerLeg, HumanBodyBones.RightLowerLeg }) B(b).localRotation = pose0[B(b)];
            if (frame == -60) { go.transform.SetPositionAndRotation(Vector3.zero, Quaternion.identity); } else if (frame >= 0) Moves[step].act(frame);
        }
        catch (Exception e) { EditorApplication.update -= Tick; Fail(e); }
    }
}
