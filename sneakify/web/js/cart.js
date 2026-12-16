import { core, $, el, money, call, toast, Cart, store } from './app.js';
const PHONE = /^03\d{9}$/;                       // Pakistani mobile: 11 digits starting 03
const note = text => { $('#note').textContent = text; if (text) toast(text); };
function render() {
  const cart = Cart.all(); $('#items').replaceChildren(); $('#total').textContent = ''; $('#form').hidden = !cart.length;
  if (!cart.length) return $('#items').append(el('p', { textContent: 'Your cart is empty.' }), el('a', { className: 'btn', href: 'studio.html', textContent: 'Design a pair' }));
  try {
    const q = call(core.quote(cart.map(x => x.spec).join('\n')));
    q.items.forEach((item, i) => {
      const { id, spec, img } = cart[i], href = `studio.html?edit=${id}`;
      $('#items').append(el('div', { className: 'line' },
        el('a', { href }, el('img', { src: img || 'assets/icon.svg', alt: 'Your design' })),
        el('a', { href, className: 'grow', innerHTML: '<small>Tap to view or edit</small>' }, el('div', { textContent: `${item.name} · EU ${spec.match(/size=(\d+)/)[1]}` })),
        el('b', { textContent: money(item.price) }),
        el('button', { textContent: 'Remove', onclick: () => { Cart.remove(id); render(); } })));
    });
    $('#total').textContent = `Delivery ${q.shipping ? money(q.shipping) : 'free'} · Total ${money(q.total)}`;
  } catch (e) { note(e.message); $('#items').append(el('button', { textContent: 'Clear cart', onclick: () => { Cart.save([]); render(); } })); }
}
$('#phone').oninput = e => {
  const v = e.target.value = e.target.value.replace(/\D/g, '').slice(0, 11);
  $('#phoneError').hidden = !v || PHONE.test(v);
};
const HELP = {
  'permission-denied': 'Firebase refused the order. Publish the rules from firebase/firestore.rules.',
  'not-found': 'Create a Firestore Database in your Firebase console.',
  timeout: 'No reply from Firebase. Check your internet and that Firestore Database exists.'
};
$('#order').onclick = async () => {
  const name = $('#cname').value.trim(), phone = $('#phone').value, address = $('#address').value.trim();
  if (name.length < 2) return note('Enter your full name.');
  if (!PHONE.test(phone)) return note('Enter a Pakistani mobile number like 03001010111.');
  if (address.length < 8) return note('Enter your full delivery address (at least 8 characters).');
  const button = $('#order'); button.disabled = true; button.textContent = 'Placing order…'; note('');
  try {
    const items = Cart.all().map(x => x.spec), q = call(core.quote(items.join('\n'))), db = await store();
    const wait = new Promise((_, no) => setTimeout(() => no({ code: 'timeout' }), 15000));
    const saved = await Promise.race([db.addOrder({ name, phone, address, items, total: q.total }), wait]);
    Cart.save([]); render();
    $('#items').replaceChildren(el('h3', { textContent: 'Order placed. Thank you!' }),
      el('p', { textContent: `Order ${saved?.id ?? ''} · ${money(q.total)} · cash on delivery` }));
  } catch (e) { note(HELP[e.code] ?? 'Order failed: ' + e.message); }
  button.disabled = false; button.textContent = 'Place order (cash on delivery)';
};
addEventListener('storage', render);
render();
