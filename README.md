<div align="center">

<img src="static/favicon.svg" width="76" alt="">

# darren's finance

**A personal finance app built around one rule: every salary is split the same way, every month.**

I built it from scratch for myself and my partner: a website for the full picture,<br>
a Telegram bot that logs a coffee in a few taps and catches my GoPay payments by itself,<br>
and the whole site as a Telegram Mini App.

[**Try the live demo**](https://darrens-finance.vercel.app) &nbsp;·&nbsp; [See it in action](#see-it-in-action) &nbsp;·&nbsp; [Telegram bot, GoPay and Mini App](#telegram) &nbsp;·&nbsp; [How it works](#the-big-picture)

![Python](https://img.shields.io/badge/Python-3.14-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-backend-000000?logo=flask&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-no%20framework-3178C6?logo=typescript&logoColor=white)
![Chart.js](https://img.shields.io/badge/Chart.js-charts-FF6384?logo=chartdotjs&logoColor=white)
![Supabase](https://img.shields.io/badge/Supabase-Postgres-3FCF8E?logo=supabase&logoColor=white)
![Vercel](https://img.shields.io/badge/Vercel-hosting-000000?logo=vercel&logoColor=white)
![Telegram](https://img.shields.io/badge/Telegram-bot-26A5E4?logo=telegram&logoColor=white)

</div>

<img src="docs/media/hero.webp" alt="The Dashboard in a browser, the same app on a phone, and the Telegram bot sending a finance summary">

<sub>Every picture and animation in this README uses the demo's random data. The real data is private. On the <a href="https://darrens-finance.vercel.app">live site</a>, click <b>Try the demo</b> to explore it yourself.</sub>

## See it in action

<img src="docs/media/tour.webp" alt="A tour of the website: the Dashboard diagram builds itself, the spending charts, the Wealth page with stocks and gold, the Spending page, and the privacy eye hiding every number">

### A closer look

<table>
<tr>
<td width="50%" align="center"><img src="docs/media/dashboard.webp" alt="The salary flow diagram"><br><b>Where the salary goes</b><br><sub>One salary branches into cash saving, fixed expenses and three budgets. The corner button copies it as a picture</sub></td>
<td width="50%" align="center"><img src="docs/media/charts.webp" alt="Spending breakdown: donut by category and stacked daily trend"><br><b>Spending breakdown</b><br><sub>A donut by category and a daily trend, for any mix of budgets (here the Daily budget, with its cap)</sub></td>
</tr>
<tr>
<td width="50%" align="center"><img src="docs/media/wealth-stocks.webp" alt="Wealth page, Stocks tab"><br><b>Stocks</b><br><sub>Live prices, profit and loss, top up, sell and withdraw, with Stockbit's exact maths</sub></td>
<td width="50%" align="center"><img src="docs/media/wealth-gold.webp" alt="Wealth page, Gold tab"><br><b>Gold</b><br><sub>Treasury's live price per gram, grams held, buy and sell</sub></td>
</tr>
<tr>
<td width="50%" align="center"><img src="docs/media/wealth-cash.webp" alt="Wealth page, Cash saving tab"><br><b>Cash saving</b><br><sub>Everything that moved in and out this cycle, plus other income</sub></td>
<td width="50%" align="center"><img src="docs/media/spending.webp" alt="Spending page, Daily budget"><br><b>Spending</b><br><sub>Every day against the daily cap: green, yellow near it, red over it</sub></td>
</tr>
<tr>
<td width="50%" align="center"><img src="docs/media/pay-cycles.webp" alt="Pay cycles page"><br><b>Pay cycles</b><br><sub>A new cycle every payday; past cycles stay one click away</sub></td>
<td width="50%" align="center"><img src="docs/media/privacy.webp" alt="The Dashboard with every amount replaced by dots"><br><b>Privacy eye</b><br><sub>One tap hides every number, like a banking app</sub></td>
</tr>
</table>

### On the phone

The same four pages on a phone: KPI cards become rows, the diagram scrolls sideways, and a bottom bar replaces the sidebar.

<table>
<tr>
<td width="25%" align="center"><img src="docs/media/phone-dashboard.webp" alt="The Dashboard page on a phone"></td>
<td width="25%" align="center"><img src="docs/media/phone-wealth.webp" alt="The Wealth page on a phone"></td>
<td width="25%" align="center"><img src="docs/media/phone-spending.webp" alt="The Spending page on a phone"></td>
<td width="25%" align="center"><img src="docs/media/phone-cycles.webp" alt="The Pay cycles page on a phone"></td>
</tr>
<tr>
<td align="center"><b>Dashboard</b><br><sub>What came in, what went out and what is left</sub></td>
<td align="center"><b>Wealth</b><br><sub>Cash saving, stocks and gold in one place</sub></td>
<td align="center"><b>Spending</b><br><sub>Every budget: what is spent and what is left</sub></td>
<td align="center"><b>Pay cycles</b><br><sub>A new cycle every payday, mostly filled in</sub></td>
</tr>
</table>

## Why I built it

Spreadsheets and bank apps never matched how I actually think about money. I get paid once a month, on a date that moves around the last week of the month, and I split every salary the same way:

- **20%** goes straight into a cash saving.
- The rest pays my **fixed expenses**, then funds three budgets: **daily**, **date** and **free to use**.
- Whatever is left in a budget can be moved into cash saving, or carried over to the next month.
- Other income that is not salary can be added to cash saving too.
- New money for investing (stocks and gold) is taken from cash saving, so my wealth is always honest.

So I made a small website that follows exactly those rules.

## What it does

- **Dashboard:** a flow diagram that shows how one salary branches into savings, fixed expenses and budgets, and what is left in each, plus spending charts: a donut by category (with a Top 5, Top 10 or All switch) and a daily trend that shows every category.
- **Wealth:** cash saving, stocks (Stockbit) and gold (Treasury) in one place, with live prices, profit or loss, and buying and selling that moves money to and from cash saving. The stock maths copies Stockbit's own, so my numbers match the app.
- **Spending:** every expense by budget, with a daily cap that turns each day green or red.
- **Pay cycles:** start a new cycle every payday. Past cycles stay saved and can be opened any time.
- **Copy as image:** one button copies the Dashboard diagram as a picture, ready to paste into a chat.
- **Privacy eye:** one button that hides every number on screen, like in a banking app.
- **Telegram:** a bot for everyday spending, GoPay payments that arrive there by themselves, and the whole website as a Mini App ([all of it below](#telegram)).
- **Salary slips:** the PDF opens on the page. Phones cannot ask for a PDF's password there, so on a phone the site draws the slip itself, with its own password box that never sends the password anywhere.
- **Remembers my place:** a refresh keeps the same page, tab and scroll position.
- **Works on phones, tablets and laptops.**
- **Guest demo:** a visitor gets randomly generated data and simulated prices. Nothing is saved, and the server refuses to hand guests any real data.

## Telegram

Opening a website for every coffee is too much effort, so the everyday work happens in Telegram. There are three parts:

- [**The bot**](#the-bot): log, view and fix spending, or ask for a finance summary.
- [**The GoPay automation**](#the-gopay-automation): every GoPay payment shows up in the bot by itself, ready to be added.
- [**The Mini App**](#the-mini-app): the whole website, opened inside Telegram.

Only the Telegram IDs on my allow-list get in. The bot tells anyone else "This bot is private" and shows them their own Telegram ID, which is all I need to add my partner later.

### The bot

<table>
<tr>
<td width="33%" align="center"><img src="docs/media/telegram-quick-add.webp" alt="Telegram: sending 25k coffee, then tapping Daily budget, Food and drink and Today; the bot saves it and shows what is left"></td>
<td width="33%" align="center"><img src="docs/media/telegram-view.webp" alt="Telegram: View, edit or delete, then Daily budget: the days so far, the budget so far, and one button per day marked under, near or over the cap"></td>
<td width="33%" align="center"><img src="docs/media/telegram-summary.webp" alt="Telegram: the menu, then Finance summary sends a picture of the Dashboard diagram"></td>
</tr>
<tr>
<td align="center"><b>Quick add</b><br><sub>Type <code>25k coffee</code>, tap budget, category and date</sub></td>
<td align="center"><b>View, edit or delete</b><br><sub>The Daily budget day by day, against the cap</sub></td>
<td align="center"><b>Finance summary</b><br><sub>A picture of the Dashboard, whenever I ask</sub></td>
</tr>
</table>

<sub>The chats come from the bot's real code running on the demo data, with every reply and button it would send. Only the Telegram-style frame around them is redrawn.</sub>

The bot works on the **daily, date and free spending** budgets, with the same data, rules and category list as the website.

- **Quick add:** start a message with the amount, such as `25000 lunch`, `25k coffee` or `1.5jt rent` (`k` and `rb` mean thousand, `jt` means million).
- **Guided add:** `/menu` leads through the same steps with buttons only.
- **What is left:** every budget shows what I spent, out of how much, and what is left or how far over. The Daily budget also compares the budget so far (cap × days) with the actual spend.
- **View, edit and delete:** the daily budget is listed day by day, the date and free budgets newest first. Delete always asks first.
- **Finance summary:** a picture of my Dashboard diagram with the time it was taken, plus a **Full size file** button because Telegram shrinks photos.

There are two ways to add spending, and both end in the same place:

```mermaid
flowchart TD
    START(["Message to the bot"]) --> Q{"Starts with an amount?"}
    Q -- "yes: 25000 lunch" --> QA["Amount and remark are known"]
    Q -- "no: /menu" --> MENU["Menu<br/>Add spending, or View, edit or delete"]
    MENU --> AS["Add spending"]
    QA --> BUD["Choose budget"]
    AS --> BUD
    BUD --> CAT["Choose category<br/>A to Z, Other last"]
    CAT --> DT["Choose date<br/>Today, Yesterday or a calendar"]
    DT --> K{"Amount known?"}
    K -- "yes" --> SAVED["Saved to the newest cycle"]
    K -- "no" --> ASK["Send the amount and remarks"] --> SAVED
    MENU --> VIEW["View, edit or delete"]
    VIEW --> LIST["Daily: days with under, near or over cap<br/>Date and Free: newest first"]
    LIST --> ENT["Pick an entry<br/>edit category, date, amount or remarks, or delete"]

    classDef step fill:#fff4e0,stroke:#e08a00,color:#222
    classDef done fill:#e3f6e8,stroke:#2e9d4f,color:#222
    class QA,MENU,AS,BUD,CAT,DT,ASK,VIEW,LIST,ENT step
    class SAVED done
```

Behind the buttons, this is what happens when I send `25k coffee`:

```mermaid
sequenceDiagram
    actor Me
    participant TG as Telegram
    participant W as Webhook on Vercel
    participant DB as Supabase

    Me->>TG: 25k coffee
    TG->>W: POST /telegram/webhook
    W->>W: Check Telegram secret header
    W->>W: Check my Telegram ID is on the allow-list
    W->>W: Read amount 25,000 and remark coffee
    W->>DB: Remember this unfinished chat in bot_pending
    W-->>TG: Which budget? with buttons
    TG-->>Me: Daily, Date, Free to use
    Me->>TG: Tap a budget, a category, then a date
    TG->>W: One callback per tap
    W-->>TG: Acknowledge the tap right away
    W->>DB: Load data, add the expense, save with the revision check
    W->>DB: Clear the unfinished chat
    W-->>TG: Saved
    TG-->>Me: Confirmation
```

The bot is a webhook on the same Vercel deployment as the website (code in `telegram_bot.py`), and Telegram's secret header is checked on every request. To try it on a laptop without a webhook, run `tools/telegram_poll.py`.

#### How the finance summary picture gets to Telegram

The diagram depends on live prices that only the browser has, so the browser draws the picture and the bot only passes it on. That means the picture is only as new as the last time the website was open, which is why the caption shows when it was taken. To keep phones smooth, a phone only draws the picture when the page is hidden or after 45 seconds without a touch.

```mermaid
sequenceDiagram
    participant B as Browser, site open
    participant S as Server
    participant DB as Supabase snapshot table
    participant TG as Telegram bot
    actor Me

    B->>B: Draw the Dashboard diagram as a PNG
    B->>S: Upload the picture, only if it changed
    S->>DB: Keep one picture with its time and data revision
    Me->>TG: Finance summary
    TG->>DB: Read the picture
    TG-->>Me: Photo with the time it was taken
    Note over B,DB: A picture from an older tab never replaces a newer one
    Note over TG,Me: If the data changed since, the caption says to open the website
```

Safari (iPhone and Mac) draws a few styles wrongly inside such a picture: rounded corners, soft shadows, and anything past two thirds of the width at a 1.5x scale. So in Safari the picture swaps those for forms it draws correctly. The same drawing powers the **Copy as image** button on the website. When the privacy eye is on, the copied picture has dots instead of numbers. The picture for the bot always has the real numbers, and only the people on the allow-list can ask for it.

### The GoPay automation

I pay for a lot with GoPay, and I don't type those payments at all. An automation on my iPhone passes each one on, and the bot asks me where it belongs.

<p align="center"><img src="docs/media/telegram-on-hold.webp" width="266" alt="Telegram: a GoPay payment from the iPhone arrives on hold; Add now, Daily budget, Food and drink, then Check and save"></p>

1. **I pay with GoPay**, and its notification appears on my iPhone.
2. **An iPhone Shortcut runs by itself.** It only goes on when the title says the transfer or payment was successful, so top-ups and promotions are never sent.
3. **The site reads the text,** for example `Spending from GoPay: Rp10.000 sent to KOPI SENJA.`, and picks out the app, the amount and the remarks.
4. **The payment waits on hold,** and the bot messages me straight away with three buttons:
   - **Add now:** choose the budget and the category. The date, the amount and the remarks are already filled in, and a last **Check and save** screen lets me change them.
   - **Later:** it stays under **On hold (n)** in the menu, so a busy day can be cleared in the evening.
   - **Not spending:** for transfers between my own accounts. It asks first and adds nothing.

Nothing enters my budgets until I say so. The Shortcut is set up for GoPay now, and Bank Jago comes later.

```mermaid
sequenceDiagram
    actor Me
    participant SC as iPhone Shortcut
    participant S as Server on Vercel
    participant DB as Supabase
    participant TG as Telegram bot

    Me->>Me: Pay with GoPay
    SC->>S: POST /api/inbox with the notification text and the key
    S->>S: Check the key, read the app and the amount
    S->>DB: Add to the on-hold list
    S->>TG: New payment, with Add now, Later and Not spending
    TG-->>Me: Message
    Me->>TG: Add now, budget, category, Save
    TG->>DB: Add the expense, remove it from on hold
```

- **Private:** the Shortcut sends its text to `POST /api/inbox` with a secret key. The bot shows the address and the key with `/shortcut`. All the key can do is put a payment on hold.
- **No doubles:** the same notification sent twice within a minute counts once, and a double tap on Save cannot add a payment twice.
- **Out of the way:** payments on hold are stored apart from the finance data, so a new one never interrupts an open website tab.

### The Mini App

For everything else, **Open app** beside the message box opens the full website as a **Telegram Mini App**. There is no login screen, and the numbers start hidden until I tap the eye.

<p align="center"><img src="docs/media/miniapp-open.webp" width="266" alt="Telegram Mini App: tapping Open app slides up the Dashboard with its numbers hidden; the eye button shows them, then the diagram, the Spending page and the Wealth page"></p>

It is the same website, opened by Telegram instead of a browser. Telegram passes along who opened it, signed with the bot's token, so nobody can fake it.

```mermaid
sequenceDiagram
    actor Me
    participant T as Telegram app
    participant S as Server on Vercel

    Me->>T: Tap Open app
    T->>S: Open /telegram/app
    Note over T: Telegram adds my ID, the time and a signature
    T->>S: POST /auth/telegram with the signed data
    S->>S: Check the signature, its age (1 hour at most) and the allow-list
    alt Allowed
        S-->>T: Session cookie, then the normal site with the numbers hidden
    else Forged, too old or not on the list
        S-->>T: Refused, no data is sent
    end
```

Phones behave a little differently inside Telegram, so the site adapts:

- **Copy as image:** Telegram on Android does not let a page copy pictures, so there the bot sends the picture to my own chat instead.
- **Telegram in a desktop browser** cannot keep the sign-in, so it shows a link to the website.

To switch the button on, run `uv run python tools/telegram_poll.py miniapp https://<your site>/telegram/app`; `miniapp off` brings the command menu back.

## The big picture

Everything runs on free tiers. GitHub holds the code, Vercel runs it, and Supabase stores the data. Every push to `main` deploys by itself.

```mermaid
flowchart LR
    subgraph users["Me and my partner"]
        B["Browser or phone<br/>HTML, CSS, TypeScript"]
        T["Telegram app"]
        SC["iPhone Shortcut<br/>GoPay payments"]
    end

    subgraph vercel["Vercel, Singapore"]
        F["Flask app<br/>pages, API, login, bot webhook"]
    end

    subgraph supa["Supabase Postgres"]
        D1[("app_state<br/>all my finance data")]
        D2[("quotes<br/>price cache")]
        D3[("bot_pending<br/>unfinished bot chats,<br/>payments on hold")]
        D4[("slips<br/>salary slips")]
        D5[("snapshot<br/>picture of the Dashboard")]
    end

    Y["Yahoo Finance<br/>stock prices"]
    TR["Treasury website<br/>gold prices"]
    TG["Telegram servers"]
    G["GitHub<br/>public repo"]

    B -- "HTTPS, signed-in session" --> F
    B -- "live gold feed, WebSocket" --> TR
    T --> TG
    T -- "Mini App, signed by Telegram" --> F
    SC -- "payment text and a secret key" --> F
    TG -- "webhook" --> F
    F --> D1
    F --> D2
    F --> D3
    F --> D4
    F --> D5
    F -- "yfinance" --> Y
    F -- "gold price history" --> TR
    G -- "push to main deploys automatically" --> F

    classDef app fill:#fff4e0,stroke:#e08a00,color:#222
    classDef data fill:#e6f0ff,stroke:#0060af,color:#222
    classDef ext fill:#f1f1f1,stroke:#777,color:#222
    class B,T,SC,F app
    class D1,D2,D3,D4,D5 data
    class Y,TR,TG,G ext
```

The same code also runs on my laptop. Without `DATABASE_URL` it keeps everything in local JSON files, needs no login, and works as a sandbox.

## Inside the website

After signing in (Google, a password, automatically inside Telegram, or the demo), there are four pages. They all read one in-memory copy of the data and calculate every number from it, so a number can never differ between two pages.

```mermaid
flowchart TD
    L["Login page<br/>Google, password or Try the demo"] -->|"owner session"| APP
    MA["Telegram Mini App<br/>Open app button, no login screen"] -->|"owner session"| APP
    L -->|"guest session"| DEMO["Demo<br/>random data made in the browser<br/>nothing saved, server answers 403"]
    DEMO --> APP

    subgraph APP["App, one page that switches views"]
        direction TB
        S[("Data in memory<br/>cycles, budgets, wealth")]
        CALC["calcAll<br/>derives every number"]
        S --> CALC
        CALC --> P1["Dashboard<br/>KPI cards, salary flow,<br/>wealth map, spending charts"]
        CALC --> P2["Wealth<br/>Cash saving, Stocks, Gold"]
        CALC --> P3["Spending<br/>Fixed expenses, Daily, Date,<br/>Free to use, Cash saving"]
        CALC --> P4["Pay cycles<br/>start and edit cycles"]
    end

    APP -- "GET and PUT /api/state" --> DB[("Supabase<br/>app_state")]

    classDef page fill:#fff4e0,stroke:#e08a00,color:#222
    classDef data fill:#e6f0ff,stroke:#0060af,color:#222
    class P1,P2,P3,P4 page
    class S,DB data
```

### The money rules the site follows

This is the whole idea behind the app: one salary, split the same way every month.

```mermaid
flowchart TD
    SAL["Salary<br/>paid on payday, starts a new cycle"] --> CASH["20% to Cash saving"]
    INC["Other income<br/>money that is not salary"] --> CASH
    SAL --> REST["Remaining 80%"]
    REST --> FIX["Fixed expenses<br/>copied to every new cycle"]
    FIX --> DAILY["Daily budget<br/>with a per-day cap"]
    FIX --> DATE["Date budget"]
    FIX --> FREE["Free to use<br/>whatever is left"]

    DAILY -- "leftover moved in" --> CASH
    DATE -- "leftover moved in" --> CASH
    FREE -- "leftover moved in" --> CASH
    DAILY -. "not moved: carries over" .-> NEXT["Same budget in the next cycle"]
    DATE -.-> NEXT
    FREE -.-> NEXT

    CASH -- "top up" --> STK["Stocks"]
    CASH -- "buy" --> GLD["Gold"]
    STK -- "sell or withdraw" --> CASH
    GLD -- "sell" --> CASH
    CASH --> W["Total wealth<br/>Cash saving + Stocks + Gold"]
    STK --> W
    GLD --> W

    classDef inflow fill:#e3f6e8,stroke:#2e9d4f,color:#222
    classDef box fill:#fff4e0,stroke:#e08a00,color:#222
    classDef wealth fill:#ece8ff,stroke:#2f2590,color:#222
    class SAL,INC,CASH inflow
    class REST,FIX,DAILY,DATE,FREE,NEXT box
    class STK,GLD,W wealth
```

### Saving without overwriting myself

Each browser tab holds the whole data and saves all of it, so two open devices could overwrite each other. A revision number (`_rev`) prevents that. The server refuses a save from a tab that is behind, and that tab reloads. The Telegram bot follows the same rule.

```mermaid
sequenceDiagram
    participant A as Laptop tab
    participant S as Server
    participant B as Phone or bot

    A->>S: load data
    S-->>A: data, revision 5
    B->>S: load data
    S-->>B: data, revision 5
    B->>S: save a new expense, based on revision 5
    S-->>B: saved, now revision 6
    A->>S: save an edit, based on revision 5
    S-->>A: 409, your data is out of date
    A->>S: reload data
    S-->>A: data, revision 6
```

## Live prices for stocks and gold

Stocks and gold are tracked live with no paid data source. Neither Stockbit nor Treasury has a public API for my account, so I type in my lots and purchases once. The site then prices them with live market data, and it never touches my real accounts.

### Stocks: Yahoo Finance

```mermaid
flowchart LR
    subgraph browser["Browser"]
        POLL["Price timer<br/>every 15 s while the market is open<br/>every 2 min when closed<br/>paused when the tab is hidden"]
        STK["Stocks value<br/>lots × 100 shares × price"]
    end

    subgraph server["Flask on Vercel"]
        CHK{"Saved in the quotes table<br/>less than 10 s ago?"}
        YF["yfinance"]
        SAVE["Save price and trade time<br/>in the quotes table"]
        OLD["Use the last saved price<br/>marked as stale"]
    end

    YAHOO["Yahoo Finance"]

    POLL -- "GET /api/quotes<br/>TICKER.JK" --> CHK
    CHK -- "yes" --> OUT["Prices sent back"]
    CHK -- "no" --> YF
    YF <--> YAHOO
    YF -- "got a price" --> SAVE --> OUT
    YF -- "Yahoo failed" --> OLD --> OUT
    OUT --> STK

    classDef app fill:#fff4e0,stroke:#e08a00,color:#222
    classDef ext fill:#f1f1f1,stroke:#777,color:#222
    classDef calc fill:#e3f6e8,stroke:#2e9d4f,color:#222
    class POLL,CHK,YF,SAVE,OLD,OUT app
    class YAHOO ext
    class STK calc
```

- **Prices:** Indonesian stocks use the `.JK` ending on Yahoo. They are delayed by about 10 minutes, and the site only polls quickly during trading hours (Monday to Friday, 09:00 to 16:00 Jakarta time). The header shows both when the price was traded ("price from") and when the site last checked ("updated").
- **Cache:** the `quotes` table means many page loads share one Yahoo request, which keeps the site fast and polite to Yahoo.
- **Fallback:** if Yahoo is down or blocks the request, the last saved price is shown and marked as stale instead of an error.
- **Stockbit's maths:** I worked out how Stockbit calculates things and copied it exactly. A buy costs shares × price × 1.0015 (the fee), the average price is kept to 4 decimals, and a sell leaves the average unchanged. Stockbit keeps the decimals inside and cuts them off on screen, never rounds, so the site does the same. After the market closed, every number on my Stocks tab matched the app.
- **Selling:** an **Auto** and **Manual** switch. Auto works out the amount received from the lots and the live price after the 0.25% sell fee. Manual lets me type the exact amount.

### Gold: Treasury

Yahoo has no Indonesian gold price, and a rough estimate from world gold futures was off by about 1%. So the site now uses Treasury's own price per gram, the same data its website shows. It tries four sources, newest first, and always says which one is in use.

```mermaid
flowchart TD
    subgraph treasury["Treasury website data"]
        WS["Live feed<br/>WebSocket, a new price every minute"]
        REST["Price history API<br/>a new point every 5 minutes"]
    end

    BR["Browser listens to the live feed<br/>and reconnects if it drops"]
    FL["Flask asks the history API<br/>browser checks every 15 s"]
    YE["Yahoo estimate<br/>GC=F × USDIDR ÷ 31.1035 × 0.998"]
    SV["Last saved price"]
    PRICE{{"Gold price per gram<br/>buy and sell<br/>the newest price wins"}}

    WS --> BR --> PRICE
    REST --> FL --> PRICE
    YE -. "only if Treasury fails" .-> PRICE
    SV -. "only if nothing loads" .-> PRICE
    PRICE --> VAL["Gold value and profit<br/>shown with the time of the price"]

    classDef app fill:#fff4e0,stroke:#e08a00,color:#222
    classDef ext fill:#f1f1f1,stroke:#777,color:#222
    classDef calc fill:#e3f6e8,stroke:#2e9d4f,color:#222
    class BR,FL,YE,SV app
    class WS,REST ext
    class PRICE,VAL calc
```

- **Why the browser listens to the live feed:** a serverless function on Vercel cannot keep a WebSocket open, so the browser connects directly. The server only handles the slower history API.
- **Buying:** I enter the amount paid and the buy price per gram, and the site works out the grams (rounded down to 6 decimals, like the app).
- **Yahoo fallback:** `GC=F` is gold futures in US dollars per troy ounce, and one troy ounce is 31.1035 grams. I multiply by `USDIDR=X` to get rupiah per gram, then by 0.998, a factor I calibrated against the Treasury app.
- **Demo:** guests get simulated prices made in the browser, and never call Yahoo or Treasury.
- **Unofficial data:** these are not published developer APIs. If either source changes, the site drops to the next one, and the label under the price says so.

## How it is built

| Part | Choice |
|---|---|
| Backend | Python and Flask |
| Frontend | HTML, CSS and TypeScript in strict mode, no framework. The JavaScript made from it is in the repo too, so nothing has to be built to run or deploy the site |
| Design | A "liquid glass" look with bank brand colors and Fluent UI System Icons |
| Stock prices | Yahoo Finance through `yfinance` |
| Gold prices | Treasury's live feed (WebSocket) and price history, with a Yahoo estimate as a backup |
| Charts and pictures | Chart.js for the charts, html-to-image for the diagram picture |
| Database | Supabase Postgres on the live site, a local JSON file when running on my laptop |
| Login | Google sign-in with an allow-list, plus a password as a backup; automatic inside Telegram |
| Telegram | Bot API through a webhook, an iPhone Shortcut for GoPay payments, and the site as a Mini App |
| Hosting | Vercel (every push to `main` deploys automatically) |
| Python tooling | [uv](https://docs.astral.sh/uv/) |

The same code runs both locally and on the web. If `DATABASE_URL` is set, it uses the database. If not, it keeps everything in `data/` and needs no login.

## Run it yourself

You need Python 3.14 and [uv](https://docs.astral.sh/uv/).

```bash
uv run python app.py
```

Then open http://127.0.0.1:5000. On a fresh clone the app starts with an empty cycle, so you can enter your own salary and budgets.

The page's code is TypeScript, in `ui/`. To change it you also need [Node.js](https://nodejs.org) 22.13 or newer:

```bash
cd ui
npm install      # once
npm run build    # checks the types, then writes static/js/
npm run watch    # the same, after every save
```

To use the login and the database, set these environment variables (a local `.env` file works):

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | Postgres connection string (use a pooler URL on Vercel) |
| `SITE_PASSWORD` | Password sign-in |
| `SECRET_KEY` | Signs the session cookie |
| `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` | Google sign-in |
| `ALLOWED_EMAILS` | Comma-separated emails allowed to sign in with Google |
| `TELEGRAM_BOT_TOKEN` | Token from BotFather (only if you want the bot) |
| `TELEGRAM_ALLOWED_IDS` | Comma-separated Telegram IDs allowed to use the bot |
| `GUEST_DEMO=0` | Optional. Turns the demo off |

## Project layout

```
app.py              Flask app: pages, API, login, price cache, bot webhook
telegram_bot.py     The Telegram bot
templates/          Login page, the app shell and the Mini App's opening page
ui/app.ts           All app logic and views
ui/charts.ts        The two Dashboard charts
ui/snapshot.ts      Copy as image, and the picture the bot sends
ui/demo.ts          Random demo data and simulated prices
ui/telegram.ts      Fits the site to Telegram's window (Mini App only)
ui/types.d.ts       The shape of all the data: cycles, budgets, stocks, gold, charts
static/js/          The JavaScript made from ui/ (never edited by hand)
static/css/         The whole theme, including every responsive rule
static/categories.json  The category list shared by the site and the bot
tools/              Helper scripts (icon builder, database import, backup, local bot polling, README pictures)
docs/media/         The pictures and animations in this README, made by tools/make_readme_media.py
```

To redraw every README picture from the demo data (needs ffmpeg): `uv run --with playwright --with pillow python tools/make_readme_media.py`.

## A note on privacy

This repository is public, so it contains **no personal or financial data and no credentials**. My real data lives only in the private database, and secrets live only in environment variables.

## Credits

- Icons: [Fluent UI System Icons](https://github.com/microsoft/fluentui-system-icons) by Microsoft (MIT license, see `static/icons/`).
- Charts use [Chart.js](https://www.chartjs.org/) (MIT license), included in `static/vendor/`.
- Bank and wallet logos for BCA, Jago and GoPay come from [hafidznoor/idn-finlogos](https://github.com/hafidznoor/idn-finlogos) (CC BY-NC 4.0, personal use). The Stockbit and Treasury logos belong to their owners. All brand names and logos are trademarks of their respective companies, and I am not affiliated with any of them.
- The diagram picture uses [html-to-image](https://github.com/bubkoo/html-to-image) (MIT license), included in `static/vendor/`.
- Salary slips on phones are drawn with [PDF.js](https://github.com/mozilla/pdf.js) by Mozilla (Apache 2.0 license), included in `static/vendor/`.
- Font: [Nunito](https://fonts.google.com/specimen/Nunito) from Google Fonts.

## License

The code is released under the [MIT License](LICENSE), © Mathew Darren Kusuma. It covers the code only, not the logos, icons and bundled libraries listed in [Credits](#credits), which belong to their owners and keep their own terms.

<sub>This is a personal project and not financial advice. Prices from Yahoo Finance and Treasury come from unofficial sources, and stock prices are delayed.</sub>
