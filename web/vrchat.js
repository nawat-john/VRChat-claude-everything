// ARKit face scores (MediaPipe) -> VRChat's /tracking/face/v1 payload: 102 bytes in Unified Expressions order.
// Order: work/p0/Docs_docs_avatars_face-tracking_osc.md. Pure, shared by the page and the test.
const lr = (...n) => n.flatMap(x => [x + 'Right', x + 'Left']);
export const KEYS = [
  ...['Right', 'Left'].flatMap(s => ['Out', 'In', 'Up', 'Down'].map(d => 'EyeLook' + d + s)),
  ...lr('EyeClosed', 'EyeDilation', 'EyeConstrict', 'EyeSquint', 'EyeWide', 'BrowPinch', 'BrowLowerer', 'BrowInnerUp', 'BrowOuterUp',
    'NasalDilation', 'NasalConstrict', 'CheekSquint', 'CheekPuff', 'CheekSuck'),
  'JawOpen', 'JawRight', 'JawLeft', 'JawForward', 'JawBackward', 'JawClench', 'JawMandibleRaise', 'MouthClosed',
  ...lr('LipSuckUpper', 'LipSuckLower', 'LipSuckCorner', 'LipFunnelUpper', 'LipFunnelLower', 'LipPuckerUpper', 'LipPuckerLower',
    'MouthUpperUp', 'MouthUpperDeepen', 'NoseSneer', 'MouthLowerDown', 'MouthUpper', 'MouthLower', 'MouthCornerPull', 'MouthCornerSlant',
    'MouthFrown', 'MouthStretch', 'MouthDimple'),
  'MouthRaiserUpper', 'MouthRaiserLower', ...lr('MouthPress', 'MouthTightener'),
  'TongueOut', 'TongueUp', 'TongueDown', 'TongueRight', 'TongueLeft', 'TongueRoll', 'TongueBendDown', 'TongueCurlUp', 'TongueSquish', 'TongueFlat',
  'TongueTwistRight', 'TongueTwistLeft', 'SoftPalateClose', 'ThroatSwallow', 'NeckFlexRight', 'NeckFlexLeft'];

const RENAME = [[/^EyeClosed/, 'eyeBlink'], [/^Brow(Pinch|Lowerer)/, 'browDown'], [/^BrowInnerUp.*/, 'browInnerUp'], [/^CheekPuff.*/, 'cheekPuff'],
  [/^MouthClosed/, 'mouthClose'], [/^LipSuck(Upper|Lower).*/, 'mouthRoll$1'], [/^LipFunnel.*/, 'mouthFunnel'], [/^LipPucker.*/, 'mouthPucker'],
  [/^Mouth(Upper|Lower)(Right|Left)$/, 'mouth$2'], [/^MouthCorner(Pull|Slant)/, 'mouthSmile'], [/^MouthRaiser/, 'mouthShrug']];
export const arkitName = key => {
  const r = RENAME.find(([re]) => re.test(key)), s = r ? key.replace(r[0], r[1]) : key;
  return s[0].toLowerCase() + s.slice(1);
};
const SOURCE = KEYS.map(arkitName);
/** b: {arkitName: 0..1}. Keys without a source stay 0, as VRChat asks. */
export const facePayload = b => Uint8Array.from(SOURCE, n => Math.round(255 * Math.min(1, Math.max(0, b[n] ?? 0))));
