"""Make every picture and animation in the README (docs/media/) from the guest demo's random data, never real data.

    uv run --with playwright --with pillow python tools/make_readme_media.py              # everything
    uv run --with playwright --with pillow python tools/make_readme_media.py miniapp      # only some parts: site (also the chats and the hero), tour, miniapp
    (once: uv run --with playwright playwright install chromium)

What it does:
  1. Starts the Flask app in this process on a spare port, in local mode (no database) with a dummy bot token.
  2. Opens the site in headless Chromium as a demo guest. Math.random is seeded, so every run makes the same demo data
     (the dates follow today's date). Takes the website screenshots, the phone screenshots, the tour animation
     (Chrome's screencast, timed frames) and the Dashboard picture that the bot sends.
  3. Runs the REAL bot code (telegram_bot.py) on that demo data, with Telegram and saving replaced by stubs, and records
     every screen it would show. Those screens are drawn as a Telegram-style chat and saved as animations, so the README
     shows exactly what the bot says and which buttons it offers.
  4. Photographs the site at the size it has inside Telegram (the Mini App) and draws Telegram's frame around it.
  5. Puts a hero picture together: the Dashboard in a browser window, plus two phones.

Needs ffmpeg on the PATH (Homebrew: brew install ffmpeg) for the tour animation. Output: docs/media/*.webp
"""
import asyncio
import base64
import copy
import html
import io
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
OUT = BASE / "docs" / "media"
SEED = 20261126

# local mode, a dummy bot: nothing here may reach the real database or Telegram
for k in ("DATABASE_URL", "SLIPS_DATABASE_URL", "SITE_PASSWORD", "GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET"):
    os.environ[k] = ""
os.environ["TELEGRAM_BOT_TOKEN"] = "demo-token"
os.environ["TELEGRAM_ALLOWED_IDS"] = "1"
os.environ["GUEST_DEMO"] = "1"
sys.path.insert(0, str(BASE))

from PIL import Image  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

SEEDED_RANDOM = """(() => { let s = %d >>> 0;
  Math.random = () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; })();""" % SEED
CLEAN = ".wrap > .note{display:none !important} *{caret-color:transparent !important}"   # no demo banner, no blinking caret


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def start_server():
    import app as webapp

    webapp.DATABASE_URL = None
    port = free_port()
    threading.Thread(target=lambda: webapp.app.run(port=port, use_reloader=False, debug=False), daemon=True).start()
    time.sleep(1.5)
    return f"http://127.0.0.1:{port}"


def save_webp(png_bytes_or_img, name, quality=90, width=None):
    im = png_bytes_or_img if isinstance(png_bytes_or_img, Image.Image) else Image.open(io.BytesIO(png_bytes_or_img))
    im = im.convert("RGB")
    if width and im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    im.save(OUT / name, "WEBP", quality=quality, method=6)
    print(f"  {name}: {im.width}x{im.height}, {(OUT / name).stat().st_size // 1024} KB")


# ---------------------------------------------------------------------------------------------------------------------
# 1. The website
# ---------------------------------------------------------------------------------------------------------------------
async def open_demo(browser, url, **ctx_args):
    ctx = await browser.new_context(**ctx_args)
    await ctx.add_init_script(SEEDED_RANDOM)
    page = await ctx.new_page()
    await page.goto(url + "/login")
    await page.evaluate("fetch('/guest', {method: 'POST'})")
    await page.goto(url + "/")
    await page.add_style_tag(content=CLEAN)
    await page.wait_for_function("typeof S !== 'undefined' && S && document.querySelector('#view .funnelcard')")
    await page.wait_for_timeout(2500)
    return ctx, page


async def go(page, tab, sub=None, wait=1400):
    js = {"wealth": f"wealthTab='{sub}';", "spend": f"spendTab='{sub}';"}.get(tab, "") if sub else ""
    await page.evaluate(f"{js} tab='{tab}'; render(); scrollTo(0, 0)")
    await page.wait_for_timeout(wait)


async def website(browser, url):
    print("Website screenshots")
    ctx, page = await open_demo(browser, url, viewport={"width": 1440, "height": 900}, device_scale_factor=2)
    shots = {}

    async def shot(name, height):
        await page.set_viewport_size({"width": 1440, "height": height})
        await page.wait_for_timeout(900)
        shots[name] = await page.screenshot()

    async def grid(name, file, scroll_js=None):
        """One picture of the README's grid: every one is the same 1440 x 900 window, so the grid lines up."""
        await page.set_viewport_size({"width": 1440, "height": 900})
        await page.wait_for_timeout(700)
        if scroll_js:
            await page.evaluate(scroll_js)
            await page.wait_for_timeout(900)
        save_webp(await page.screenshot(), file, width=1440)

    await go(page, "dash")
    await shot("dashboard", 1330)   # only for the hero picture: KPI cards and most of the diagram
    await grid("dashboard", "dashboard.webp", "scrollTo(0, 296)")   # the diagram
    await page.evaluate("spendParts = new Set(['daily']); render()")   # the Daily budget only: day-sized bars and the daily cap line (all spending has the rent spike on payday)
    await page.wait_for_timeout(1200)
    await grid("charts", "charts.webp", """(() => { const h = [...document.querySelectorAll('#view *')].find(e => e.children.length < 3 && /^Spending breakdown/.test(e.textContent.trim()));
        scrollTo(0, h.getBoundingClientRect().top + scrollY - 40); trendToEnd(); })()""")
    await page.evaluate("spendParts = new Set(SPEND_PARTS.map(s => s[0])); render()")

    for tab, sub, file in (("wealth", "stocks", "wealth-stocks.webp"), ("wealth", "gold", "wealth-gold.webp"), ("wealth", "savings", "wealth-cash.webp"),
                           ("spend", "daily", "spending.webp"), ("cycles", None, "pay-cycles.webp")):
        await go(page, tab, sub)
        await grid(tab, file)

    await go(page, "dash")
    await page.evaluate("hideNums = true; render()")
    await grid("privacy", "privacy.webp")
    await page.evaluate("hideNums = false; localStorage.removeItem('dfHide'); render()")

    # the Dashboard picture the bot sends (the website draws it; this is the same function)
    b64 = await page.evaluate("""async () => { const {blob} = await diagramPng(K()); const b = new Uint8Array(await blob.arrayBuffer());
        let s = ''; for (let i = 0; i < b.length; i += 8192) s += String.fromCharCode(...b.subarray(i, i + 8192)); return btoa(s); }""")
    summary_png = base64.b64decode(b64)
    state = json.loads(await page.evaluate("JSON.stringify(S)"))
    await ctx.close()
    return shots, summary_png, state


async def phones(browser, url):
    print("Phone screenshots")
    ctx, page = await open_demo(browser, url, viewport={"width": 390, "height": 844}, device_scale_factor=3, is_mobile=True, has_touch=True)
    out = {}
    for name, tab, sub in (("dash", "dash", None), ("spend", "spend", "daily"), ("wealth", "wealth", "stocks")):
        await go(page, tab, sub, wait=1800)
        out[name] = await page.screenshot()
    await ctx.close()
    return out


async def tour(browser, url, tmp):
    """A short tour of the site, recorded with Chrome's screencast (a frame each time the page changes, with its time)."""
    print("Website tour (recording)")
    ctx, page = await open_demo(browser, url, viewport={"width": 1440, "height": 900}, device_scale_factor=1)
    frames = []
    cdp = await ctx.new_cdp_session(page)

    def on_frame(ev):
        frames.append((ev["metadata"]["timestamp"], base64.b64decode(ev["data"])))
        asyncio.ensure_future(cdp.send("Page.screencastFrameAck", {"sessionId": ev["sessionId"]}))

    cdp.on("Page.screencastFrame", on_frame)
    await cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 95, "everyNthFrame": 1})

    async def click_nav(t, wait):
        await page.click(f'.nav[data-t="{t}"]')
        await page.wait_for_timeout(wait)

    async def smooth(y, wait):
        await page.evaluate(f"scrollTo({{top: {y}, behavior: 'smooth'}})")
        await page.wait_for_timeout(wait)

    await page.wait_for_timeout(2200)   # starts on the finished Dashboard (the first frame is what a still preview shows)
    await smooth(1180, 2600)
    await smooth(0, 1200)
    await click_nav("wealth", 1500)
    await page.evaluate("setWealthTab('stocks')")
    await page.wait_for_timeout(2000)
    await page.evaluate("setWealthTab('gold')")
    await page.wait_for_timeout(1800)
    await click_nav("spend", 2200)
    await smooth(420, 1800)
    await smooth(0, 900)
    await page.click("#eye")
    await page.wait_for_timeout(1600)
    await page.click("#eye")
    await page.wait_for_timeout(900)
    await click_nav("dash", 2600)   # back to the Dashboard with its entrance animation; the loop then starts again
    await cdp.send("Page.stopScreencast")
    await ctx.close()

    # frames -> a timed list for ffmpeg
    frames.sort(key=lambda f: f[0])
    d = Path(tmp) / "tour"
    d.mkdir()
    lines = []
    for i, (ts, jpg) in enumerate(frames):
        (d / f"{i:05d}.jpg").write_bytes(jpg)
        nxt = frames[i + 1][0] if i + 1 < len(frames) else ts + 1.5
        lines += [f"file '{d / f'{i:05d}.jpg'}'", f"duration {max(nxt - ts, 0.01):.3f}"]
    lines.append(f"file '{d / f'{len(frames) - 1:05d}.jpg'}'")
    (d / "list.txt").write_text("\n".join(lines))
    target = OUT / "tour.webp"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(d / "list.txt"),
                    "-vf", "fps=15,scale=1200:-1:flags=lanczos", "-c:v", "libwebp_anim", "-lossless", "0", "-q:v", "80",
                    "-compression_level", "6", "-loop", "0", str(target)], check=True)
    print(f"  tour.webp: {len(frames)} frames, {target.stat().st_size // 1024} KB")


# ---------------------------------------------------------------------------------------------------------------------
# 2. The Telegram bot: the real bot code on the demo data, its screens drawn as a chat
# ---------------------------------------------------------------------------------------------------------------------
class Bot:
    """Runs telegram_bot.py with stubs: Telegram calls are recorded, saving keeps the state in memory."""

    def __init__(self, state, summary_png, tmp):
        import telegram_bot as tb

        self.tb, self.state, self.sent = tb, copy.deepcopy(state), []
        base = Path(tmp) / "botbase"
        (base / "static").mkdir(parents=True)
        (base / "data").mkdir()
        shutil.copy(BASE / "static" / "categories.json", base / "static" / "categories.json")
        taken = datetime.now(timezone.utc) - timedelta(minutes=7)

        def save(s, rev, _force):
            s["_rev"] = rev + 1
            self.state = copy.deepcopy(s)
            return s["_rev"]

        tb.configure(load=lambda: copy.deepcopy(self.state), save=save, db=None, base=base,
                     snap=lambda: {"png": summary_png, "taken_at": taken, "label": tb.latest(self.state)["label"], "rev": self.state.get("_rev", 0)})
        tb.api = lambda method, **p: (self.sent.append((method, p)), {"ok": True})[1]
        tb.api_upload = lambda method, fields, *a: (self.sent.append((method, fields)), {"ok": True})[1]

    def text(self, t):
        return self.tb.on_text(1, t)

    def tap(self, screen, label):
        for row in screen[1]:
            for t, data in row:
                if t == label or t.startswith(label):
                    return t, self.tb.on_callback(1, 1, data)
        raise KeyError(f"no button {label!r} in {[t for r in screen[1] for t, _ in r]}")


def bot_scenes(state, summary_png, tmp):
    """Each scene is a list of frames; a frame is (messages, milliseconds). Messages: ('out', text) or ('in', html, rows, tapped)."""
    bot = Bot(state, summary_png, tmp)
    tb = bot.tb
    scenes = {}

    # quick add: "25k coffee" -> budget -> category -> date -> saved
    f, chat = [], []
    f.append(([], 900, ""))
    f.append(([], 1300, "25k coffee"))
    chat.append(("out", "25k coffee"))
    f.append((list(chat), 700, ""))
    s1 = bot.text("25k coffee")
    chat.append(("in", s1[0], s1[1], None))
    f.append((list(chat), 1500, ""))
    for label in ("Daily budget", "Food & drink", "Today"):
        cur = chat[-1]
        chat[-1] = ("in", cur[1], cur[2], label)
        f.append((list(chat), 650, ""))
        tapped, nxt = bot.tap((cur[1], cur[2]), label)
        chat[-1] = ("in", nxt[0], nxt[1], None)
        f.append((list(chat), 1500 if label != "Today" else 3800, ""))
    scenes["quick-add"] = f

    # a payment from the iPhone waits on hold -> Add now -> budget, category -> check and save -> saved
    bot.sent.clear()
    f, chat = [], []
    tb.inbox_receive("Spending from GoPay: Rp18.500 sent to KOPI SENJA.")
    _, msg = bot.sent[-1]
    chat.append(("in", msg["text"], [[(b["text"], b["callback_data"]) for b in r] for r in msg["reply_markup"]["inline_keyboard"]], None))
    f.append(([], 700, ""))
    f.append((list(chat), 2000, ""))
    for label in ("Add now", "Daily budget", "Food & drink", "Save"):
        cur = chat[-1]
        chat[-1] = ("in", cur[1], cur[2], label)
        f.append((list(chat), 650, ""))
        tapped, nxt = bot.tap((cur[1], cur[2]), label)
        chat[-1] = ("in", nxt[0], nxt[1], None)
        f.append((list(chat), 2400 if label == "Food & drink" else 1500 if label != "Save" else 3800, ""))
    scenes["on-hold"] = f

    # menu -> finance summary (the photo) ; then view the Daily budget
    bot.sent.clear()
    f, chat = [], []
    f.append(([], 700, "/menu"))
    chat.append(("out", "/menu"))
    m = bot.text("/menu")
    chat.append(("in", m[0], m[1], None))
    f.append((list(chat), 1600, ""))
    chat[-1] = ("in", m[0], m[1], "Finance summary")
    f.append((list(chat), 650, ""))
    bot.tap(m, "Finance summary")
    method, fields = bot.sent[-1]
    rows = [[(b["text"], b["callback_data"]) for b in r] for r in json.loads(fields["reply_markup"])["inline_keyboard"]]
    chat[-1] = ("in", m[0], m[1], None)
    chat.append(("photo", fields["caption"], rows, None))
    f.append((list(chat), 4200, ""))
    scenes["summary"] = f

    f, chat = [], []
    m = bot.text("/menu")
    chat.append(("in", m[0], m[1], None))
    f.append((list(chat), 1500, ""))
    for label in ("View, edit or delete", "Daily budget"):
        cur = chat[-1]
        chat[-1] = ("in", cur[1], cur[2], label)
        f.append((list(chat), 650, ""))
        tapped, nxt = bot.tap((cur[1], cur[2]), label)
        chat[-1] = ("in", nxt[0], nxt[1], None)
        f.append((list(chat), 1500 if label != "Daily budget" else 4200, ""))
    scenes["view"] = f
    return scenes


TG_CSS = """
*{box-sizing:border-box;margin:0}
body{background:transparent;font-family:-apple-system,BlinkMacSystemFont,'SF Pro Text','Helvetica Neue',sans-serif;-webkit-font-smoothing:antialiased}
.phone{width:390px;height:844px;border-radius:54px;padding:12px;background:#111318;box-shadow:inset 0 0 0 2px #2b2f38;position:relative}
.screen{width:100%;height:100%;border-radius:43px;overflow:hidden;position:relative;display:flex;flex-direction:column;
  background:linear-gradient(160deg,#cfe3b4 0%,#a9d1a0 35%,#8cc3a5 65%,#7fb8b2 100%)}
.screen::before{content:"";position:absolute;inset:0;opacity:.18;pointer-events:none;
  background-image:radial-gradient(circle at 20% 30%,#fff 0 2px,transparent 3px),radial-gradient(circle at 70% 60%,#fff 0 1.5px,transparent 2.5px),radial-gradient(circle at 45% 85%,#fff 0 2px,transparent 3px);
  background-size:90px 90px,70px 70px,110px 110px}
.status{height:50px;display:flex;align-items:flex-end;justify-content:space-between;padding:0 30px 6px 36px;font-weight:600;font-size:16px;color:#000;position:relative;z-index:2;background:rgba(247,247,247,.94)}
.sb{display:flex;gap:6px;align-items:center}.sb svg{fill:#000}
.island{position:absolute;left:50%;top:11px;width:122px;height:35px;border-radius:20px;background:#000;transform:translateX(-50%);z-index:3}
.head{background:rgba(247,247,247,.94);border-bottom:.5px solid rgba(0,0,0,.18);height:56px;display:flex;align-items:center;padding:0 12px;gap:10px;position:relative;z-index:2}
.back{color:#007aff;font-size:17px;display:flex;align-items:center;gap:2px;width:76px}
.back svg{width:12px;height:20px}
.who{flex:1;text-align:center;line-height:1.15}
.who b{display:block;font-size:16.5px;color:#000}
.who span{font-size:12.5px;color:#8e8e93}
.ava{width:38px;height:38px;border-radius:50%;background:linear-gradient(135deg,#ffb020,#f59a00);display:grid;place-items:center;color:#fff;font:800 15px/1 'Nunito',-apple-system,sans-serif;letter-spacing:-.3px}
.chat{flex:1;overflow:hidden;display:flex;flex-direction:column;justify-content:flex-end;padding:8px 10px 8px;gap:6px;position:relative;z-index:1}
.day{align-self:center;background:rgba(0,0,0,.22);color:#fff;font-size:13px;font-weight:600;padding:3px 10px;border-radius:12px;margin-bottom:4px}
.msg{max-width:84%;padding:7px 11px 7px 12px;border-radius:18px;font-size:15.5px;line-height:1.32;color:#000;position:relative;word-wrap:break-word;white-space:pre-wrap}
.in{align-self:flex-start;background:#fff;border-bottom-left-radius:6px}
.out{align-self:flex-end;background:#e2ffc7;border-bottom-right-radius:6px}
.msg code{font-family:ui-monospace,Menlo,monospace;font-size:14px;color:#2e6da4}
.msg .t{float:right;font-size:11.5px;color:#8e8e93;margin:8px 0 -4px 10px;line-height:1}
.out .t{color:#3fa63f}
.group{align-self:flex-start;max-width:84%;display:flex;flex-direction:column;gap:3px}
.group .msg{max-width:100%}
.kb{display:flex;flex-direction:column;gap:3px;margin-top:2px}
.kr{display:flex;gap:3px}
.btn{flex:1;min-width:0;background:rgba(0,0,0,.20);color:#fff;font-size:14.5px;font-weight:600;text-align:center;padding:9px 6px;border-radius:9px;
  white-space:nowrap;overflow:hidden;text-overflow:ellipsis;backdrop-filter:blur(8px)}
.btn.tap{background:rgba(0,0,0,.42);transform:scale(.97)}
.photo{padding:3px;width:84%}
.photo img{display:block;width:100%;border-radius:15px 15px 4px 4px}
.photo .cap{padding:6px 9px 5px}
.bar{background:rgba(247,247,247,.94);border-top:.5px solid rgba(0,0,0,.18);padding:8px 10px 30px;display:flex;align-items:center;gap:10px;position:relative;z-index:2}
.menu{background:#3d9ff5;color:#fff;font-weight:600;font-size:14px;padding:6px 11px;border-radius:15px;display:flex;align-items:center;gap:4px}
.menu.tap{background:#1f7fd2;transform:scale(.95)}
.dim{position:absolute;inset:0;background:#000;z-index:4}
.mini{position:absolute;left:0;right:0;top:54px;height:766px;border-radius:14px 14px 0 0;overflow:hidden;background:#eef1f9;z-index:5}
.mhead{height:54px;display:flex;align-items:center;justify-content:space-between;padding:0 12px;background:#eef1f9;text-align:center;line-height:1.15}
.mhead b{display:block;font-size:16px;color:#000}.mhead span{font-size:12.5px;color:#8e8e93}
.mhead i{width:36px;height:36px;border-radius:50%;background:rgba(120,125,145,.16);display:grid;place-items:center}
.mini img{display:block;width:366px;height:712px}
.touch{position:absolute;width:46px;height:46px;margin:-23px 0 0 -23px;border-radius:50%;background:rgba(27,32,51,.28);border:2px solid rgba(255,255,255,.75);z-index:6}
.phone.app .home{z-index:7}
.phone.app .status,.phone.app .island{z-index:5}.phone.app .status{background:none;color:#fff}.phone.app .status .sb{filter:invert(1)}
.field{flex:1;background:#fff;border:.5px solid rgba(0,0,0,.2);border-radius:18px;padding:8px 14px;font-size:16px;color:#c7c7cc}
.field.typed{color:#000}
.send{width:32px;height:32px;border-radius:50%;background:#3d9ff5;display:grid;place-items:center}
.mic{width:32px;height:32px;display:grid;place-items:center;color:#8e8e93}
.home{position:absolute;bottom:8px;left:50%;width:134px;height:5px;border-radius:3px;background:#000;transform:translateX(-50%);z-index:3}
"""


def tg_html(messages, typed, photo_uri, tap_app=False, over=""):
    """One phone screen with the chat. tap_app: the Open app button is being pressed; over: HTML drawn on top of the chat (the Mini App)."""
    def body(text):   # Telegram HTML (b, code) with newlines; the bot already escaped its text
        return text.replace("\n", "<br>")

    def kb(rows, tapped):
        if not rows:
            return ""
        out = []
        for row in rows:
            out.append('<div class="kr">' + "".join(
                f'<div class="btn{" tap" if t == tapped or (tapped and t.startswith(tapped)) else ""}">{html.escape(t)}</div>' for t, _ in row) + "</div>")
        return '<div class="kb">' + "".join(out) + "</div>"

    parts, t = ['<div class="day">Today</div>'], 41
    for m in messages:
        t += 1
        stamp = f'<span class="t">12:{t:02d}{"&nbsp;✓✓" if m[0] == "out" else ""}</span>'
        if m[0] == "out":
            parts.append(f'<div class="msg out">{html.escape(m[1])}{stamp}</div>')
        elif m[0] == "in":
            parts.append(f'<div class="group"><div class="msg in">{body(m[1])}{stamp}</div>{kb(m[2], m[3])}</div>')
        else:
            parts.append(f'<div class="group" style="width:84%"><div class="msg in photo" style="width:100%"><img src="{photo_uri}"><div class="cap">{body(m[1])}{stamp}</div></div>{kb(m[2], m[3])}</div>')
    send = ('<div class="send"><svg width="16" height="16" viewBox="0 0 24 24" fill="#fff"><path d="M12 4l7 7-1.4 1.4L13 7.8V20h-2V7.8L6.4 12.4 5 11z"/></svg></div>'
            if typed else '<div class="mic"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#8e8e93" stroke-width="2"><rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0014 0M12 18v3"/></svg></div>')
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{TG_CSS}</style></head><body>
<div class="phone{' app' if over else ''}"><div class="screen">
  <div class="status"><span>12:45</span><span class="sb"><svg width="18" height="11" viewBox="0 0 18 11"><rect x="0" y="7" width="3" height="4" rx="1"/><rect x="5" y="5" width="3" height="6" rx="1"/><rect x="10" y="2.5" width="3" height="8.5" rx="1"/><rect x="15" y="0" width="3" height="11" rx="1"/></svg><svg width="27" height="13" viewBox="0 0 27 13"><rect x=".5" y=".5" width="23" height="12" rx="3.5" fill="none" stroke="#000" opacity=".4"/><rect x="2" y="2" width="18" height="9" rx="2"/><rect x="25" y="4.5" width="1.5" height="4" rx=".75" opacity=".4"/></svg></span></div><div class="island"></div>
  <div class="head"><div class="back"><svg viewBox="0 0 12 20"><path d="M10 2L2 10l8 8" stroke="#007aff" stroke-width="2.6" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>Chats</div>
    <div class="who"><b>Darren's Finance</b><span>bot</span></div><div class="ava">df</div></div>
  <div class="chat">{''.join(parts)}</div>
  <div class="bar"><div class="menu{' tap' if tap_app else ''}">Open app</div><div class="field{' typed' if typed else ''}">{html.escape(typed) if typed else 'Message'}</div>{send}</div>
  {over}<div class="home"></div>
</div></div></body></html>"""


START = {"quick-add": 3, "on-hold": 1, "summary": 1}   # frame each animation starts on


async def telegram(browser, scenes, summary_png):
    print("Telegram screens")
    thumb = Image.open(io.BytesIO(summary_png)).convert("RGB")
    thumb.thumbnail((900, 900))
    buf = io.BytesIO()
    thumb.save(buf, "JPEG", quality=88)
    photo_uri = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
    ctx = await browser.new_context(viewport={"width": 420, "height": 880}, device_scale_factor=2)
    page = await ctx.new_page()
    stills = {}
    for name, frames in scenes.items():
        imgs, durs = [], []
        for messages, ms, typed in frames:
            await page.set_content(tg_html(messages, typed, photo_uri))
            await page.wait_for_timeout(60)
            png = await page.locator(".phone").screenshot(omit_background=True)
            im = Image.open(io.BytesIO(png)).convert("RGBA")
            im = im.resize((im.width * 3 // 4, im.height * 3 // 4), Image.LANCZOS)
            imgs.append(im)
            durs.append(ms)
        stills[name] = imgs[-1]   # the last frame of the conversation
        k = START.get(name, 0)   # the loop starts at the first real message, not the empty chat (a still preview shows frame one)
        imgs, durs = imgs[k:] + imgs[:k], durs[k:] + durs[:k]
        imgs[0].save(OUT / f"telegram-{name}.webp", "WEBP", save_all=True, append_images=imgs[1:], duration=durs, loop=0, quality=88, method=6)
        print(f"  telegram-{name}.webp: {len(imgs)} frames, {(OUT / f'telegram-{name}.webp').stat().st_size // 1024} KB")
    await ctx.close()
    return stills


# ---------------------------------------------------------------------------------------------------------------------
# 3. The Mini App: the real site at the size it has inside Telegram, with Telegram's frame drawn around it
# ---------------------------------------------------------------------------------------------------------------------
APP_W, APP_H = 393, 765   # the room the site gets inside Telegram on an iPhone; drawn at 366 x 712 on the picture's phone


def mini_html(shot, slide=0.0, touch=None):
    """The Mini App sheet. slide: 1 = still below the screen, 0 = open; touch: where a finger is, in page pixels."""
    dot = f'<div class="touch" style="left:{touch[0] * 366 / APP_W:.0f}px;top:{touch[1] * 366 / APP_W + 54:.0f}px"></div>' if touch else ""
    x = '<svg width="16" height="16" viewBox="0 0 16 16"><path d="M2 2l12 12M14 2L2 14" stroke="#000" stroke-width="2" stroke-linecap="round"/></svg>'
    dots = '<svg width="18" height="4" viewBox="0 0 18 4"><circle cx="2" cy="2" r="1.8"/><circle cx="9" cy="2" r="1.8"/><circle cx="16" cy="2" r="1.8"/></svg>'
    return (f'<div class="dim" style="opacity:{.82 * (1 - slide):.2f}"></div><div class="mini" style="transform:translateY({slide * 766:.0f}px)">'
            f'<div class="mhead"><i>{x}</i><div><b>Darren\'s Finance</b><span>mini app</span></div><i>{dots}</i></div><img src="{shot}">{dot}</div>')


async def miniapp(browser, url, tmp):
    print("Mini App")
    ctx, page = await open_demo(browser, url, viewport={"width": APP_W, "height": APP_H}, device_scale_factor=2, is_mobile=True, has_touch=True)
    await page.add_style_tag(content=".side-foot{display:none !important}")   # inside Telegram there is no Log out button

    async def shot():
        return uri(await page.screenshot(), "JPEG")

    async def middle(sel):
        b = await page.locator(sel).first.bounding_box()
        return b["x"] + b["width"] / 2, b["y"] + b["height"] / 2

    await page.evaluate("document.documentElement.classList.add('booting'); document.body.insertAdjacentHTML('beforeend', '<div id=\"boot\"><div class=\"spin\"></div><div class=\"lt\">Loading your finances</div></div>')")
    await page.wait_for_timeout(200)
    loading = await shot()
    await page.evaluate("document.getElementById('boot').remove(); document.documentElement.classList.remove('booting'); hideNums = true; render(); scrollTo(0, 0)")
    await page.wait_for_timeout(1500)
    hidden, eye = await shot(), await middle("#eye")
    await page.evaluate("hideNums = false; render()")
    await page.wait_for_timeout(1500)
    shown, scroll = await shot(), []
    for i in range(1, 9):   # an eased scroll down to the diagram
        k = i / 8
        await page.evaluate(f"scrollTo(0, {round(400 * (3 * k * k - 2 * k ** 3))})")
        await page.wait_for_timeout(60)
        scroll.append(await shot())
    nav_spend = await middle('.nav[data-t="spend"]')
    await go(page, "spend", "daily", wait=1800)
    spend, nav_wealth = await shot(), await middle('.nav[data-t="wealth"]')
    await go(page, "wealth", "stocks", wait=1800)
    wealth, nav_dash = await shot(), await middle('.nav[data-t="dash"]')
    await go(page, "dash", wait=1500)
    await page.locator(".slipb").first.tap()   # a salary slip, drawn by PDF.js as on a real phone (the demo's made-up slip)
    await page.wait_for_selector(".slipp canvas")
    await page.wait_for_timeout(500)
    slip = await shot()
    state = json.loads(await page.evaluate("JSON.stringify(S)"))
    await ctx.close()

    (Path(tmp) / "mini").mkdir()
    chat = [("out", "/menu"), ("in", *Bot(state, b"", Path(tmp) / "mini").text("/menu"), None)]   # the bot's real menu
    f = [(mini_html(hidden), False, 1700), (mini_html(hidden, touch=eye), False, 350), (mini_html(shown), False, 1500)]
    f += [(mini_html(s), False, 55) for s in scroll[:-1]] + [(mini_html(scroll[-1]), False, 1900), (mini_html(scroll[-1], touch=nav_spend), False, 350),
          (mini_html(spend), False, 2100), (mini_html(spend, touch=nav_wealth), False, 350), (mini_html(wealth), False, 2100), (mini_html(wealth, touch=nav_dash), False, 350)]
    f += [("", False, 1300), ("", True, 450)] + [(mini_html(loading, slide=s), False, 45) for s in (.8, .55, .34, .18, .07, .02)] + [(mini_html(loading), False, 900)]

    ctx = await browser.new_context(viewport={"width": 420, "height": 880}, device_scale_factor=2)
    page = await ctx.new_page()

    async def draw(over, tap=False):
        await page.set_content(tg_html(chat, "", "", tap_app=tap, over=over))
        await page.wait_for_timeout(60)
        im = Image.open(io.BytesIO(await page.locator(".phone").screenshot(omit_background=True))).convert("RGBA")
        return im.resize((im.width * 3 // 4, im.height * 3 // 4), Image.LANCZOS)

    imgs = [await draw(over, tap) for over, tap, _ in f]
    imgs[0].save(OUT / "miniapp-open.webp", "WEBP", save_all=True, append_images=imgs[1:], duration=[ms for *_, ms in f], loop=0, quality=84, method=6)
    (await draw(mini_html(spend))).save(OUT / "miniapp-spending.webp", "WEBP", quality=90, method=6)
    (await draw(mini_html(slip))).save(OUT / "miniapp-slip.webp", "WEBP", quality=90, method=6)
    for n in ("open", "spending", "slip"):
        print(f"  miniapp-{n}.webp: {(OUT / f'miniapp-{n}.webp').stat().st_size // 1024} KB")
    await ctx.close()


# ---------------------------------------------------------------------------------------------------------------------
# 4. The hero picture
# ---------------------------------------------------------------------------------------------------------------------
def uri(png, fmt="PNG", width=None):
    im = Image.open(io.BytesIO(png)) if isinstance(png, bytes) else png
    if width and im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, fmt, **({"quality": 92} if fmt == "JPEG" else {}))
    return f"data:image/{fmt.lower()};base64," + base64.b64encode(buf.getvalue()).decode()


async def hero(browser, dash_png, phone_dash_png, tg_still):
    print("Hero picture")
    tg = io.BytesIO()
    tg_still.save(tg, "PNG")
    page_html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
*{{box-sizing:border-box;margin:0}}
body{{width:1600px;height:900px;overflow:hidden;background-color:#eef1f9;font-family:-apple-system,sans-serif;position:relative;
  background-image:radial-gradient(900px 600px at 6% -5%,rgba(255,176,32,.60),transparent 62%),radial-gradient(800px 600px at 96% 4%,rgba(0,174,213,.48),transparent 62%),
  radial-gradient(1000px 700px at 75% 108%,rgba(0,96,175,.38),transparent 62%),radial-gradient(700px 500px at -4% 92%,rgba(255,107,139,.38),transparent 62%)}}
.win{{position:absolute;left:70px;top:70px;width:1130px;border-radius:18px;overflow:hidden;background:#fff;box-shadow:0 40px 90px rgba(30,40,100,.30),0 8px 24px rgba(30,40,100,.14)}}
.bar{{height:38px;background:#f4f5f9;display:flex;align-items:center;gap:8px;padding:0 16px;border-bottom:1px solid #e3e6ef}}
.bar i{{width:12px;height:12px;border-radius:50%;display:block}}
.url{{margin-left:20px;flex:1;max-width:420px;height:24px;border-radius:8px;background:#fff;border:1px solid #e3e6ef;font-size:12.5px;color:#6b7388;display:flex;align-items:center;padding:0 10px}}
.win img{{display:block;width:100%}}
.ph{{position:absolute;border-radius:46px;padding:10px;background:#111318;box-shadow:0 40px 80px rgba(30,40,100,.35),inset 0 0 0 2px #2b2f38}}
.ph img{{display:block;width:100%;border-radius:37px}}
.tg{{position:absolute;filter:drop-shadow(0 40px 60px rgba(30,40,100,.35))}}
</style></head><body>
<div class="win"><div class="bar"><i style="background:#ff5f57"></i><i style="background:#febc2e"></i><i style="background:#28c840"></i><div class="url">darrens-finance.vercel.app</div></div>
  <img src="{uri(dash_png, 'JPEG', 2260)}" style="height:760px;object-fit:cover;object-position:top"></div>
<div class="ph" style="left:1110px;top:150px;width:290px"><img src="{uri(phone_dash_png, 'JPEG', 870)}"></div>
<div class="tg" style="left:1330px;top:300px;width:250px"><img style="width:100%" src="data:image/png;base64,{base64.b64encode(tg.getvalue()).decode()}"></div>
</body></html>"""
    ctx = await browser.new_context(viewport={"width": 1600, "height": 900}, device_scale_factor=1.5)
    page = await ctx.new_page()
    await page.set_content(page_html)
    await page.wait_for_timeout(300)
    save_webp(await page.screenshot(), "hero.webp", quality=90, width=2400)
    await ctx.close()


async def phone_row(browser, phone_pngs):
    print("Phone row")
    imgs = "".join(f'<div class="ph"><img src="{uri(p, "JPEG", 780)}"></div>' for p in phone_pngs)
    page_html = f"""<!doctype html><html><head><style>*{{margin:0;box-sizing:border-box}}
body{{display:flex;gap:44px;padding:30px 40px 50px;background:transparent;width:max-content}}
.ph{{width:300px;border-radius:48px;padding:10px;background:#111318;box-shadow:0 26px 50px rgba(30,40,100,.28),inset 0 0 0 2px #2b2f38}}
.ph img{{display:block;width:100%;border-radius:39px}}</style></head><body>{imgs}</body></html>"""
    ctx = await browser.new_context(viewport={"width": 1100, "height": 760}, device_scale_factor=2)
    page = await ctx.new_page()
    await page.set_content(page_html)
    await page.wait_for_timeout(300)
    png = await page.screenshot(omit_background=True, full_page=True)
    im = Image.open(io.BytesIO(png))
    im = im.resize((im.width // 2 * 3 // 2, im.height // 2 * 3 // 2), Image.LANCZOS)
    im.save(OUT / "phones.webp", "WEBP", quality=88, method=6)
    print(f"  phones.webp: {im.width}x{im.height}, {(OUT / 'phones.webp').stat().st_size // 1024} KB")
    await ctx.close()


async def main():
    parts = set(sys.argv[1:]) or {"site", "tour", "miniapp"}
    if parts - {"site", "tour", "miniapp"}:
        sys.exit("Parts: site, tour, miniapp (none = everything)")
    if "tour" in parts and not shutil.which("ffmpeg"):
        sys.exit("ffmpeg is needed for the tour animation (brew install ffmpeg)")
    OUT.mkdir(parents=True, exist_ok=True)
    url = start_server()
    with tempfile.TemporaryDirectory() as tmp:
        async with async_playwright() as p:
            browser = await p.chromium.launch()
            if "site" in parts:   # the chats and the hero need the site's data and pictures
                shots, summary_png, state = await website(browser, url)
                phone = await phones(browser, url)
                await phone_row(browser, [phone["dash"], phone["spend"], phone["wealth"]])
                stills = await telegram(browser, bot_scenes(state, summary_png, tmp), summary_png)
                await hero(browser, shots["dashboard"], phone["dash"], stills["summary"])
            if "tour" in parts:
                await tour(browser, url, tmp)
            if "miniapp" in parts:
                await miniapp(browser, url, tmp)
            await browser.close()
    print("Done:", OUT)


if __name__ == "__main__":
    asyncio.run(main())
