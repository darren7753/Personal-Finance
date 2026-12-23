// The shapes of everything the site works with. Types only: this file never reaches the browser.

// ---------- the saved data (what /api/state holds) ----------
type EnvKey = 'daily' | 'date' | 'free';
type Tab = 'dash' | 'wealth' | 'spend' | 'cycles';
type SpendTab = EnvKey | 'cash';
type WealthTab = 'savings' | 'stocks' | 'gold';
type Wallet = 'gopay' | 'bca' | 'jago';

interface Spend { date: string; cat: string; note: string; amt: number }
interface FixedItem { cat: string; name: string; amount: number; icon?: string }
interface Env { name: string; sub: string; amount: number; cap?: number; wallet: Wallet; icon: string; spends: Spend[]; moved: number; carry?: number }
type Envs = Record<EnvKey, Env>;
/** One payday to the next. `tracked: false` = only the salary is known (the months before tracking started). */
interface Cycle { id: string; label: string; payday: string; salary: number; savePct: number; fixed: FixedItem[]; env: Envs; tracked?: boolean }

interface Holding { ticker: string; lots: number; invested: number; lastValue?: number }
interface StockSale { id: string; date: string; ticker: string; lots: number; proceeds: number; cost: number }
interface GoldItem { id: string; date: string; grams: number; paid: number; price?: number; note: string }
/** Money in or out of cash saving. `back: true` = coming in (a sale, or other income). `cut` = the purchases a gold sale used up. */
interface Transfer {
  id: string; date: string; type: 'stockbit' | 'gold' | 'expense' | 'income'; back?: boolean; cat?: string; amount: number; note: string;
  goldId?: string; grams?: number; cut?: GoldItem[];
}
interface Wealth {
  stocks: { cash: number; holdings: Holding[]; sales?: StockSale[] };
  gold: { pricePerGram: number; items: GoldItem[]; lastAuto?: number; manual?: boolean; seeded?: boolean };
  transfers: Transfer[];
}
interface State { activeId: string; basePrevSavings: number; cycles: Cycle[]; wealth: Wealth; _rev?: number }

// ---------- worked out from it ----------
/** One cycle with its numbers, from calcAll(). */
interface Calc {
  c: Cycle; prev: number; save: number; fixedTotal: number; afterSave: number; afterFixed: number; dailyDate: number; free: number; moved: number;
  transferred: number; returned: number; other: number; income: number; toStock: number; toGold: number; fromStock: number; fromGold: number; total: number;
  untracked?: boolean;
}
/** An expense with its place in the budget's list. */
interface DayRow { x: Spend; i: number }
interface Quote { price?: number | null; prev?: number | null; ts?: number; stale?: boolean; asof?: number }
type Quotes = Record<string, Quote>;
interface Editing { key: SpendTab; i?: number; id?: string }
interface AskOptions { title: string; text?: string; ok?: string; danger?: boolean; icon?: string; single?: boolean }

/** One box of the Dashboard diagram. */
interface DiagramNode {
  id: string; cx: number; y: number; w: number; h?: number; title: string; sub?: string; tip?: string; amt: number; color?: string; bg?: string; fg?: string;
  logo?: string; neg?: number; pos?: number; big?: boolean; click?: string; lines?: [string, string][];
}

// ---------- icons ----------
type IconStyle = 'regular' | 'filled';
interface IconArt { vb: string; d?: string[]; raw?: string }
type IconTable = Record<string, Partial<Record<IconStyle, IconArt>>>;

// ---------- the Dashboard charts ----------
type SpendPart = 'fixed' | EnvKey;
type TrendType = 'stacked' | 'stacked100';
interface ChartRow { date: string; cat: string; amt: number }
interface ChartGroup { name: string; color: string; total: number; members: string[]; detail?: [string, number][] }
/** A category in the trend chart: also what was spent on each day. */
interface TrendGroup extends ChartGroup { perDay: number[] }
interface ChartData { rows: ChartRow[]; groups: ChartGroup[]; cats: TrendGroup[]; days: string[]; total: number }
interface Pill {
  i: number; pill: HTMLElement; mid: number; side: number; h: number; want: number; moved?: boolean;
  y: number; elbow: number; lx: number; ex: number; ey: number;   // filled in by layoutPills()
}
interface PillBlock { ts: Pill[]; h: number; want: number; top: number }
interface BarBox { i: number; x: number; y: number; w: number; h: number; r: number }

// Chart.js (static/vendor/chart.umd.min.js): only the parts this site uses
interface ChartPadding { left: number; right: number; top: number; bottom: number }
interface ChartElement {
  x: number; y: number; base: number; width: number; startAngle: number; endAngle: number; outerRadius: number; options: { backgroundColor: string };
}
interface ChartDataset { type?: string; label?: string; raw?: number[] | null; data: number[]; hidden?: boolean; [option: string]: unknown }
interface ChartInstance {
  canvas: HTMLCanvasElement; ctx: CanvasRenderingContext2D; width: number; height: number; currentDevicePixelRatio: number;
  data: { labels: string[]; datasets: ChartDataset[] }; options: any;
  getDatasetMeta(i: number): { data: ChartElement[]; controller: { innerRadius: number; outerRadius: number } };
  isDatasetVisible(i: number): boolean; update(mode?: string): void; draw(): void; reset(): void; resize(): void; destroy(): void;
  /** ours: set once the chart is destroyed */ $dead?: boolean;
  /** ours: where each day's bar is, for the glass look */ $bars?: BarBox[];
  /** ours: the canvas is clipped to the bars right now */ $clipped?: boolean;
}
interface ChartPlugin {
  id: string;
  beforeDatasetDraw?(chart: ChartInstance): void; afterDatasetDraw?(chart: ChartInstance): void;
  beforeDatasetsDraw?(chart: ChartInstance, args: unknown, opts: unknown): void; afterDatasetsDraw?(chart: ChartInstance, args: unknown, opts: unknown): void;
  afterDraw?(chart: ChartInstance): void; afterDestroy?(chart: ChartInstance): void;
}
interface ChartTooltipContext { chart: ChartInstance; tooltip: { opacity: number; caretX: number; caretY: number; dataPoints?: { dataIndex: number }[] } }
declare const Chart: {
  new (canvas: HTMLCanvasElement, config: { type: string; data: ChartInstance['data']; options: unknown; plugins?: ChartPlugin[] }): ChartInstance;
  defaults: { font: { family: string; weight: string }; color: string };
};

// ---------- other scripts on the page ----------
// html-to-image (static/vendor/html-to-image.min.js)
interface PictureOptions { pixelRatio: number; fontEmbedCSS: string; includeStyleProperties: string[] }
declare const htmlToImage: { getFontEmbedCSS(node: HTMLElement): Promise<string>; toBlob(node: HTMLElement, options: PictureOptions): Promise<Blob | null> };

// PDF.js (static/vendor/pdfjs/), loaded only when a salary slip is opened on a phone or tablet
interface PdfViewport { width: number; height: number }
interface PdfPage { getViewport(o: { scale: number }): PdfViewport; render(o: { canvas: HTMLCanvasElement; viewport: PdfViewport }): { promise: Promise<void> } }
interface PdfTask {
  promise: Promise<{ numPages: number; getPage(n: number): Promise<PdfPage> }>; destroy(): void;
  onPassword: (use: (password: string) => void, why: number) => void;
}
interface PdfLibrary {
  GlobalWorkerOptions: { workerSrc: string }; PasswordResponses: { INCORRECT_PASSWORD: number };
  getDocument(o: { data: Uint8Array }): PdfTask;
}

// Telegram's own script, only there inside a Telegram Mini App
interface TelegramGlobal {
  WebApp?: {
    initData: string; ready(): void; expand(): void; isVersionAtLeast(v: string): boolean;
    setHeaderColor(c: string): void; setBackgroundColor(c: string): void; disableVerticalSwipes(): void;
  };
}
declare var Telegram: TelegramGlobal;
interface Window { Telegram?: TelegramGlobal }
