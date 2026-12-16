import { core, $, el, money, call, toast, Cart, looks } from './app.js';
import { ShoeViewer, photo } from './viewer.js';
const viewer = new ShoeViewer($('#view')), studio = new core.Studio();
const PARTS = { Sn_Main: 'Upper', Sn_Facing: 'Lace panel', Sn_Accent: 'Toe', Sn_CollarColor: 'Collar', Sn_TongueColor: 'Tongue',
  Sn_Sole: 'Sole', Sn_Lace: 'Laces', Sn_SideColor: 'Side design', Sn_HeelColor: 'Heel detail' };
const inputs = {};
let spec;
function run(action) {
  try {
    const r = call(action()); spec = r.spec; $('#name').textContent = r.name; $('#price').textContent = money(r.price);
    for (const [k, v] of spec.split(';').map(p => p.split('='))) if (inputs[k]) inputs[k].value = v;
    viewer.apply(spec);
  } catch (e) { toast(e.message); }
}
function field(key, label, input, action) {
  inputs[key] = input; input.onchange = () => run(() => action(input.value));
  $('#panel').append(el('label', {}, label, input));
}
const select = values => el('select', {}, ...values.map(v => el('option', { textContent: v })));
for (const [key, values] of Object.entries(JSON.parse(core.options())))
  field(key, key, select(Object.keys(values)), v => studio.choose(key, v));
field('size', 'EU size', select([...Array(10)].map((_, i) => 38 + i)), v => studio.size(+v));
for (const [key, label] of Object.entries(PARTS)) field(key, label, el('input', { type: 'color' }), v => studio.paint(key, v));
$('#undo').onclick = () => run(() => studio.undo());
$('#redo').onclick = () => run(() => studio.redo());
const query = new URLSearchParams(location.search);
const editing = Cart.all().find(x => x.id === query.get('edit'));
if (editing) $('#add').textContent = 'Save changes';
$('#add').onclick = async () => {
  $('#add').disabled = true;
  try {
    const img = await photo(spec);
    if (editing) { Cart.update(editing.id, spec, img); location.href = 'cart.html'; }
    else { Cart.add(spec, img); toast('Design saved to your cart'); }
  } catch (e) { toast(e.name === 'QuotaExceededError' ? 'Browser storage is full' : e.message); }
  $('#add').disabled = false;
};
$('#download').onclick = async () => {
  const href = await photo(spec, 1600, 1200, 'image/png');
  el('a', { href, download: 'my-sneakify.png' }).click();
};
run(() => studio.load(editing?.spec ?? looks[query.get('look')]?.spec ?? 'edition=Classic'));
for (const look of looks) {
  const img = el('img', { alt: look.name });
  $('#looks').append(el('button', { title: look.name, onclick: () => run(() => studio.load(look.spec)) }, img, look.name));
  img.src = await photo(look.spec);
}
