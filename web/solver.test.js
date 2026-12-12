// node solver.test.js : synthetic skeletons with known poses must come back as the same bone directions.
import assert from 'node:assert/strict';
import { Quaternion, Vector3 } from 'three';
import dgram from 'node:dgram';
import { OneEuro, gaze, matchHands, solveHand, solvePose } from './solver.js';
import { KEYS, arkitName, facePayload } from './vrchat.js';
import { serve } from './serve.js';

const PARENT = { spine: 'hips', chest: 'spine', neck: 'chest', head: 'neck' };
for (const s of ['left', 'right']) Object.assign(PARENT, { [s + 'UpperArm']: 'chest', [s + 'LowerArm']: s + 'UpperArm', [s + 'Hand']: s + 'LowerArm',
  [s + 'UpperLeg']: 'hips', [s + 'LowerLeg']: s + 'UpperLeg', [s + 'Foot']: s + 'LowerLeg' });
const worldQ = (rot, b) => (b ? worldQ(rot, PARENT[b]).multiply(rot[b] ?? new Quaternion()) : new Quaternion());
const dir = (rot, b, rest) => new Vector3(...rest).applyQuaternion(worldQ(rot, b));
const near = (v, e, msg) => assert.ok(v.distanceTo(new Vector3(...e).normalize()) < 1e-3, `${msg}: ${v.toArray().map(n => n.toFixed(3))}`);

// Subject facing the camera in three.js axes (left = +x, front = +z); converted to MediaPipe axes at the end.
function person({ arm = [1, 0, 0], fore = arm, thigh = [0, -1, 0], shin = [0, -1, 0], yaw = 0 } = {}) {
  const P = Array.from({ length: 33 }, () => new Vector3()), step = (a, d, l) => a.clone().add(new Vector3(...d).normalize().multiplyScalar(l));
  P[0].set(0, .64, .10); P[7].set(.07, .64, 0); P[8].set(-.07, .64, 0);
  [[0, 1], [1, -1]].forEach(([o, k]) => {
    const m = ([x, y, z]) => [x * k, y, z];
    P[11 + o].set(.17 * k, .48, 0); P[13 + o] = step(P[11 + o], m(arm), .28); P[15 + o] = step(P[13 + o], m(fore), .25);
    P[17 + o] = step(P[15 + o], m(fore), .08); P[19 + o] = P[17 + o].clone();
    P[23 + o].set(.1 * k, 0, 0); P[25 + o] = step(P[23 + o], m(thigh), .42); P[27 + o] = step(P[25 + o], m(shin), .4);
    P[29 + o] = step(P[27 + o], [0, -1, 0], .05); P[31 + o] = step(P[29 + o], [0, 0, 1], .2);
  });
  return P.map(v => v.applyAxisAngle(new Vector3(0, 1, 0), yaw)).map(v => ({ x: v.x, y: -v.y, z: -v.z, visibility: 1 }));
}

const t = solvePose(person());
for (const [b, q] of Object.entries(t.rot)) if (!['neck', 'head'].includes(b)) assert.ok(q.angleTo(new Quaternion()) < 1e-3, `T-pose should be identity: ${b}`);
near(dir(t.rot, 'head', [0, 0, 1]).setY(0).normalize(), [0, 0, 1], 'head faces camera');

const up = solvePose(person({ arm: [.2, 1, 0], fore: [0, 0, 1] }));
near(dir(up.rot, 'leftUpperArm', [1, 0, 0]), [.2, 1, 0], 'left arm up');
near(dir(up.rot, 'rightUpperArm', [-1, 0, 0]), [-.2, 1, 0], 'right arm up');
near(dir(up.rot, 'leftLowerArm', [1, 0, 0]), [0, 0, 1], 'forearm forward');

const sq = solvePose(person({ thigh: [.2, -.3, 1], shin: [0, -1, -.3] }));
near(dir(sq.rot, 'leftUpperLeg', [0, -1, 0]), [.2, -.3, 1], 'squat thigh');
near(dir(sq.rot, 'rightLowerLeg', [0, -1, 0]), [0, -1, -.3], 'squat shin');
assert.ok(sq.hipHeight < t.hipHeight * .7, 'hips drop in a squat');

const turned = solvePose(person({ yaw: Math.PI / 3 }));
near(dir(turned.rot, 'hips', [0, 0, 1]), [Math.sin(Math.PI / 3), 0, Math.cos(Math.PI / 3)], 'turn left 60 deg');
assert.ok(solvePose(person({ yaw: .4 }), { yawOffset: -.4 }).rot.hips.angleTo(new Quaternion()) < 1e-3, 'yaw knob cancels camera angle');

const hidden = person({ thigh: [0, -.3, 1] }); hidden[25].visibility = .3;
assert.ok(solvePose(hidden).rot.leftUpperLeg, 'occluded limb still follows the estimate');
for (const i of [25, 26, 27, 28]) hidden[i].visibility = .01; // seated at a desk: legs out of frame
const desk = solvePose(hidden);
assert.ok(!desk.rot.leftUpperLeg && desk.hipHeight === desk.legLength, 'out-of-frame legs: no rotation, standing height');

const cropped = person({ yaw: .5 }); // head and shoulders only, with a nonsense body guessed below the picture
for (const i of [23, 24, 25, 26, 27, 28]) { cropped[i].y = -1.5 - .1 * i; cropped[i].visibility = .3; }
const bust = solvePose(cropped);
near(dir(bust.rot, 'hips', [0, 1, 0]), [0, 1, 0], 'no hips in view: stay upright');
near(dir(bust.rot, 'hips', [0, 0, 1]), [Math.sin(.5), 0, Math.cos(.5)], 'and turn with the shoulders');
assert.ok(!bust.rot.leftUpperLeg && bust.hipHeight === bust.legLength, 'no hips in view: legs rest');

const f = new OneEuro(); let out, raw = 0, smooth = 0, prev;
for (let i = 0; i < 200; i++) { const n = (i % 2 ? .01 : -.01); out = f.filter([1 + n], i / 30)[0]; if (i > 50) { raw += .02; smooth += Math.abs(out - prev); } prev = out; }
assert.ok(Math.abs(out - 1) < .01 && smooth < raw * .4, 'filter removes jitter');
// Hands: straight out = identity; a fist curls 3 x 90 deg about the knuckle axis; palm forward = 90 deg of roll shared with the forearm.
function hand(k, curl = 0, roll = 0) {
  const P = [new Vector3()], axis = new Vector3(0, 0, -k);
  for (const [z, len] of [[.03, .03], [.02, .04], [0, .04], [-.01, .04], [-.02, .035]]) {
    let at = new Vector3(z === .03 ? .03 * k : .09 * k, 0, z === 0 ? 0 : z); const d = new Vector3(k, 0, 0); P.push(at.clone());
    for (let i = 0; i < 3; i++) { d.applyAxisAngle(axis, curl); at = at.clone().addScaledVector(d, len); P.push(at); }
  }
  return P.map(v => v.applyAxisAngle(new Vector3(1, 0, 0), roll)).map(v => ({ x: v.x, y: -v.y, z: -v.z }));
}
for (const [side, k] of [['left', 1], ['right', -1]]) {
  let s = solvePose(person()); solveHand(hand(k), side, s);
  for (const b of ['Hand', 'LowerArm', 'IndexProximal', 'LittleDistal']) assert.ok(s.rot[side + b].angleTo(new Quaternion()) < .02, `flat hand: ${side}${b}`);
  s = solvePose(person()); solveHand(hand(k, Math.PI / 3), side, s);
  const down = new Vector3(k, 0, 0).applyQuaternion(s.rot[side + 'IndexProximal']);
  assert.ok(down.y < -.8, `${side} finger curls toward the palm: ${down.y}`);
  s = solvePose(person()); solveHand(hand(k, 0, -Math.PI / 2), side, s);
  assert.ok(Math.abs(s.rot[side + 'LowerArm'].angleTo(new Quaternion()) - Math.PI / 4) < .02 && Math.abs(s.rot[side + 'Hand'].angleTo(new Quaternion()) - Math.PI / 4) < .02, 'roll is shared');
}
const wrists = Array.from({ length: 33 }, () => ({ x: 0, y: 0 })); wrists[15] = { x: .7, y: .5 }; wrists[16] = { x: .3, y: .5 };
assert.deepEqual(matchHands([[{ x: .31, y: .5 }], [{ x: .69, y: .52 }]], wrists), { right: 0, left: 1 });
assert.deepEqual(matchHands([[{ x: .5, y: .95 }]], wrists), {}, 'a hand far from both wrists belongs to someone else');

// VRChat face payload: order against the saved docs, and the real UDP bytes.
assert.equal(KEYS.length, 102); assert.equal(KEYS[9], 'EyeClosedLeft'); assert.equal(KEYS[36], 'JawOpen'); assert.equal(KEYS[70], 'MouthCornerPullRight'); assert.equal(KEYS[86], 'TongueOut'); assert.equal(KEYS[101], 'NeckFlexLeft');
assert.deepEqual(['EyeLookOutRight', 'BrowLowererLeft', 'LipSuckLowerLeft', 'LipPuckerUpperLeft', 'MouthUpperRight', 'MouthUpperUpLeft', 'MouthCornerPullLeft', 'MouthRaiserLower'].map(arkitName),
  ['eyeLookOutRight', 'browDownLeft', 'mouthRollLower', 'mouthPucker', 'mouthRight', 'mouthUpperUpLeft', 'mouthSmileLeft', 'mouthShrugLower']);
const g0 = { eyeLookOutLeft: .6, eyeLookInLeft: 0, eyeLookInRight: .6, eyeLookOutRight: 0, eyeLookDownLeft: .2, eyeLookUpLeft: 0, eyeLookDownRight: .2, eyeLookUpRight: 0 };
assert.ok(Math.abs(gaze(g0).x - .6) < 1e-9 && Math.abs(gaze(g0).y - .2) < 1e-9, 'both eyes to the subject\'s left, slightly down');
const sock = dgram.createSocket('udp4'); await new Promise(r => sock.bind(0, '127.0.0.1', r));
const server = await serve(0, sock.address().port), url = `http://127.0.0.1:${server.address().port}/osc/face`, got = new Promise(r => sock.once('message', r));
const post = (body, type = 'application/octet-stream') => fetch(url, { method: 'POST', headers: { 'content-type': type }, body }).then(r => r.status);
assert.equal(await post(facePayload({ jawOpen: 1, eyeBlinkLeft: .5 })), 204);
const m = await got, blob = m.subarray(20 + 4 + 4);
assert.equal(m.length % 4, 0); assert.equal(m.toString('latin1', 0, 17), '/tracking/face/v1'); assert.equal(m.toString('latin1', 20, 22), ',b'); assert.equal(m.readInt32BE(24), 102);
assert.equal(blob[36], 255); assert.equal(blob[9], 128); assert.equal(blob[8], 0); assert.equal(blob.length, 104);
assert.equal(await post(new Uint8Array(101)), 400); assert.equal(await post(facePayload({}), 'text/plain'), 400, 'simple cross-site posts are refused');
sock.close(); server.close();
console.log('solver OK');
