/* Made from ui/snapshot.ts by "npm run build". Change that file, not this one. */ // Pictures of the Dashboard diagram.
//  1. "Copy as image" button on the Dashboard: copies the diagram (as on screen: numbers hidden when the eye button is on) to the clipboard.
//  2. A snapshot of the newest cycle with real numbers is uploaded to the server (PUT /api/snapshot) so the Telegram bot can send it
//     with the time it was taken. Uploaded a few seconds after the page opens and after every real edit, and only when the numbers changed.
// The picture is drawn off-screen at the SAME width as the diagram card on screen (snapCardW), so it has exactly the same shape.
// Needs html-to-image (static/vendor) and the globals of app.js (calcAll, diagram, K, S, hideNums, maskIn, icon, notify), which are only used when a function runs.

let snapCardW = 0;   // width of the diagram card as drawn on screen; fitDiagram() in app.js updates it whenever the Dashboard is shown
let snapSig                = null, snapBusy = false, snapTimer      = null, fontCSS                = null;
// Drawing the picture is heavy (about a second of frozen page on a phone), so it is only drawn when the numbers really changed:
// the signature is worked out from the diagram's text alone, without drawing anything. It no longer includes the window width,
// so a phone and a laptop no longer replace each other's picture on every visit.
// SNAP_LOOK changes whenever the way the picture is drawn changes, so the picture on the server is replaced once even when no
// number changed (v2, 15 Dec 2026: the Safari fixes; the pictures Safari had drawn before were broken; v3, 23 Dec 2026: the same
// for Telegram on the iPhone).
const SNAP_LOOK = 'v3';
const snapTextSig = (k      ) => snapHash(SNAP_LOOK + '|' + diagram(k, 1400).replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' '));
const touchScreen = () => matchMedia('(hover:none)').matches || innerWidth <= 900;
// Google sends Nunito as 5 language sets x 4 weights (930 KB once packed into the picture), but it is one variable font file per set
// and the diagram only uses the Latin set: keep that one rule, for every weight at once (66 KB). Anything unexpected: keep the Latin rules as they are.
function slimFonts(css        ) {
  const latin = (css.match(/@font-face\s*{[^}]*}/g) || []).filter(b => /unicode-range:[^;]*U\+0+-0*FF\b/i.test(b));
  if (!latin.length) return css;
  const files = new Set(latin.map(b => (b.match(/url\(([^)]{0,80})/) || [])[1]));
  return files.size === 1 ? latin[0].replace(/font-weight:\s*[^;]+;/, 'font-weight: 500 900;') : latin.join('\n');
}
const idle = () => new Promise      (r => (window.requestIdleCallback            ? requestIdleCallback(() => r(), {timeout: 4000}) : setTimeout(r, 200)));

const latestK = () => calcAll().reduce((a, b) => (b.c.payday > a.c.payday ? b : a));
const snapHash = (s        ) => { let h = 5381; for (let i = 0; i < s.length; i++) h = ((h << 5) + h + s.charCodeAt(i)) | 0; return (h >>> 0).toString(36); };
// Safari's engine, also inside other apps: Telegram on the iPhone uses it but leaves the word "Safari" out of the browser's name.
const isSafari = () => /applewebkit/i.test(navigator.userAgent) && !/chrom(e|ium)|android/i.test(navigator.userAgent);
const inTelegram = () => !!(window.Telegram && Telegram.WebApp && Telegram.WebApp.initData);

// Draws the diagram card, off-screen, the same size as on screen, and turns it into a PNG. Returns {blob, sig}; sig changes when any text on it changes.
// The library copies the computed style of ordinary elements but not of the SVG arrows, so each arrow gets its dashes, line ends and shadow written onto it first.
async function diagramPng(k      , {hide = false} = {}) {
  const host = document.createElement('div');
  host.style.cssText = 'position:fixed;left:-20000px;top:0;pointer-events:none';
  host.innerHTML = '<div class="snapbg"><div class="card funnelcard"></div></div>';
  document.body.appendChild(host);
  try {
    const node = host.firstElementChild               , card = node.firstElementChild               ;
    const live = document.querySelector('#view .funnelcard');   // on the Dashboard: measure the real card right now (the remembered width can be a few pixels stale)
    if (live) snapCardW = live.getBoundingClientRect().width;
    card.style.width = (snapCardW || 1450) + 'px';
    const cs = getComputedStyle(card), padX = parseFloat(cs.paddingLeft) + parseFloat(cs.paddingRight);
    card.innerHTML = diagram(k, card.clientWidth - padX);   // the same room fitDiagram() gives the diagram on screen
    const need = card.querySelector             ('.diagram') .offsetWidth + padX + (card.offsetWidth - card.clientWidth);
    if (need > card.offsetWidth) card.style.width = need + 'px';   // a narrow window scrolls sideways on screen; the picture shows the whole diagram
    card.querySelectorAll('.diagram svg path, .diagram svg polygon').forEach(e => {
      const c = getComputedStyle(e);
      e.setAttribute('style', `stroke-dasharray:${c.strokeDasharray};stroke-dashoffset:${c.strokeDashoffset};stroke-linecap:${c.strokeLinecap};filter:${c.filter}`);
    });
    if (isSafari()) safariFixes(card);
    if (hide) maskIn(host);
    if (document.fonts && document.fonts.ready) await document.fonts.ready;
    const sig = snapHash(node.textContent + '|' + Math.round(card.offsetWidth));   // text and width: a different window width gives a differently shaped picture
    // one try per quality: a very large PNG could be refused by the server (4 MB limit), so fall back to a smaller picture
    let blob = null;
    if (!fontCSS) fontCSS = slimFonts(await htmlToImage.getFontEmbedCSS(node));   // the fonts are downloaded and packed in once, not for every picture
    // Phones draw the bot's picture a little smaller: far less work. Safari only draws whole-number scales correctly: at 1.5x
    // everything past two thirds of the width came out wrong (a pale panel over the right third), so Safari uses 2x and 1x.
    const ratios = isSafari() ? [2, 1] : (touchScreen() && !hide ? [1.5, 1] : [2, 1.5, 1]);
    for (const ratio of ratios) {
      const opt = {pixelRatio: ratio, fontEmbedCSS: fontCSS, includeStyleProperties: snapProps()};
      if (isSafari()) await htmlToImage.toBlob(node, opt);   // Safari draws images only on the second try
      blob = await htmlToImage.toBlob(node, opt);
      if (blob && blob.size < 3.5e6) break;
    }
    if (!blob) throw new Error('no picture');
    return {blob, sig};
  } finally { host.remove(); }
}

// The style properties html-to-image copies onto each element of the picture: all of them, except Safari's new corner-*-shape.
// With those set, Safari writes every rounded corner as "corner: superellipse(1) 18px", a form it then cannot read back
// when it draws the picture, so in Safari (iPhone and Mac) every box lost its rounded corners. Without them it writes plain
// border-radius. Chrome has no such properties, so nothing changes there.
let snapPropList                  = null;
function snapProps() {
  if (!snapPropList) {
    const s = getComputedStyle(document.documentElement);
    snapPropList = Array.from({length: s.length}, (_, i) => s[i]).filter(n => !/^corner-/.test(n));
  }
  return snapPropList;
}

// Two more things Safari (iPhone and Mac) draws wrongly inside the picture, found by drawing it in WebKit with Playwright:
//  1. A soft outer box-shadow becomes a hard grey block beside every box. Inner shadows are fine. So each outer shadow becomes
//     a drop-shadow filter (the first, largest one; a filter's blur is about half a box-shadow's). The card's own shadow falls
//     outside the picture, so it is simply dropped.
//  2. The card's slanted glass gradient stops two thirds of the way across when the card has a border, leaving a pale panel
//     on the right. The 1 px white edge is drawn as an inner shadow instead, with 1 px more padding, so nothing moves.
function safariFixes(card             ) {
  const cs = getComputedStyle(card), bw = parseFloat(cs.borderTopWidth) || 0;
  if (bw) {
    const ring = `inset 0 0 0 ${bw}px ${cs.borderTopColor}`;
    card.style.padding = ['Top', 'Right', 'Bottom', 'Left'].map(d => (parseFloat(cs['padding' + d                ]) + bw) + 'px').join(' ');
    card.style.border = '0';
    card.style.boxShadow = cs.boxShadow === 'none' ? ring : ring + ', ' + cs.boxShadow;
  }
  for (const el of [card, ...card.querySelectorAll             ('*')]) {
    const bs = getComputedStyle(el).boxShadow;
    if (!bs || bs === 'none') continue;
    const parts = bs.split(/,(?![^(]*\))/).map(s => s.trim()), outer = parts.filter(p => !/\binset\b/.test(p));
    if (!outer.length) continue;
    el.style.boxShadow = parts.filter(p => /\binset\b/.test(p)).join(', ') || 'none';
    if (el === card) continue;
    const color = (outer[0].match(/rgba?\([^)]*\)|#[0-9a-f]+/i) || ['rgba(30,40,100,.2)'])[0];
    const [x = 0, y = 0, blur = 0] = outer[0].replace(color, '').trim().split(/\s+/).map(parseFloat);
    el.style.filter = `drop-shadow(${x}px ${y}px ${blur / 2}px ${color})`;
  }
}

const downloadBlob = (blob      , name        ) => { const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = name; document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 4000); };

function snapFlash(btn             , tip        ) {   // a check mark for a moment, then back to the normal icon
  btn.innerHTML = icon('check', 'filled', 24); btn.dataset.tip = tip; btn.classList.add('ok');
  setTimeout(() => { btn.innerHTML = icon('copy', 'regular', 24); btn.dataset.tip = 'Copy as image'; btn.classList.remove('ok'); }, 1800);
}

// Inside Telegram, when the picture cannot be copied (Android never allows it): the bot sends it to the visitor's own chat.
async function sendToChat(blob      , label        ) {
  const r = await fetch('/api/telegram/picture?label=' + encodeURIComponent(label), {method: 'POST', headers: {'Content-Type': 'image/png'}, body: blob});
  if (!r.ok) throw new Error('send ' + r.status);
  notify({title: 'Sent to your chat', text: 'Telegram does not allow copying pictures here, so the bot sent it to your chat. Close this app to see it.', ok: 'OK', icon: 'check'});
}

async function copyDiagramImage(btn             ) {
  if (btn.classList.contains('busy')) return;
  btn.classList.add('busy');
  const k = K(), name = `Where your salary goes - ${k.c.label}.png`;
  const made = diagramPng(k, {hide: hideNums}).then(r => r.blob);   // a promise: Safari wants the clipboard call made straight from the click
  try {
    if (!(navigator.clipboard && window.ClipboardItem) || inTelegram() && /android/i.test(navigator.userAgent)) throw new Error('no clipboard');
    await navigator.clipboard.write([new ClipboardItem({'image/png': made})]);
    snapFlash(btn, 'Copied');
  } catch (e) {
    try {   // clipboard not available or refused: save the picture instead (inside Telegram files cannot be saved either, so the bot sends it)
      if (inTelegram()) { await sendToChat(await made, k.c.label); snapFlash(btn, 'Sent to your chat'); }
      else { downloadBlob(await made, name); snapFlash(btn, 'Saved as a file'); }
    } catch (e2) { notify({title: inTelegram() ? 'Could not send the picture' : 'Could not make the picture', text: 'Please try again.', ok: 'OK'}); }
  } finally { btn.classList.remove('busy'); }
}

// ---------- snapshot for the Telegram bot ----------
function snapSchedule(delay = 6000) {
  if (typeof GUEST !== 'undefined' && GUEST) return;   // the demo never uploads anything
  clearTimeout(snapTimer); snapTimer = setTimeout(() => snapUpload(), delay);
}
// Drawing takes about a second of a laptop's time and several seconds of a phone's, during which the page cannot scroll or react.
// So on phones and tablets the drawing waits until the visitor is not using the page: when they leave it (another app, the
// lock screen) or after QUIET ms without a touch. Laptops draw when the browser is idle. The check whether a new picture is
// needed at all is cheap and runs straight away.
const QUIET = 45000;
let snapPending = false, lastInput = Date.now(), quietTimer      = null;
['pointerdown', 'touchstart', 'keydown', 'wheel', 'scroll'].forEach(ev => addEventListener(ev, () => { lastInput = Date.now(); }, {passive: true, capture: true}));
function armQuiet() {
  clearTimeout(quietTimer);
  quietTimer = setTimeout(() => { if (!snapPending) return; if (Date.now() - lastInput >= QUIET) snapUpload(true); else armQuiet(); }, Math.max(1000, QUIET - (Date.now() - lastInput)));
}
document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'hidden' && snapPending) snapUpload(true); });
async function snapUpload(now          ) {
  if (snapBusy) return;
  snapBusy = true;
  try {
    const k = latestK(); if (!k || untracked(k.c)) { snapPending = false; return; }   // a cycle that is not tracked has no diagram
    if (snapSig === null) { const m = await fetch('/api/snapshot/meta'); snapSig = m.ok ? ((await m.json()).sig || '') : ''; }
    const sig = snapTextSig(k);
    if (sig === snapSig) { snapPending = false; return; }   // nothing changed since the picture on the server: nothing is drawn at all
    if (touchScreen() && !now && document.visibilityState === 'visible') { snapPending = true; armQuiet(); return; }   // phones: later, see above
    if (!touchScreen()) await idle();
    const {blob} = await diagramPng(k);
    const r = await fetch(`/api/snapshot?rev=${S._rev || 0}&sig=${sig}&label=${encodeURIComponent(k.c.label)}`, {method: 'PUT', headers: {'Content-Type': 'image/png'}, body: blob, keepalive: blob.size < 6e4});
    if (r.ok || r.status === 409) { snapSig = sig; snapPending = false; }   // 409: the server already has a newer one from another tab or device
  } catch (e) { /* the picture is a bonus; never bother the user */ }
  finally { snapBusy = false; }
}
setInterval(() => { if (!document.hidden) snapSchedule(500); }, 10 * 60 * 1000);   // a page left open all day keeps the picture fresh (uploads only when numbers changed)
