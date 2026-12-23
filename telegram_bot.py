"""Telegram bot for Darren's Finance: add, view, edit and delete daily, date and free spending.

It works on the same saved state as the website (same `_rev` rules), so both always show the same data.
It is wired up by app.py (`configure`, plus the `/telegram/webhook` route); for local testing
`tools/telegram_poll.py` fetches updates from Telegram instead of waiting for the webhook.
Only the Telegram user IDs in TELEGRAM_ALLOWED_IDS can use it.
"""
import calendar
import contextlib
import hashlib
import hmac
import html
import json
import os
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import zlib
from datetime import date, datetime, timedelta, timezone

WIB = timezone(timedelta(hours=7))   # the app's dates are Jakarta dates, and Vercel runs on UTC
KEYS = ("daily", "date", "free")
MINUS = "−"
PAGE = 8                             # entries per page in the list
WARN_AT = 0.9                        # same as the website: a day turns "near cap" from 90% of the cap
_cfg = {}


class BotError(Exception):
    """A problem to show to the user as a normal message."""


def configure(load, save, db, base, shared=None, snap=None):
    """load/save are app.py's `_load_state` / `_save_state`; db is its `_db` (or None when running on local files);
    shared is a context manager that makes all database calls inside it use one connection;
    snap is app.py's `_snap_get` (the latest Dashboard picture uploaded by the website)."""
    cats = json.loads((base / "static" / "categories.json").read_text(encoding="utf-8"))["cats"]
    _cfg.update(
        load=load, save=save, db=db, base=base, cats=cats, shared=shared or contextlib.nullcontext, snap=snap,
        token=os.environ.get("TELEGRAM_BOT_TOKEN", "").strip(),
        allowed={int(x) for x in re.findall(r"\d+", os.environ.get("TELEGRAM_ALLOWED_IDS", ""))},
    )


def enabled():
    return bool(_cfg.get("token") and _cfg.get("allowed"))


def secret():
    """The secret Telegram sends with every webhook call; derived from the token, so there is nothing more to configure."""
    return hashlib.sha256(("webhook:" + _cfg["token"]).encode()).hexdigest()[:48]


def verify(header):
    return enabled() and hmac.compare_digest(header or "", secret())


MINIAPP_MAX_AGE = 3600   # seconds: older launch data is refused, so a copied link stops working


def miniapp_user(init_data):
    """Check the launch data Telegram gives the Mini App (https://core.telegram.org/bots/webapps). Returns the Telegram user ID,
    or None when it is forged, too old or incomplete. The caller still has to check the ID with `allowed()`."""
    if not enabled() or not isinstance(init_data, str) or len(init_data) > 8000:
        return None
    fields = dict(urllib.parse.parse_qsl(init_data, keep_blank_values=True))
    given = fields.pop("hash", "")
    text = "\n".join(f"{k}={v}" for k, v in sorted(fields.items()))
    key = hmac.new(b"WebAppData", _cfg["token"].encode(), hashlib.sha256).digest()
    if not hmac.compare_digest(hmac.new(key, text.encode(), hashlib.sha256).hexdigest().encode(), given.encode()):
        return None
    try:
        if not -300 <= time.time() - int(fields["auth_date"]) <= MINIAPP_MAX_AGE:   # 5 minutes of slack for clocks that differ
            return None
        return int(json.loads(fields["user"])["id"])
    except (KeyError, TypeError, ValueError):
        return None


def allowed(uid):
    return enabled() and uid in _cfg["allowed"]


def set_app_button(url):
    """Put "Open app" beside the message box, only in the chats of the allowed users (a private chat has the user's own ID).
    url=None puts the normal command menu back. Returns {user ID: Telegram's answer}."""
    button = {"type": "web_app", "text": "Open app", "web_app": {"url": url}} if url else {"type": "commands"}
    return {uid: api("setChatMenuButton", chat_id=uid, menu_button=button) for uid in sorted(_cfg["allowed"])}


# ---------- Telegram API ----------
def api(method, **params):
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{_cfg['token']}/{method}",
        data=json.dumps(params).encode(),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            return json.load(e)
        except Exception:
            return {"ok": False}
    except Exception:
        return {"ok": False}


def api_upload(method, fields, name, filename, data, mime):
    """Send a file to Telegram (multipart form). `fields` are the ordinary text fields."""
    boundary = "df" + hashlib.md5(os.urandom(16)).hexdigest()
    body = b""
    for k, v in fields.items():
        body += f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
    body += f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"; filename="{filename}"\r\nContent-Type: {mime}\r\n\r\n'.encode()
    body += data + f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{_cfg['token']}/{method}", data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            return json.load(e)
        except Exception:
            return {"ok": False}
    except Exception:
        return {"ok": False}


def _markup(rows):
    return {"inline_keyboard": [[{"text": t, "callback_data": d} for t, d in row] for row in rows]}


def show(chat, mid, ui):
    """Edit the message in place when we have one, otherwise send a new one."""
    text, rows = ui
    params = dict(chat_id=chat, text=text, parse_mode="HTML", reply_markup=_markup(rows), disable_web_page_preview=True)
    if mid:
        r = api("editMessageText", message_id=mid, **params)
        if r.get("ok") or "not modified" in str(r.get("description", "")):
            return
    api("sendMessage", **params)


# ---------- formats (same as the website) ----------
def money(n):
    return f"IDR {int(n):,}"


def outflow(n):
    return f"{MINUS}{money(n)}"


def fdate(iso):
    d = date.fromisoformat(iso)
    return f"{d:%a}, {d.day} {d:%b %Y}"


def today():
    return datetime.now(WIB).date().isoformat()


def esc(s):
    return html.escape(str(s), quote=False)


def parse_amount(text):
    """'25000 lunch', '25.000 lunch', '25k lunch', '1.5jt rent' -> (25000, 'lunch'). Returns None if there is no amount."""
    m = re.match(r"^\s*(?:idr|rp)?\s*(\d[\d.,]*)\s*(k|rb|jt)?(?![a-z])\s*(.*)$", text, re.I | re.S)
    if not m:
        return None
    num, suf, rest = m.group(1), (m.group(2) or "").lower(), m.group(3).strip()
    try:
        if suf:   # with k / rb / jt a dot or comma is a decimal point: 12.5k = 12,500
            amt = round(float(num.replace(",", ".")) * (1_000_000 if suf == "jt" else 1000))
        else:     # without a suffix a dot or comma is a thousands separator: 25.000 = 25,000
            amt = int(re.sub(r"[.,]", "", num))
    except ValueError:
        return None
    return (amt, rest) if 0 < amt < 10**10 else None


# ---------- data ----------
def latest(s):
    """The bot always works on the newest pay cycle, whatever cycle the website happens to be showing."""
    return max(s["cycles"], key=lambda c: c["payday"])


def sig(x):
    """Short fingerprint of an entry. Entries have no id, so buttons carry list position plus this, and a stale button is refused."""
    return format(zlib.crc32(f"{x['date']}|{x['cat']}|{x.get('note', '')}|{x['amt']}".encode()) & 0xFFFF, "04x")


def find(s, key, idx, h):
    sp = latest(s)["env"][key]["spends"]
    if 0 <= idx < len(sp) and sig(sp[idx]) == h:
        return sp[idx]
    raise BotError("That entry changed or was removed in the meantime. Open the list again.")


def mutate(fn):
    """Read, change and save the state, retrying if the website (or another device) saved in between."""
    for _ in range(4):
        s = _cfg["load"]()
        if s is None:
            raise BotError("There is no saved data yet. Open the website once first.")
        result = fn(s)
        if _cfg["save"](s, s.get("_rev", 0), False) is not None:
            return result
    raise BotError("The data kept changing while saving. Please try again.")


def cat_sorted():
    """Same order as the website's dropdowns: A to Z, Other last."""
    return sorted(_cfg["cats"], key=lambda n: (n == "Other", n.lower()))


def left_text(spent, budget):
    """What is still left of a budget, or how far over it is."""
    return f"{money(budget - spent)} left" if spent <= budget else f"{money(spent - budget)} over"


def spent_line(e):
    """'Spent: X of Y · Z left', the same for every budget. Same maths as the website (left() in app.js): what was carried
    over is part of the budget, what was moved to cash saving is no longer left. The website saves amount and carry."""
    spent = sum(x["amt"] for x in e["spends"])
    carry, moved = e.get("carry") or 0, e.get("moved") or 0
    budget = e["amount"] + carry
    text = f"Spent: {money(spent)} of {money(budget)} · {left_text(spent, budget - moved)}"
    notes = ([f"includes {money(carry)} carried over"] if carry else []) + ([f"{money(moved)} moved to cash saving"] if moved else [])
    return text + (f"\n({', '.join(notes)})" if notes else "")


def cap_line(e, d):
    """'X of the Y cap, Z left (under the cap)' for one day of the Daily budget."""
    cap = e.get("cap") or 60000
    tot = sum(x["amt"] for x in e["spends"] if x["date"] == d)
    word = "over the cap" if tot > cap else "near the cap" if tot >= cap * WARN_AT else "under the cap"
    return f"{money(tot)} of the {money(cap)} cap, {left_text(tot, cap)} ({word})"


def day_status(e, d):
    return f"{fdate(d)}: {cap_line(e, d)}"


def days_passed(s, c, e):
    """Same as the website: days from payday up to today (an older cycle ends the day before the next payday), days with
    no spending included; entries dated outside that range stretch it. Returns (first day, number of days)."""
    later = sorted(x["payday"] for x in s["cycles"] if x["payday"] > c["payday"])
    end = today() if not later else min(today(), (date.fromisoformat(later[0]) - timedelta(days=1)).isoformat())
    start = c["payday"]
    for x in e["spends"]:
        start, end = min(start, x["date"]), max(end, x["date"])
    n = 0 if end < start else (date.fromisoformat(end) - date.fromisoformat(start)).days + 1
    return start, n


def so_far(s, c, e):
    """Daily budget: budget so far (cap x days so far) against the actual spend so far, as on the website."""
    cap = e.get("cap") or 60000
    start, n = days_passed(s, c, e)
    budget, spent = cap * n, sum(x["amt"] for x in e["spends"])
    diff = f"{money(budget - spent)} under" if spent <= budget else f"{money(spent - budget)} over"
    return (f"Days so far: {n}" + (f" (since {fdate(start)})" if n else "") + "\n"
            f"Budget so far: {money(budget)}\nActual spend so far: {money(spent)} ({diff})")


# ---------- pending conversations (kept in the database, because Vercel keeps no memory between calls) ----------
def _pend_file():
    return _cfg["base"] / "data" / "bot_pending.json"


def pend_get(chat):
    if _cfg["db"]:
        with _cfg["db"]() as conn:
            row = conn.execute("select data from bot_pending where chat_id = %s", [str(chat)]).fetchone()
        return row[0] if row else None
    f = _pend_file()
    return (json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}).get(str(chat))


def pend_set(chat, p):
    if _cfg["db"]:
        from psycopg.types.json import Jsonb

        with _cfg["db"]() as conn:
            if p is None:
                conn.execute("delete from bot_pending where chat_id = %s", [str(chat)])
            else:
                conn.execute(
                    "insert into bot_pending (chat_id, data) values (%s, %s) "
                    "on conflict (chat_id) do update set data = excluded.data, updated_at = now()",
                    [str(chat), Jsonb(p)],
                )
        return
    f = _pend_file()
    allp = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    if p is None:
        allp.pop(str(chat), None)
    else:
        allp[str(chat)] = p
    f.parent.mkdir(exist_ok=True)
    f.write_text(json.dumps(allp), encoding="utf-8")


# ---------- on hold: payments the iPhone Shortcut sends to POST /api/inbox, waiting to be added ----------
# They are kept in the bot_pending table as one row named "inbox" (real chat IDs are numbers, so it never clashes),
# not in the app state, so a new payment never bumps `_rev` or shows the website's "changed elsewhere" dialog.
INBOX_ROW = "inbox"
DEDUPE_SECONDS = 60          # the same notification text twice within a minute is one payment
_inbox_lock = threading.Lock()
SITE_URL = os.environ.get("PUBLIC_URL") or (
    "https://" + os.environ["VERCEL_PROJECT_PRODUCTION_URL"] if os.environ.get("VERCEL_PROJECT_PRODUCTION_URL") else "https://darrens-finance.vercel.app")


def inbox_key():
    """The key the Shortcut sends in the X-Inbox-Key header; derived from the token, like the webhook secret (the bot shows it with /shortcut)."""
    return hashlib.sha256(("inbox:" + _cfg["token"]).encode()).hexdigest()[:32]


def inbox_verify(key):
    return enabled() and hmac.compare_digest((key or "").encode(), inbox_key().encode())


def _inbox_change(fn):
    """Read, change and write the on-hold list in one go; in the database the row is locked, so two payments at once never lose one."""
    if _cfg["db"]:
        from psycopg.types.json import Jsonb

        with _cfg["db"]() as conn:
            conn.execute("insert into bot_pending (chat_id, data) values (%s, %s) on conflict (chat_id) do nothing", [INBOX_ROW, Jsonb([])])
            items = conn.execute("select data from bot_pending where chat_id = %s for update", [INBOX_ROW]).fetchone()[0] or []
            result = fn(items)
            conn.execute("update bot_pending set data = %s, updated_at = now() where chat_id = %s", [Jsonb(items), INBOX_ROW])
        return result
    with _inbox_lock:
        f = _pend_file()
        allp = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
        items = allp.get(INBOX_ROW) or []
        result = fn(items)
        allp[INBOX_ROW] = items
        f.parent.mkdir(exist_ok=True)
        f.write_text(json.dumps(allp), encoding="utf-8")
        return result


def inbox_items():
    if _cfg["db"]:
        with _cfg["db"]() as conn:
            row = conn.execute("select data from bot_pending where chat_id = %s", [INBOX_ROW]).fetchone()
        return (row[0] if row else None) or []
    f = _pend_file()
    return (json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}).get(INBOX_ROW) or []


def inbox_get(iid):
    for it in inbox_items():
        if it["id"] == iid:
            return it
    raise BotError("That payment is no longer on hold: it was already added or removed.")


def inbox_take(iid):
    """Remove one payment from the list and return it (None if it is already gone)."""
    def fn(items):
        for i, it in enumerate(items):
            if it["id"] == iid:
                return items.pop(i)
        return None
    return _inbox_change(fn)


def _money_value(num):
    """'10.000' or '10.000,50' (Indonesian) and '10,000' or '10,000.50' (English) -> whole rupiah, or None."""
    num = num.rstrip(".,")
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?|\d+(?:,\d{1,2})?", num):
        whole, _, dec = num.partition(",")
        whole = whole.replace(".", "")
    elif re.fullmatch(r"\d{1,3}(?:,\d{3})+(?:\.\d{1,2})?|\d+\.\d{1,2}", num):
        whole, _, dec = num.partition(".")
        whole = whole.replace(",", "")
    else:
        return None
    from decimal import ROUND_HALF_UP, Decimal

    v = int(Decimal(f"{whole}.{dec or 0}").quantize(Decimal(1), ROUND_HALF_UP))
    return v if 0 < v < 10**10 else None


def parse_payment(text):
    """'Spending from GoPay: Rp10.000 sent to KOPI SENJA.' -> source GoPay, amount 10000, remarks 'Rp10.000 sent to KOPI SENJA.'.
    The Shortcut puts 'Spending from <app>:' in front of the notification's own text; the remarks are only that body, whole."""
    raw = re.sub(r"\s+", " ", text).strip()
    src, body = "", raw
    # take off every 'Spending from <app>:' / 'from <app>:' in front (the Shortcut's text has arrived as 'from GoPay: ...' too),
    # so the remarks are only the notification body
    while (m := re.match(r"^(?:spending\s+)?from\s+([^:]{1,30}):\s*(.*)$", body, re.I)):
        src, body = src or m.group(1).strip(), m.group(2)
    a = re.search(r"(?:\bRp\.?|\bIDR)\s?(\d[\d.,]*)", body, re.I)
    amt = _money_value(a.group(1)) if a else None
    return {"src": src[:30], "amt": amt or 0, "note": body.strip()[:200], "raw": raw[:500]}   # remarks: the whole notification text (user's choice)


def inbox_receive(text):
    """Called by POST /api/inbox: keep the payment on hold and tell every allowed chat about it."""
    p = parse_payment(text)
    now = datetime.now(WIB)

    def fn(items):
        for it in items:   # the same notification sent twice in a row
            if it["raw"] == p["raw"] and (now - datetime.fromisoformat(it["at"])).total_seconds() < DEDUPE_SECONDS:
                return it, False, len(items)
        it = {"id": os.urandom(4).hex(), "at": now.isoformat(timespec="seconds"), "date": now.date().isoformat(), **p}
        items.append(it)
        return it, True, len(items)

    it, new, count = _inbox_change(fn)
    if new:
        for chat in _cfg["allowed"]:
            text_, rows = ui_inbox_new(it, count)
            api("sendMessage", chat_id=chat, text=text_, parse_mode="HTML", reply_markup=_markup(rows), disable_web_page_preview=True)
    return {"ok": True, "new": new, "source": it["src"], "amount": it["amt"], "remarks": it["note"], "on_hold": count,
            "message": (f"{money(it['amt'])}" if it["amt"] else "No amount found") + (f" · {it['note']}" if it["note"] else "") + " is on hold"}


def inbox_card(it):
    when = datetime.fromisoformat(it["at"])
    amount = outflow(it["amt"]) if it["amt"] else "No amount found (you will type it)"
    return (f"<b>{esc(it['src'] or 'Payment')}</b> · {fdate(it['date'])}, {when:%H:%M}\n<b>{amount}</b>\n"
            f"Remarks: {esc(it['note'] or '(none)')}")


def ui_inbox_new(it, count):
    more = f"\n\nOn hold now: {count} payments." if count > 1 else ""
    return (f"<b>New payment</b>\n{inbox_card(it)}{more}",
            [[("Add now", f"ia:{it['id']}"), ("Later", f"il:{it['id']}")], [("Not spending", f"ix:{it['id']}")]])


def ui_hold(page=0):
    items = sorted(inbox_items(), key=lambda it: it["at"], reverse=True)
    if not items:
        return "<b>On hold</b>\nNothing is waiting. Payments your iPhone sends show up here until you add them.", [[("Menu", "m")]]
    pages = -(-len(items) // PAGE)
    page = min(max(page, 0), pages - 1)
    rows = []
    for it in items[page * PAGE:(page + 1) * PAGE]:
        d = date.fromisoformat(it["date"])
        label = f"{d.day} {d:%b}, {datetime.fromisoformat(it['at']):%H:%M} · {money(it['amt']) if it['amt'] else 'no amount'}"
        rows.append([(label, f"hv:{it['id']}")])
    nav = ([("‹ Newer", f"h:{page - 1}")] if page > 0 else []) + ([("Older ›", f"h:{page + 1}")] if page < pages - 1 else [])
    if nav:
        rows.append(nav)
    rows.append([("Menu", "m")])
    total = sum(it["amt"] for it in items)
    return (f"<b>On hold</b> · {len(items)} {'payment' if len(items) == 1 else 'payments'}, {money(total)}\n"
            "Tap one to add it to a budget, or to remove it if it was not spending."), rows


def ui_hold_item(it):
    return inbox_card(it), [[("Add now", f"ia:{it['id']}"), ("Not spending", f"ix:{it['id']}")], [("Back to on hold", "h"), ("Menu", "m")]]


def ui_confirm(s, p):
    """Last step when adding a payment from on hold: everything is filled in, change any part or save."""
    e = latest(s)["env"][p["key"]]
    text = (f"<b>Check and save</b>\n{esc(e['name'])} · {esc(p['cat'])}\n{fdate(p['date'])}\n"
            f"{outflow(p['amt']) if p.get('amt') else 'Amount: not set yet'}\nRemarks: {esc(p.get('note') or '(none)')}")
    rows = [[("Save", "is")]] if p.get("amt") else []
    rows += [[("Change amount", "ie:a"), ("Change remarks", "ie:n")], [("Change category", "ie:c"), ("Change date", "ie:d")], [("Cancel", "m")]]
    return text, rows


# ---------- screens: each returns (text, button rows) ----------
def ui_menu(s, note=""):
    c = latest(s)
    text = (note + "\n\n" if note else "") + f"<b>Darren's Finance</b>\nCycle: {esc(c['label'])}\nWhat do you want to do?"
    rows = [[("Add spending", "a")], [("View, edit or delete", "l")], [("Finance summary", "s")]]
    n = len(inbox_items())
    if n:
        rows.insert(0, [(f"On hold ({n})", "h")])
    return text, rows


def ui_budgets(s, action, title):
    c = latest(s)
    rows = [[(c["env"][k]["name"], f"{action}:{k}")] for k in KEYS]
    rows.append([("Cancel", "m")])
    return title, rows


def ui_cats(prefix, suffix, title, back, selected=None):
    """Category buttons, two per row. `prefix` and `suffix` build the callback data around the category's number."""
    order = cat_sorted()
    names = sorted(order, key=lambda n: (n != selected, n == "Other", n.lower())) if selected else order   # the chosen one first, as on the site
    btns = [(n, f"{prefix}:{order.index(n)}{suffix}") for n in names]
    rows = [btns[i:i + 2] for i in range(0, len(btns), 2)]
    rows.append([("Cancel", back)])
    return title, rows


def ui_dates(ctx, title, back, paid=None):
    """`paid`: the day a payment from on hold was made; offered first when it is not today or yesterday."""
    t = date.fromisoformat(today())
    y = t - timedelta(days=1)
    rows = [
        [(f"Today, {t.day} {t:%b}", f"dp:{t}:{ctx}"), (f"Yesterday, {y.day} {y:%b}", f"dp:{y}:{ctx}")],
        [("Pick another date", f"cm:{t:%Y-%m}:{ctx}")],
        [("Cancel", back)],
    ]
    if paid and paid not in (t.isoformat(), y.isoformat()):
        d = date.fromisoformat(paid)
        rows.insert(0, [(f"Payment day, {d:%a} {d.day} {d:%b}", f"dp:{paid}:{ctx}")])
    return title, rows


def ui_calendar(ym, ctx, back, mark=None):
    y, m = map(int, ym.split("-"))
    first = date(y, m, 1)
    prev = first - timedelta(days=1)
    nxt = (first + timedelta(days=31)).replace(day=1)
    t = today()
    rows = [[("‹", f"cm:{prev:%Y-%m}:{ctx}"), (f"{calendar.month_name[m]} {y}", "x"), ("›", f"cm:{nxt:%Y-%m}:{ctx}")],
            [(d, "x") for d in ("Mo", "Tu", "We", "Th", "Fr", "Sa", "Su")]]
    for week in calendar.Calendar(0).monthdayscalendar(y, m):
        row = []
        for d in week:
            if not d:
                row.append((" ", "x"))
                continue
            iso = f"{y}-{m:02d}-{d:02d}"
            row.append((f"[{d}]" if iso == t else str(d), f"dp:{iso}:{ctx}"))
        rows.append(row)
    rows.append([("Today", f"dp:{t}:{ctx}"), ("Cancel", back)])
    return "Pick a date.", rows


def day_word(e, tot):
    cap = e.get("cap") or 60000
    return "over cap" if tot > cap else "near cap" if tot >= cap * WARN_AT else "under cap"


def ui_days(s, page=0):
    """Daily budget: one button per day with its total and cap status (like the website's Daily tab)."""
    c = latest(s)
    e = c["env"]["daily"]
    by = {}
    for x in e["spends"]:
        by[x["date"]] = by.get(x["date"], 0) + x["amt"]
    days = sorted(by, reverse=True)
    pages = max(1, -(-len(days) // PAGE))
    page = min(max(page, 0), pages - 1)
    head = f"<b>{esc(e['name'])}</b> · {esc(c['label'])}\n{spent_line(e)}\n\n{so_far(s, c, e)}\n\n"
    head += day_status(e, today()) + "\n"
    head += "\nTap a day to see, edit or delete its entries." if days else "\nNo entries yet."
    rows = []
    for d in days[page * PAGE:(page + 1) * PAGE]:
        dd = date.fromisoformat(d)
        rows.append([(f"{dd:%a}, {dd.day} {dd:%b} · {money(by[d])} · {day_word(e, by[d])}", f"ld:{d}")])
    nav = []
    if page > 0:
        nav.append(("‹ Newer", f"l:daily:{page - 1}"))
    if page < pages - 1:
        nav.append(("Older ›", f"l:daily:{page + 1}"))
    if nav:
        rows.append(nav)
    rows.append([("Add here", "ab:daily"), ("Back", "l"), ("Menu", "m")])
    return head, rows


def ui_day(s, d):
    """The entries of one day of the Daily budget."""
    e = latest(s)["env"]["daily"]
    items = sorted(((i, x) for i, x in enumerate(e["spends"]) if x["date"] == d), key=lambda t: t[0], reverse=True)
    if not items:
        return ui_days(s)
    head = f"<b>{esc(e['name'])}</b> · {fdate(d)}\n{cap_line(e, d)}\n\nTap an entry to edit or delete it."
    rows = []
    for i, x in items:
        note = x.get("note") or ""
        rows.append([(f"{x['cat']} · {money(x['amt'])}" + (f" · {note[:14]}" if note else ""), f"ev:daily:{i}:{sig(x)}")])
    rows.append([("Back to days", "l:daily"), ("Menu", "m")])
    return head, rows


def ui_list(s, key, page=0):
    if key == "daily":
        return ui_days(s, page)
    c = latest(s)
    e = c["env"][key]
    items = sorted(enumerate(e["spends"]), key=lambda t: (t[1]["date"], t[0]), reverse=True)
    head = f"<b>{esc(e['name'])}</b> · {esc(c['label'])}\n{spent_line(e)}\n"
    if key == "daily":
        head += day_status(e, today()) + "\n"
    pages = max(1, -(-len(items) // PAGE))
    page = min(max(page, 0), pages - 1)
    head += "\nTap an entry to edit or delete it." if items else "\nNo entries yet."
    rows = []
    for i, x in items[page * PAGE:(page + 1) * PAGE]:
        d = date.fromisoformat(x["date"])
        rows.append([(f"{d.day} {d:%b} · {x['cat']} · {money(x['amt'])}", f"ev:{key}:{i}:{sig(x)}")])
    nav = []
    if page > 0:
        nav.append(("‹ Newer", f"l:{key}:{page - 1}"))
    if page < pages - 1:
        nav.append(("Older ›", f"l:{key}:{page + 1}"))
    if nav:
        rows.append(nav)
    rows.append([("Add here", f"ab:{key}"), ("Back", "l"), ("Menu", "m")])
    return head, rows


def ui_entry(s, key, idx, h, note=""):
    x = find(s, key, idx, h)
    e = latest(s)["env"][key]
    ref = f"{key}:{idx}:{h}"
    text = (note + "\n\n" if note else "") + (
        f"<b>{esc(e['name'])}</b>\n{fdate(x['date'])}\n{esc(x['cat'])}\n"
        f"Remarks: {esc(x.get('note') or '(none)')}\n{outflow(x['amt'])}"
    )
    return text, [
        [("Edit category", f"ee:c:{ref}"), ("Edit date", f"ee:d:{ref}")],
        [("Edit amount", f"ee:a:{ref}"), ("Edit remarks", f"ee:n:{ref}")],
        [("Delete", f"dl:{ref}")],
        [("Back to this day", f"ld:{x['date']}") if key == "daily" else ("Back to list", f"l:{key}")],
    ]


def ui_saved(s, p, e):
    text = (
        f"<b>Saved</b>\n{esc(e['name'])} · {esc(p['cat'])}\n{fdate(p['date'])}\n"
        f"{outflow(p['amt'])}" + (f" · {esc(p['note'])}" if p.get("note") else "")
    )
    text += "\n\n" + spent_line(e)
    if p["key"] == "daily":
        text += "\n" + day_status(e, p["date"])
    return text, [[("Add another", "a"), (f"View {e['name']}", f"l:{p['key']}")], [("Menu", "m")]]


# ---------- finance summary: the picture of the Dashboard diagram that the website uploaded ----------
def send_summary(chat, as_file=False):
    """Send the latest picture with the time it was taken (Jakarta time). The picture comes from the website (it draws it in the browser),
    so it is only as new as the last time the website was open; the caption says so when the data has changed since."""
    snap = _cfg["snap"]() if _cfg.get("snap") else None
    if not snap or not snap["png"]:
        api("sendMessage", chat_id=chat, text="There is no summary picture yet. Open the website once; the picture is made and saved automatically.",
            reply_markup=_markup([[("Menu", "m")]]))
        return
    s = _cfg["load"]()
    taken = snap["taken_at"].astimezone(WIB)
    caption = f"<b>Finance summary</b> · {esc(snap['label'])}\nTaken {fdate(taken.date().isoformat())}, {taken:%H:%M}"
    if s is not None and s.get("_rev", 0) > snap["rev"]:
        caption += "\n\nYour data has changed since this picture was taken. Open the website to refresh it."
    rows = [[("Menu", "m")] if as_file else [("Full size file", "sf"), ("Menu", "m")]]
    fields = {"chat_id": chat, "caption": caption, "parse_mode": "HTML", "reply_markup": json.dumps(_markup(rows))}
    if as_file:
        r = api_upload("sendDocument", fields, "document", "finance-summary.png", snap["png"], "image/png")
    else:
        r = api_upload("sendPhoto", fields, "photo", "finance-summary.png", snap["png"], "image/png")
    if not r.get("ok"):
        api("sendMessage", chat_id=chat, text="I could not send the picture. Please try again.", reply_markup=_markup([[("Menu", "m")]]))


def send_picture(chat, png, label):
    """The Mini App's copy button, where Telegram does not allow copying: send the picture to the chat. Returns True when sent."""
    fields = {"chat_id": chat, "caption": f"<b>Where your salary goes</b> · {esc(label)}", "parse_mode": "HTML", "reply_markup": json.dumps(_markup([[("Menu", "m")]]))}
    return bool(api_upload("sendPhoto", fields, "photo", "where-your-salary-goes.png", png, "image/png").get("ok"))


# ---------- actions ----------
def save_new(chat, p):
    def fn(s):
        e = latest(s)["env"][p["key"]]
        e["spends"].append({"date": p["date"], "cat": p["cat"], "note": p.get("note", ""), "amt": p["amt"]})
        return s, e

    s, e = mutate(fn)
    pend_set(chat, None)
    return ui_saved(s, p, e)


def edit_entry(key, idx, h, **changes):
    def fn(s):
        x = find(s, key, idx, h)
        x.update(changes)
        return s, sig(x)

    s, new_h = mutate(fn)
    return ui_entry(s, key, idx, new_h, note="<b>Updated</b>")


def ask_text(chat, mid, p, prompt):
    pend_set(chat, p)
    return prompt, [[("Cancel", "m" if p["mode"] == "add" else f"ev:{p['key']}:{p['idx']}:{p['h']}")]]


def after_date(chat, p):
    """The add flow has its date. A payment from on hold goes to the check screen; if the amount is already known
    (quick add) it saves now, otherwise it asks for it."""
    if p.get("inbox"):
        pend_set(chat, p)
        return ui_confirm(_cfg["load"](), p)
    if p.get("amt"):
        return save_new(chat, p)
    p["await"] = "amt_note"
    pend_set(chat, p)
    return (
        f"<b>{esc(p['cat'])}</b> · {fdate(p['date'])}\nSend the amount and remarks, for example: <code>25000 lunch</code>",
        [[("Cancel", "m")]],
    )


def on_callback(chat, mid, data):
    s = _cfg["load"]()
    if s is None:
        raise BotError("There is no saved data yet. Open the website once first.")
    a = data.split(":")
    op = a[0]
    if op == "x":
        return None
    if op == "m":
        pend_set(chat, None)
        return ui_menu(s)
    if op in ("s", "sf"):   # finance summary picture (sends its own message, so there is no screen to show)
        send_summary(chat, as_file=op == "sf")
        return None
    if op == "a":   # start adding: choose the budget first
        pend_set(chat, None)
        return ui_budgets(s, "ab", "<b>Add spending</b>\nWhich budget?")
    if op == "ab":  # budget chosen -> category (keeps an amount from a quick add)
        p = pend_get(chat) or {}
        keep = p if p.get("mode") == "add" else {}
        pend_set(chat, {"mode": "add", "key": a[1], "amt": keep.get("amt"), "note": keep.get("note", ""),
                        "inbox": keep.get("inbox"), "paid": keep.get("paid")})
        return ui_cats("ac", "", f"<b>{esc(latest(s)['env'][a[1]]['name'])}</b>\nChoose a category.", "m")
    if op == "ac":  # category chosen -> date
        p = pend_get(chat)
        if not p or p.get("mode") != "add":
            raise BotError("That step has expired. Start again.")
        p["cat"] = cat_sorted()[int(a[1])]
        if p.get("inbox"):
            p["date"] = p.get("date") or p.get("paid") or today()
            pend_set(chat, p)
            return ui_confirm(s, p)
        pend_set(chat, p)
        return ui_dates("a", f"<b>{esc(p['cat'])}</b>\nWhich date?", "m")
    if op == "cm":  # calendar month; a[2:] is the context
        ctx = ":".join(a[2:])
        back = ("ic" if (pend_get(chat) or {}).get("inbox") else "m") if ctx == "a" else f"ev:{ctx}"
        return ui_calendar(a[1], ctx, back)
    if op == "dp":  # a date was picked
        iso, ctx = a[1], ":".join(a[2:])
        if ctx == "a":
            p = pend_get(chat)
            if not p or p.get("mode") != "add" or not p.get("cat"):
                raise BotError("That step has expired. Start again.")
            p["date"] = iso
            return after_date(chat, p)
        key, idx, h = ctx.split(":")
        return edit_entry(key, int(idx), h, date=iso)
    if op == "h":   # on hold list
        return ui_hold(int(a[1]) if len(a) > 1 else 0)
    if op == "hv":  # one payment on hold
        return ui_hold_item(inbox_get(a[1]))
    if op == "il":  # later: it simply stays on hold
        it = inbox_get(a[1])
        n = len(inbox_items())
        return (f"<b>Kept on hold</b>\n{inbox_card(it)}\n\nAdd it whenever you like from <b>On hold</b> in the menu.",
                [[(f"On hold ({n})", "h"), ("Menu", "m")]])
    if op == "ix":  # not spending: ask first, a removed payment is gone
        it = inbox_get(a[1])
        return (f"<b>Remove this payment?</b>\n{inbox_card(it)}\n\nIt is not added to any budget. Use this for top-ups and "
                "transfers between your own accounts.", [[("Remove", f"iy:{it['id']}"), ("Back", f"hv:{it['id']}")]])
    if op == "iy":
        inbox_take(a[1])
        text, rows = ui_hold() if inbox_items() else ui_menu(s)
        return "<b>Removed.</b>\n\n" + text, rows
    if op == "ia":  # add a payment from on hold: budget, category, then the check screen
        it = inbox_get(a[1])
        pend_set(chat, {"mode": "add", "inbox": it["id"], "amt": it["amt"] or None, "note": it["note"], "paid": it["date"]})
        head = f"<b>Add {outflow(it['amt']) if it['amt'] else 'payment'}</b>" + (f" · {esc(it['note'])}" if it["note"] else "")
        return ui_budgets(s, "ab", head + (f"\nPaid with {esc(it['src'])}." if it["src"] else "") + "\nWhich budget?")
    if op in ("ic", "ie", "is"):   # the check screen and its buttons
        p = pend_get(chat)
        if not p or p.get("mode") != "add" or not p.get("inbox") or not p.get("cat"):
            raise BotError("That step has expired. Open On hold and start again.")
        p.pop("await", None)
        if op == "ic":
            pend_set(chat, p)
            return ui_confirm(s, p)
        if op == "is":
            it = inbox_take(p["inbox"])   # taken first, so a double tap cannot add it twice
            if it is None:
                pend_set(chat, None)
                raise BotError("That payment is no longer on hold: it was already added or removed.")
            try:
                text, rows = save_new(chat, p)
            except Exception:
                _inbox_change(lambda items: items.append(it))   # not saved: keep it on hold
                raise
            n = len(inbox_items())
            return text, ([[(f"On hold ({n})", "h")]] if n else []) + rows
        field = a[1]
        if field == "c":
            p["date"] = p.get("date") or p.get("paid")
            pend_set(chat, p)
            return ui_cats("ac", "", "Choose a new category.", "ic", selected=p["cat"])
        if field == "d":
            pend_set(chat, p)
            return ui_dates("a", f"Choose a new date (now: {fdate(p['date'])}).", "ic", paid=p.get("paid"))
        p["await"] = "add_amt" if field == "a" else "add_note"
        pend_set(chat, p)
        if field == "a":
            return ("Send the amount" + (f" (now: {money(p['amt'])})." if p.get("amt") else ".")), [[("Back", "ic")]]
        return "Send the remarks (now: " + esc(p.get("note") or "none") + "). Send a dash (-) to clear them.", [[("Back", "ic")]]
    if op == "l":   # list: l (choose budget) or l:key[:page]
        if len(a) == 1:
            return ui_budgets(s, "l", "<b>View, edit or delete</b>\nWhich budget?")
        return ui_list(s, a[1], int(a[2]) if len(a) > 2 else 0)
    if op == "ld":   # one day of the Daily budget
        return ui_day(s, a[1])
    if op == "ev":
        return ui_entry(s, a[1], int(a[2]), a[3])
    if op == "ee":  # edit one field of an entry: ee:field:key:idx:h
        field, key, idx, h = a[1], a[2], int(a[3]), a[4]
        x = find(s, key, idx, h)
        back = f"ev:{key}:{idx}:{h}"
        if field == "c":
            return ui_cats("ec", f":{key}:{idx}:{h}", f"Choose a new category (now: {esc(x['cat'])}).", back, selected=x["cat"])
        if field == "d":
            return ui_dates(f"{key}:{idx}:{h}", f"Choose a new date (now: {fdate(x['date'])}).", back)
        p = {"mode": "edit", "key": key, "idx": idx, "h": h, "await": "edit_amt" if field == "a" else "edit_note"}
        if field == "a":
            return ask_text(chat, mid, p, f"Send the new amount (now: {money(x['amt'])}).")
        return ask_text(chat, mid, p, "Send the new remarks (now: " + esc(x.get("note") or "none") + "). Send a dash (-) to clear them.")
    if op == "ec":  # ec:catIndex:key:idx:h
        return edit_entry(a[2], int(a[3]), a[4], cat=cat_sorted()[int(a[1])])
    if op == "dl":  # ask before deleting
        key, idx, h = a[1], int(a[2]), a[3]
        x = find(s, key, idx, h)
        return (
            f"<b>Delete this expense?</b>\n{fdate(x['date'])} · {esc(x['cat'])} · {outflow(x['amt'])}\nThis cannot be undone.",
            [[("Delete", f"dy:{key}:{idx}:{h}"), ("Cancel", f"ev:{key}:{idx}:{h}")]],
        )
    if op == "dy":
        key, idx, h = a[1], int(a[2]), a[3]

        def fn(st):
            gone = find(st, key, idx, h)["date"]
            latest(st)["env"][key]["spends"].pop(idx)
            return st, gone

        st, gone = mutate(fn)
        text, rows = ui_day(st, gone) if key == "daily" else ui_list(st, key)   # back to that day, or to all days if it is now empty
        return "<b>Deleted.</b>\n\n" + text, rows
    raise BotError("I did not understand that button.")


def on_text(chat, text):
    """Return a screen for a typed message."""
    s = _cfg["load"]()
    if s is None:
        raise BotError("There is no saved data yet. Open the website once first.")
    t = text.strip()
    cmd = t.split()[0].split("@")[0].lower() if t.startswith("/") else ""
    if cmd in ("/start", "/menu"):
        pend_set(chat, None)
        return ui_menu(s)
    if cmd == "/summary":
        send_summary(chat)
        return None
    if cmd == "/onhold":
        return ui_hold()
    if cmd == "/shortcut":
        return (
            "<b>iPhone Shortcut set-up</b>\nAdd a <b>Get Contents of URL</b> action at the end of your Shortcut:\n\n"
            f"URL: <code>{SITE_URL}/api/inbox</code>\nMethod: <code>POST</code>\n"
            f"Headers: <code>X-Inbox-Key</code> = <code>{inbox_key()}</code>\n"
            "Request Body: JSON, one text field <code>text</code> = the notification text\n\n"
            "Keep the key private: anyone with it can put payments on hold (nothing more).",
            [[("Menu", "m")]],
        )
    if cmd == "/cancel":
        pend_set(chat, None)
        return ui_menu(s, "Cancelled.")
    if cmd == "/help":
        return (
            "<b>How to use this bot</b>\nTap <b>Add spending</b> and follow the buttons: budget, category, date, then the amount.\n\n"
            "Shortcut: just send an amount and remarks, like <code>25000 lunch</code> or <code>25k coffee</code>, "
            "and I will ask for the budget, category and date.\n\n"
            "Payments your iPhone sends wait in <b>On hold</b> until you add them (/onhold). /shortcut shows the iPhone set-up.\n\n"
            "/menu shows the main menu and /cancel stops what you are doing.",
            [[("Menu", "m")]],
        )
    p = pend_get(chat)
    if p and p.get("await") == "amt_note":
        r = parse_amount(t)
        if not r:
            return "I could not find an amount. Send it like this: <code>25000 lunch</code>", [[("Cancel", "m")]]
        p["amt"], p["note"] = r
        return save_new(chat, p)
    if p and p.get("await") in ("add_amt", "add_note"):
        if p["await"] == "add_amt":
            r = parse_amount(t)
            if not r:
                return "I could not read that amount. Send just a number, like <code>25000</code>.", [[("Back", "ic")]]
            p["amt"] = r[0]
        else:
            p["note"] = "" if t == "-" else t
        p.pop("await")
        pend_set(chat, p)
        return ui_confirm(s, p)
    if p and p.get("await") == "edit_amt":
        r = parse_amount(t)
        if not r:
            return "I could not read that amount. Send just a number, like <code>25000</code>.", [[("Cancel", f"ev:{p['key']}:{p['idx']}:{p['h']}")]]
        pend_set(chat, None)
        return edit_entry(p["key"], p["idx"], p["h"], amt=r[0])
    if p and p.get("await") == "edit_note":
        pend_set(chat, None)
        return edit_entry(p["key"], p["idx"], p["h"], note="" if t == "-" else t)
    r = parse_amount(t)   # quick add: "25000 lunch"
    if r:
        pend_set(chat, {"mode": "add", "amt": r[0], "note": r[1]})
        return ui_budgets(s, "ab", f"<b>Add {money(r[0])}</b>" + (f" · {esc(r[1])}" if r[1] else "") + "\nWhich budget?")
    return ui_menu(s, "I did not understand that. Send an amount like <code>25000 lunch</code>, or use the buttons.")


# ---------- entry point ----------
def handle_update(u):
    if not enabled():
        return
    cb = u.get("callback_query")
    msg = u.get("message")
    if cb:
        uid, chat = cb["from"]["id"], cb["message"]["chat"]["id"]
        mid = cb["message"]["message_id"]
    elif msg and msg.get("text"):
        uid, chat, mid = msg["from"]["id"], msg["chat"]["id"], None
    else:
        return
    if uid not in _cfg["allowed"] or msg and msg["chat"].get("type") != "private":
        if msg:   # the ID is shown so it can be added to TELEGRAM_ALLOWED_IDS
            api("sendMessage", chat_id=chat, text=f"This bot is private. Your Telegram ID is {uid}.")
        return
    ack = None
    if cb:   # tell Telegram the button was received while we do the work, instead of waiting for it first
        ack = threading.Thread(target=api, args=("answerCallbackQuery",), kwargs={"callback_query_id": cb["id"]})
        ack.start()
    try:
        with _cfg["shared"]():   # one database connection for all the steps of this update
            ui = on_callback(chat, mid, cb["data"]) if cb else on_text(chat, msg["text"])
    except BotError as e:
        ui = (esc(e), [[("Menu", "m")]])
    if ui:
        show(chat, mid, ui)
    if ack:
        ack.join()
