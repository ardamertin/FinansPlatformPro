import { CandlestickChart, LayoutGrid, PieChart, Trophy, Wallet, type LucideIcon } from "lucide-react";
import type { ViewId } from "@/lib/viewState";

export const MODULES: { id: ViewId; label: string; hint: string; icon: LucideIcon }[] = [
  { id: "terminal", label: "Canlı Piyasa", hint: "TradingView Terminal", icon: CandlestickChart },
  { id: "radar", label: "Isı Haritası", hint: "AI Fırsat Radarı", icon: LayoutGrid },
  { id: "trade", label: "Alım-Satım", hint: "Çift Kasa Portföyü", icon: Wallet },
  { id: "optimizer", label: "Markowitz", hint: "Akıllı Portföy", icon: PieChart },
  { id: "league", label: "Yatırımcı Ligi", hint: "Portföy Kopyalama", icon: Trophy },
];

/** Terminal görünümü içindeki bölümler (çekmece menüsünden doğrudan kaydırılır). */
export const SECTION_ANCHORS = {
  analysis: "analiz-risk",
  news: "haber-duygusu",
} as const;
