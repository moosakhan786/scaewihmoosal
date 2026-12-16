import { core, $, el, money, call, looks } from './app.js';
import { ShoeViewer, photo } from './viewer.js';
const viewer = new ShoeViewer($('#view'));
viewer.controls.autoRotateSpeed = 7;
let current = 0;
function show(i) {
  current = i; viewer.apply(looks[i].spec);
  $('#lookName').textContent = looks[i].name;
  $('#lookLink').href = `studio.html?look=${i}`;
}
viewer.onTurn = () => show((current + 1) % looks.length);   // new look every rotation
show(0);
for (const [i, look] of looks.entries()) {
  const img = el('img', { alt: look.name }), q = call(core.quote(look.spec));
  $('#editions').append(el('a', { className: 'card', href: `studio.html?look=${i}` }, img,
    el('h3', { textContent: look.name }), el('p', { textContent: q.items[0].name }), el('b', { textContent: money(q.items[0].price) })));
  img.src = await photo(look.spec);
}
