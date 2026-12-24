// Veri durumu metinleri: önbellekten gösterilen veri ve bağlantı yokken emir kilidi.
export const CACHED_DATA_LABEL = "Son alınan veri gösteriliyor";
export const ORDERS_OFFLINE_NOTE = "Sunucuya ulaşılamıyor; emir verilemez.";

export interface DataStatusInput {
  /** Ekranda gösterilecek veri var mı? */
  hasData: boolean;
  /** Veri `sessionStorage` önbelleğinden geldi ve henüz güncel yanıt alınmadı. */
  fromCache: boolean;
  /** Son istek başarısız oldu (eldeki veri korunuyor). */
  error?: string | null;
  /** Sunucuya ulaşılabiliyor mu? */
  online: boolean;
}

/** Gösterilen veri güncel değilse etiket metni, değilse null. */
export function cachedDataLabel({ hasData, fromCache, error, online }: DataStatusInput): string | null {
  if (!hasData) return null;
  return fromCache || !online || Boolean(error) ? CACHED_DATA_LABEL : null;
}

function two(n: number): string {
  return String(n).padStart(2, "0");
}

/** Etiketin ipucu: verinin alındığı saat (yerel saat, SS:DD). */
export function cachedDataTitle(savedAt: number | null | undefined): string {
  if (!savedAt || !Number.isFinite(savedAt)) return `${CACHED_DATA_LABEL}; güncel veri alınamadı ya da bekleniyor.`;
  const d = new Date(savedAt);
  return `${CACHED_DATA_LABEL}; alınma saati ${two(d.getHours())}:${two(d.getMinutes())}.`;
}

/** Emir/takas/kopyalama düğmeleri yalnızca sunucuya ulaşılabiliyorsa etkin olur. */
export function ordersBlocked(online: boolean): boolean {
  return !online;
}
