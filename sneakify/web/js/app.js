// Shared components and services
import createCore from '../wasm/core.js';
import { firebaseConfig, ADMIN_EMAIL, FOOTER } from './config.js';

export const core = await createCore();
export const $ = s => document.querySelector(s);
export const money = n => 'Rs ' + Math.round(n).toLocaleString('en-PK');
export const looks = JSON.parse(core.looks());
export const el = (tag, props = {}, ...kids) => {
  const node = Object.assign(document.createElement(tag), props); node.append(...kids); return node;
};
export const call = json => { const r = JSON.parse(json); if (!r.ok) throw new Error(r.error); return r; };
export function toast(msg) {
  const t = el('div', { className: 'toast', textContent: msg }); document.body.append(t); setTimeout(() => t.remove(), 3500);
}
export class Cart {
  static key = 'sneakify.cart';
  static all() {
    try { return JSON.parse(localStorage.getItem(this.key)).map((x, i) => typeof x === 'string' ? { id: 'old' + i, spec: x } : x); }
    catch { return []; }
  }
  static save(items) { localStorage.setItem(this.key, JSON.stringify(items)); header(); }
  static add(spec, img) {
    const items = this.all();
    if (items.length >= 20) throw new Error('Maximum 20 pairs per order');
    this.save([...items, { id: Date.now().toString(36), spec, img }]);
  }
  static update(id, spec, img) { this.save(this.all().map(x => x.id === id ? { id, spec, img } : x)); }
  static remove(id) { this.save(this.all().filter(x => x.id !== id)); }
}
function header() {
  const links = [['index.html','Home'], ['studio.html','Studio'], ['cart.html',`Cart (${Cart.all().length})`]];
  const here = location.pathname.split('/').pop() || 'index.html';
  const bar = el('header', {}, el('a', { href: 'index.html', className: 'logo', innerHTML: 'SNEAK<b>IFY</b>' }),
    el('nav', {}, ...links.map(([href, text]) => el('a', { href, textContent: text, className: href === here ? 'on' : '' }))));
  document.querySelector('header')?.remove(); document.body.prepend(bar);
}
header();
document.querySelector('footer').textContent = FOOTER;
addEventListener('storage', header);

// Database layer: one interface, Firebase when configured, browser storage for demo
class LocalStore {
  live = false;
  async addOrder(o) { const k = 'sneakify.orders'; localStorage.setItem(k, JSON.stringify([...JSON.parse(localStorage.getItem(k) || '[]'), o])); }
}
class FirebaseStore {
  live = true;
  async init() {
    const base = 'https://www.gstatic.com/firebasejs/11.0.2/firebase-';
    const [app, fs, auth] = await Promise.all(['app', 'firestore', 'auth'].map(m => import(base + m + '.js')));
    const a = app.initializeApp(firebaseConfig);
    Object.assign(this, { fs, auth, db: fs.getFirestore(a), session: auth.getAuth(a) }); return this;
  }
  addOrder(o) { return this.fs.addDoc(this.fs.collection(this.db, 'orders'), { ...o, createdAt: this.fs.serverTimestamp() }); }
  async orders() {
    const q = this.fs.query(this.fs.collection(this.db, 'orders'), this.fs.orderBy('createdAt', 'desc'));
    return (await this.fs.getDocs(q)).docs.map(d => ({ id: d.id, ...d.data() }));
  }
  onUser(fn) { this.auth.onAuthStateChanged(this.session, u => fn(u, !!u && u.email === ADMIN_EMAIL)); }
  signIn() { return this.auth.signInWithPopup(this.session, new this.auth.GoogleAuthProvider()); }
  signOut() { return this.auth.signOut(this.session); }
}
export const store = async () => firebaseConfig.apiKey ? new FirebaseStore().init() : new LocalStore();
