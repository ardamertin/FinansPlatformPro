"use client";

/**
 * Görünüm durumu (aktif modül, seçili sembol, açık panel) URL ile localStorage arasında senkron tutulur.
 * Öncelik URL'dedir (paylaşılan bağlantı / F5); URL boşsa son kayıtlı durum kullanılır.
 * Oturum bilgisi burada tutulmaz: giriş ekranı ve görünüm durumu birbirini ezmez, yönlendirme yapılmaz.
 */

export const VIEW_IDS = ["terminal", "radar", "trade", "optimizer", "league"] as const;
export type ViewId = (typeof VIEW_IDS)[number];
export const PANEL_IDS = ["profile"] as const;
export type PanelId = (typeof PANEL_IDS)[number];

export interface ViewState {
  view: ViewId;
  panel: PanelId | null;
  symbol: string | null;
  name: string | null;
}

const STORAGE_KEY = "fc.view";
const SYMBOL_RE = /^[A-Za-z0-9.=^_-]{1,24}$/;
export const DEFAULT_VIEW: ViewId = "terminal";

const isView = (v: unknown): v is ViewId => typeof v === "string" && (VIEW_IDS as readonly string[]).includes(v);
const isPanel = (v: unknown): v is PanelId => typeof v === "string" && (PANEL_IDS as readonly string[]).includes(v);
const cleanSymbol = (v: unknown) => (typeof v === "string" && SYMBOL_RE.test(v) ? v.toUpperCase() : null);

function readStored(): Partial<ViewState> {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    return raw ? (JSON.parse(raw) as Partial<ViewState>) : {};
  } catch {
    return {};
  }
}

/** URL parametrelerini okur; yalnızca URL'de bulunan alanları döndürür. */
export function readUrlState(): Partial<ViewState> {
  if (typeof window === "undefined") return {};
  const q = new URLSearchParams(window.location.search);
  const out: Partial<ViewState> = {};
  const view = q.get("view");
  if (isView(view)) out.view = view;
  const panel = q.get("panel");
  out.panel = isPanel(panel) ? panel : null;
  const symbol = cleanSymbol(q.get("symbol"));
  if (symbol) out.symbol = symbol;
  return out;
}

export function readViewState(): ViewState {
  if (typeof window === "undefined") return { view: DEFAULT_VIEW, panel: null, symbol: null, name: null };
  const stored = readStored();
  const url = readUrlState();
  const hasUrl = new URLSearchParams(window.location.search).has("view");
  const storedSymbol = cleanSymbol(stored.symbol);
  const symbol = url.symbol ?? storedSymbol;
  return {
    view: url.view ?? (isView(stored.view) ? stored.view : DEFAULT_VIEW),
    panel: hasUrl ? (url.panel ?? null) : isPanel(stored.panel) ? stored.panel : null,
    symbol,
    // Ad yalnızca kayıtlı sembolle eşleşiyorsa kullanılır; aksi hâlde grafik verisinden güncellenir.
    name: symbol && symbol === storedSymbol && typeof stored.name === "string" ? stored.name.slice(0, 80) : null,
  };
}

/** Durumu kaydeder ve URL'yi günceller. Modül değişimi geçmişe eklenir (geri tuşu çalışır), diğerleri yerinde değişir. */
export function writeViewState(state: ViewState) {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
  } catch {}
  const url = new URL(window.location.href);
  const prevView = url.searchParams.get("view");
  url.searchParams.set("view", state.view);
  if (state.symbol) url.searchParams.set("symbol", state.symbol);
  else url.searchParams.delete("symbol");
  if (state.panel) url.searchParams.set("panel", state.panel);
  else url.searchParams.delete("panel");
  if (url.href === window.location.href) return;
  const push = prevView !== null && prevView !== state.view;
  window.history[push ? "pushState" : "replaceState"](window.history.state, "", url.pathname + url.search + url.hash);
}
