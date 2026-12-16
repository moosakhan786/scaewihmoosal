import * as THREE from 'three';
import { OrbitControls } from '../vendor/addons/controls/OrbitControls.js';
import { GLTFLoader } from '../vendor/addons/loaders/GLTFLoader.js';
import { RoomEnvironment } from '../vendor/addons/environments/RoomEnvironment.js';

// procedural surface textures, so no image files are needed
function bump(kind) {
  const c = Object.assign(document.createElement('canvas'), { width: 256, height: 256 }), g = c.getContext('2d');
  g.fillStyle = '#808080'; g.fillRect(0, 0, 256, 256);
  if (kind === 'Knit') for (let y = 0; y < 256; y += 8) for (let x = 0; x < 256; x += 8) {
    g.fillStyle = (x + y) % 16 ? '#c0c0c0' : '#404040'; g.beginPath(); g.ellipse(x + 4, y + 4, 3, 4, .5, 0, 7); g.fill(); }
  else for (let i = 0; i < (kind === 'Suede' ? 9000 : 1800); i++) {
    const v = Math.random() * 255 | 0; g.fillStyle = `rgba(${v},${v},${v},.5)`; g.beginPath();
    g.arc(Math.random() * 256, Math.random() * 256, kind === 'Suede' ? 1 : 3, 0, 7); g.fill(); }
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; return t;
}
const UPPER = ['Sn_Main', 'Sn_Facing', 'Sn_CollarColor'];
const LOOK = { Leather: .5, Suede: .95, Knit: .9, Patent: .12 };

export class ShoeViewer {
  constructor(canvas, still = false) {
    const r = this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, preserveDrawingBuffer: still });
    r.setPixelRatio(Math.min(devicePixelRatio, 2)); r.toneMapping = THREE.ACESFilmicToneMapping;
    this.scene = new THREE.Scene();
    this.scene.environment = new THREE.PMREMGenerator(r).fromScene(new RoomEnvironment(), .04).texture;
    this.camera = new THREE.PerspectiveCamera(30, 1, .01, 10); this.camera.position.set(.28, .22, .46);
    this.controls = new OrbitControls(this.camera, canvas);
    Object.assign(this.controls, { enableDamping: true, autoRotate: true, enablePan: false, minDistance: .3, maxDistance: 1 });
    this.textures = Object.fromEntries(['Leather', 'Suede', 'Knit'].map(k => [k, bump(k)]));
    let turned = 0, last;
    if (!still) r.setAnimationLoop(() => {
      const w = canvas.clientWidth, h = canvas.clientHeight;
      if (canvas.width !== Math.floor(w * r.getPixelRatio())) { r.setSize(w, h, false); this.camera.aspect = w / h; this.camera.updateProjectionMatrix(); }
      this.controls.update(); r.render(this.scene, this.camera);
      const angle = this.controls.getAzimuthalAngle();      // count full turns
      if (last !== undefined) turned += Math.abs(Math.atan2(Math.sin(angle - last), Math.cos(angle - last)));
      last = angle;
      if (turned >= Math.PI * 2) { turned = 0; this.onTurn?.(); }
    });
    this.ready = new GLTFLoader().loadAsync('assets/sneaker.glb').then(g => {
      this.model = g.scene; const box = new THREE.Box3().setFromObject(g.scene);
      g.scene.position.sub(box.getCenter(new THREE.Vector3())); this.scene.add(g.scene);
    });
  }
  // show the chosen parts and recolour materials from a design spec
  async apply(spec) { await this.ready; this.paint(spec); }
  // picture of a design (used by a still viewer)
  async photo(spec, width = 420, height = 300, type = 'image/jpeg') {
    await this.ready; this.paint(spec);
    const r = this.renderer; r.setPixelRatio(1); r.setSize(width, height, false); r.setClearColor('#1a1c21', 1);
    this.camera.aspect = width / height; this.camera.position.set(.19, .135, .335); this.camera.lookAt(0, 0, 0);
    this.camera.updateProjectionMatrix(); r.render(this.scene, this.camera);
    return r.domElement.toDataURL(type, .85);
  }
  paint(spec) {
    const d = Object.fromEntries(spec.split(';').map(p => p.split('=')));
    this.model.traverse(o => {
      const [, group, variant] = o.name.split('_');
      if (o.name.startsWith('Sn_') && group in d) o.visible = variant === d[group];
      const m = o.material; if (!m) return;
      const name = m.name; if (d[name]) m.color.set(d[name]);
      if (UPPER.includes(name)) { m.roughness = LOOK[d.Material]; m.bumpMap = this.textures[d.Material] || null; m.bumpScale = 1.5; m.needsUpdate = true; }
    });
  }
}
let still;
export const photo = (...args) => (still ??= new ShoeViewer(document.createElement('canvas'), true)).photo(...args);
