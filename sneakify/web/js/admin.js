import { core, $, el, money, toast, store } from './app.js';
const HEAD = ['Order ID', 'Date', 'Customer', 'Phone', 'Address', 'Pairs', 'Designs', 'Total (PKR)', 'Price check'];
let rows = [];
// the admin re-prices every order with the C++ core, so edited totals are flagged
function row(o) {
  const q = JSON.parse(core.quote(o.items.join('\n')));
  return [o.id, o.createdAt?.toDate().toLocaleString() ?? '', o.name, o.phone, o.address, o.items.length, o.items.join(' | '),
    o.total, q.ok && Math.abs(q.total - o.total) < .01 ? 'OK' : 'CHECK'];
}
const draw = () => $('#table').replaceChildren(...[HEAD, ...rows].map((r, i) =>
  el('tr', {}, ...r.map((c, j) => el(i ? 'td' : 'th', { textContent: j === 7 && i ? money(c) : c })))));
const db = await store();
if (!db.live) $('#status').textContent = 'Admin is locked until Firebase is set up in js/config.js.';
else db.onUser(async (user, isAdmin) => {
  $('#login').hidden = !!user; $('#logout').hidden = !user; $('#excel').hidden = !isAdmin; rows = []; $('#table').replaceChildren();
  if (!user) return $('#status').textContent = 'Owner sign-in required.';
  if (!isAdmin) return $('#status').textContent = 'This account has no access.';
  try { rows = (await db.orders()).map(row); $('#status').textContent = `${rows.length} orders`; draw(); }
  catch (e) { $('#status').textContent = 'Could not load orders: ' + e.message; }
});
$('#login').onclick = () => db.signIn().catch(e => toast(e.message));
$('#logout').onclick = () => db.signOut();
$('#excel').onclick = () => {
  const sheet = XLSX.utils.aoa_to_sheet([HEAD, ...rows]); sheet['!cols'] = HEAD.map(() => ({ wch: 20 }));
  const book = XLSX.utils.book_new(); XLSX.utils.book_append_sheet(book, sheet, 'Orders');
  XLSX.writeFile(book, 'sneakify-orders.xlsx');
};
