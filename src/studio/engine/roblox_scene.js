// ##################################################################################################
// #  SCENE   One shot, described by SPEC (see studio/story.py). Everything is a function of t.     #
// ##################################################################################################
const night = SPEC.time === 'night';
const outside = SPEC.set === 'street';
const stage = makeStage({
  sky: night ? '#22345f' : outside ? '#7cc6ff' : '#bfe3ff',
  sun: night ? 1.15 : 1.85, hemi: night ? 1 : 1.3, ground: night ? '#3a4f80' : '#e6cfae',
  shadow: outside ? [-24, 24, 24, -30] : [-12, 12, 16, -22],
});
const { scene, camera } = stage;
if (night) stage.sun.color.set('#cfe0ff');

const SETS = {
  street() {
    makeStreet(scene);
    PROPS.house(scene, -11.5, -15, 12, '#f4c95d', '#8c3b3b');
    PROPS.house(scene, 0, -21, 0, '#8fc7e8', '#3f5b8c');
    PROPS.house(scene, 11.5, -15, -12, '#f2a58e', '#6b4a8c');
    for (const [x, z, s] of [[-8, -6, 1.1], [8.5, -5, 1.2], [-9, 7, 1], [9, 8, 1.1]]) PROPS.tree(scene, x, z, s);
    for (const [x, z] of [[-7.5, -2], [7.6, 1.5]]) PROPS.bush(scene, x, z);
    if (!night) for (const [x, y, z, s] of [[-14, 25, -50, 1.4], [12, 30, -55, 1.7]]) PROPS.cloud(scene, x, y, z, s);
  },
  room() {
    makeRoom(scene, night ? { wall: '#5a6ea8', lamps: 0 } : {});
    PROPS.shelf(scene, -5, -18.5); PROPS.door(scene, 5, -19.8);
  },
};
SETS[SPEC.set]();

FACES.talk = { eyes: 'dot', brow: -6, lift: 8, mouth: 'o' };
const cast = SPEC.cast.map((c, i) => {
  const kid = makeKid(c.look); scene.add(kid.root);
  return { ...c, kid, seed: i * 1.7, said: SPEC.words.filter((w) => w.who === c.who) };
});

// the camera stands in front of the person it is on, a little to the side, and slowly pushes in
const VIEW = { close: { d: 6.6, y: 4.7, look: 4.05 }, medium: { d: 10.5, y: 5, look: 3.3 }, wide: { d: 17, y: 6.5, look: 3.4 } };
const view = VIEW[SPEC.camera], subject = cast.find((c) => c.who === SPEC.on);

const words = SPEC.words.map((w, i) => {
  const text = w.w, next = SPEC.words[i + 1];
  return caption(text, { t0: w.s, t1: next ? next.s : Infinity, y: 1310, size: Math.min(150, 1000 / Math.max(4, text.length)) });
});

function renderAt(t) {
  for (const c of cast) {
    const talking = c.said.some((w) => t >= w.s && t < w.e) && Math.sin(t * 50) > -.2;
    pose(c.kid, { ...POSES[c.pose](t, c.seed), x: c.at[0], z: c.at[1], yaw: c.yaw, face: talking ? 'talk' : c.face });
  }
  const push = 1 - .07 * smooth(0, DUR, t), a = (subject.yaw + 7) * D, [x, z] = subject.at;
  camera.position.set(x + Math.sin(a) * view.d * push, view.y, z + Math.cos(a) * view.d * push);
  camera.lookAt(x, view.look, z); camera.updateMatrixWorld();
  stage.render();
  words.forEach((draw) => draw(t));
}
window.addEventListener('hf-seek', (e) => renderAt(e.detail.time));
renderAt(window.__hfThreeTime || 0);
