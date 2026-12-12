// Webcam (or ?video=path) -> MediaPipe pose + face -> VRM. Query: ?vrm=path &video=path &delegate=CPU
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { VRMLoaderPlugin, VRMUtils } from '@pixiv/three-vrm';
import { DrawingUtils, FaceLandmarker, FilesetResolver, HandLandmarker, PoseLandmarker } from '@mediapipe/tasks-vision';
import { FINGER_BONES, OneEuro, gaze, matchHands, solveHand, solvePose } from './solver.js';
import { facePayload } from './vrchat.js';

const $ = id => document.getElementById(id), q = new URLSearchParams(location.search);
const video = $('video'), knob = id => Number($(id).value), status = t => { $('status').textContent = t; };

const renderer = new THREE.WebGLRenderer({ antialias: true });
$('view').append(renderer.domElement);
const scene = new THREE.Scene(); scene.background = new THREE.Color(0x3a3d46);
scene.add(new THREE.HemisphereLight(0xffffff, 0x8888aa, 2), new THREE.GridHelper(4, 16, 0x888888, 0x555555));
const sun = new THREE.DirectionalLight(0xffffff, 2); sun.position.set(1, 2, 3); scene.add(sun);
const camera = new THREE.PerspectiveCamera(30, 1, .1, 50); camera.position.set(0, 1, 4);
const controls = new OrbitControls(camera, renderer.domElement); controls.target.set(0, .8, 0); controls.update();
new ResizeObserver(() => {
  const { clientWidth: w, clientHeight: h } = $('view');
  renderer.setSize(w, h); camera.aspect = w / h; camera.updateProjectionMatrix();
}).observe($('view'));

let vrm, legLength, fingerRest;
/** Spring bones need short steps; a long gap (hidden tab) is cut instead of replayed. */
function advance(dt) { const n = Math.max(1, Math.ceil(Math.min(dt, .25) * 60)); for (let i = 0; i < n; i++) vrm.update(Math.min(dt, .25) / n); }
const loader = new GLTFLoader(); loader.register(p => new VRMLoaderPlugin(p));
async function loadVRM(url) {
  const next = (await loader.loadAsync(url)).userData.vrm;
  if (vrm) { scene.remove(vrm.scene); VRMUtils.deepDispose(vrm.scene); }
  vrm = next; scene.add(vrm.scene); vrm.scene.updateMatrixWorld(true); vrm.springBoneManager?.setInitState(); vrm.springBoneManager?.reset();
  const y = b => vrm.humanoid.getNormalizedBoneNode(b).getWorldPosition(new THREE.Vector3()).y;
  legLength = y('leftUpperLeg') - y('leftFoot');
  fingerRest = {}; // direction of every finger bone in the T-pose; a fingertip has no child bone, so it continues the one before
  for (const b of FINGER_BONES) {
    const n = vrm.humanoid.getNormalizedBoneNode(b), tip = n?.children.find(c => c.position.lengthSq() > 1e-8);
    fingerRest[b] = tip ? tip.position.clone().normalize() : fingerRest[b.replace('Distal', /Thumb/.test(b) ? 'Proximal' : 'Intermediate')];
  }
}

// vision_wasm_module_internal.js is the ES-module build; the plain one is for classic scripts
const files = await FilesetResolver.forVisionTasks('./node_modules/@mediapipe/tasks-vision/wasm');
const opts = m => ({ baseOptions: { modelAssetPath: `./models/${m}.task`, delegate: q.get('delegate') ?? 'GPU' }, runningMode: 'VIDEO' });
const pose = await PoseLandmarker.createFromOptions(files, { ...opts('pose'), minPoseDetectionConfidence: .7, minPosePresenceConfidence: .7 }); // .5 invents people
const face = await FaceLandmarker.createFromOptions(files, { ...opts('face'), outputFaceBlendshapes: true });
const hands = await HandLandmarker.createFromOptions(files, { ...opts('hand'), numHands: 2 });
const handFilter = { left: new OneEuro(2, 1), right: new OneEuro(2, 1) };
const filter = new OneEuro(), draw = new DrawingUtils($('overlay').getContext('2d'));

const IDENTITY = new THREE.Quaternion(), armDown = a => new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), a);
const REST = { leftUpperArm: armDown(-1.2), rightUpperArm: armDown(1.2) };
const BONES = ['hips', 'spine', 'chest', 'neck', 'head', ...['left', 'right'].flatMap(s =>
  ['UpperArm', 'LowerArm', 'Hand', 'UpperLeg', 'LowerLeg', 'Foot'].map(b => s + b)), ...FINGER_BONES];

const FACE = { // VRM expression <- ARKit blendshape names
  blinkLeft: b => b.eyeBlinkLeft, blinkRight: b => b.eyeBlinkRight, aa: b => Math.min(1, 1.5 * b.jawOpen),
  ou: b => b.mouthPucker, oh: b => b.mouthFunnel, happy: b => (b.mouthSmileLeft + b.mouthSmileRight) / 2,
  sad: b => (b.mouthFrownLeft + b.mouthFrownRight) / 2, ee: b => (b.mouthStretchLeft + b.mouthStretchRight) / 2,
  brow_up: b => Math.max(b.browInnerUp, b.browOuterUpLeft, b.browOuterUpRight), brow_down: b => (b.browDownLeft + b.browDownRight) / 2,
};

/** One frame: detect, solve, pose the avatar, render. ms must increase between calls. */
function step(ms, dt) {
  const r = pose.detectForVideo(video, ms), f = face.detectForVideo(video, ms), h = hands.detectForVideo(video, ms);
  const c = $('overlay'); c.width = video.videoWidth; c.height = video.videoHeight;
  let solved = null, found = {};
  if (r.landmarks[0]) {
    draw.drawConnectors(r.landmarks[0], PoseLandmarker.POSE_CONNECTIONS, { color: '#5fd38d', lineWidth: 3 });
    Object.assign(filter, { minCutoff: knob('cutoff'), beta: knob('beta') });
    const w = r.worldLandmarks[0], flat = filter.filter(w.flatMap(p => [p.x, p.y, p.z]), ms / 1000);
    const lm = w.map((p, i) => ({ x: flat[3 * i], y: flat[3 * i + 1], z: flat[3 * i + 2], visibility: p.visibility }));
    const turn = { yawOffset: THREE.MathUtils.degToRad(knob('yaw')) };
    solved = solvePose(lm, turn); found = matchHands(h.landmarks, r.landmarks[0]);
    for (const side of ['left', 'right']) {
      const hf = handFilter[side];
      if (!(side in found)) { hf.x = hf.dx = hf.t = undefined; continue; } // a hand that comes back must not glide in from its old pose
      draw.drawConnectors(h.landmarks[found[side]], HandLandmarker.HAND_CONNECTIONS, { color: '#ff8fab', lineWidth: 2 });
      const s = hf.filter(h.worldLandmarks[found[side]].flatMap(p => [p.x, p.y, p.z]), ms / 1000);
      solveHand(Array.from({ length: 21 }, (_, i) => ({ x: s[3 * i], y: s[3 * i + 1], z: s[3 * i + 2] })), side, solved, fingerRest, turn);
    }
  }
  for (const bone of BONES) { // whatever is out of frame eases back to a relaxed pose instead of freezing
    const n = vrm.humanoid.getNormalizedBoneNode(bone);
    if (solved?.rot[bone]) n?.quaternion.copy(solved.rot[bone]); else n?.quaternion.slerp(REST[bone] ?? IDENTITY, .1);
  }
  // ponytail: the lower foot is pinned to the floor, so no jumping or walking across the room;
  // use the image-space hip position if that matters.
  const bend = solved ? 1 - THREE.MathUtils.clamp(solved.hipHeight / solved.legLength, .1, 1.1) : 0;
  vrm.humanoid.getNormalizedBoneNode('hips').position.y = vrm.humanoid.normalizedRestPose.hips.position[1] - legLength * bend + knob('floor') / 100;
  const cats = f.faceBlendshapes?.[0]?.categories;
  if (cats) {
    const b = Object.fromEntries(cats.map(x => [x.categoryName, x.score]));
    for (const [name, get] of Object.entries(FACE)) vrm.expressionManager?.setValue(name, get(b));
    if (vrm.lookAt) { // the avatar's range map turns 90 degrees into the few its eyes can do
      const g = gaze(b), ease = (a, b) => a + .5 * (b - a), full = knob('gaze');
      vrm.lookAt.yaw = ease(vrm.lookAt.yaw, THREE.MathUtils.clamp(g.x, -1, 1) * full); vrm.lookAt.pitch = ease(vrm.lookAt.pitch, THREE.MathUtils.clamp(g.y, -1, 1) * full);
    }
    if ($('osc').checked) sendFace(b);
  }
  advance(dt); renderer.render(scene, camera);
  return { pose: !!r.landmarks[0], face: !!cats, hands: Object.keys(found).length, solved };
}

// Browsers cannot send UDP, so serve.js passes the payload on to VRChat.
let busy = false;
function sendFace(b) {
  if (busy) return; // never queue up old frames
  busy = true;
  fetch('/osc/face', { method: 'POST', headers: { 'content-type': 'application/octet-stream' }, body: facePayload(b) })
    .then(r => { $('oscState').textContent = r.ok ? 'sending' : 'failed: open this page with npm start'; }, () => { $('oscState').textContent = 'server is off'; })
    .finally(() => { busy = false; });
}

let last = 0;
function loop(now) {
  if (vrm && video.readyState >= 2 && !video.paused) {
    const ms = Math.max(now, last + 1), t0 = performance.now(), s = step(ms, last ? (ms - last) / 1000 : 0);
    status(`${s.pose ? 'body' : 'no body'} · ${s.face ? 'face' : 'no face'} · hands ${s.hands} · ${(performance.now() - t0).toFixed(0)} ms`);
    last = ms;
  } else if (vrm) renderer.render(scene, camera);
  requestAnimationFrame(loop);
}

$('file').onchange = e => e.target.files[0] && loadVRM(URL.createObjectURL(e.target.files[0])).catch(err => status('cannot open the VRM: ' + err.message));
$('webcam').onclick = async () => {
  try {
    video.srcObject = await navigator.mediaDevices.getUserMedia({ video: { width: 640, height: 480 } });
    await video.play();
  } catch (err) { status('cannot open the webcam: ' + err.message); }
};

await loadVRM(q.get('vrm') ?? '../work/p4/avatar.vrm').catch(() => loadVRM('../work/p05/placeholder.vrm')); // the avatar is not in the repo; p05_placeholder.py builds the other one
if (q.get('video')) { // via blob, because http.server has no Range support and seeking needs it
  video.src = URL.createObjectURL(await (await fetch(q.get('video'))).blob());
  await new Promise(r => { video.onloadeddata = r; });
}
status('Ready');
// capture.js drives the page frame by frame; people get the live loop
if (q.has('manual')) window.seekStep = async (t, dt) => {
  video.currentTime = t; await new Promise(r => { video.onseeked = r; });
  return step(t * 1000 + 1, dt);
};
else { if (q.get('video')) video.play(); requestAnimationFrame(loop); }
window.ready = true;
