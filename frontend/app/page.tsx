"use client";

import { useCallback, useEffect, useState } from "react";
import { Activity, BrainCircuit, Menu, ShieldAlert } from "lucide-react";
import { useApp } from "@/components/AppContext";
import { AuthGate, AuthSplash } from "@/components/AuthGate";
import { AvatarSvg } from "@/components/Avatar";
import { MarketTicker } from "@/components/MarketTicker";
import { NavDrawer } from "@/components/NavDrawer";
import { MODULES } from "@/components/navigation";
import { ProfileModal } from "@/components/ProfileModal";
import { Sidebar } from "@/components/Sidebar";
import { MarketTerminal } from "@/components/modules/MarketTerminal";
import { HeatmapRadar } from "@/components/modules/HeatmapRadar";
import { TradingDesk } from "@/components/modules/TradingDesk";
import { Optimizer } from "@/components/modules/Optimizer";
import { League } from "@/components/modules/League";
import { useProfile } from "@/lib/profile";
import { readUrlState, readViewState, writeViewState, type PanelId, type ViewId } from "@/lib/viewState";

export default function Home() {
  const { authReady, user } = useApp();
  // Tam üyelik duvarı: oturum yoksa platformun hiçbir bileşeni (ve dolayısıyla korumalı API isteği) yüklenmez.
  if (!authReady) return <AuthSplash />;
  if (!user) return <AuthGate />;
  return <Dashboard />;
}

function Dashboard() {
  const { appName, config, backendOnline, user, selected, selectAsset } = useApp();
  const { avatar } = useProfile(user?.id);
  // Dashboard yalnızca istemcide (oturum doğrulandıktan sonra) çizilir; URL/localStorage burada güvenle okunur.
  const [active, setActive] = useState<ViewId>(() => readViewState().view);
  const [panel, setPanel] = useState<PanelId | null>(() => readViewState().panel);
  const [drawerOpen, setDrawerOpen] = useState(false);

  useEffect(() => {
    writeViewState({ view: active, panel, symbol: selected.symbol, name: selected.name });
  }, [active, panel, selected.symbol, selected.name]);

  // Tarayıcının geri/ileri tuşları: URL'deki durum uygulanır (yazma tarafı aynı URL'yi üretir, döngü oluşmaz).
  useEffect(() => {
    const onPop = () => {
      const url = readUrlState();
      if (url.view) setActive(url.view);
      setPanel(url.panel ?? null);
      if (url.symbol && url.symbol !== selected.symbol) selectAsset({ symbol: url.symbol, name: url.symbol });
    };
    window.addEventListener("popstate", onPop);
    return () => window.removeEventListener("popstate", onPop);
  }, [selected.symbol, selectAsset]);

  const navigate = useCallback((view: ViewId, anchor?: string) => {
    setActive(view);
    window.setTimeout(() => {
      const target = anchor ? document.getElementById(anchor) : null;
      if (target) target.scrollIntoView({ behavior: "smooth", block: "start" });
      else window.scrollTo({ top: 0, behavior: "smooth" });
    }, 60);
  }, []);

  const goHome = () => {
    setDrawerOpen(false);
    setPanel(null);
    navigate("terminal");
  };

  return (
    <div className="flex min-h-screen flex-col">
      <MarketTicker />

      <header className="sticky top-0 z-40 border-b border-gold/15 bg-night/85 backdrop-blur-xl">
        <div className="mx-auto flex max-w-[1680px] items-center justify-between gap-2 px-3 py-2.5 sm:gap-3 sm:px-4 lg:px-6">
          <div className="flex min-w-0 items-center gap-1.5 sm:gap-2.5">
            <button
              className="grid size-10 shrink-0 place-items-center rounded-xl border border-line bg-panel text-slate-300 transition hover:border-gold/60 hover:text-gold active:scale-95 active:bg-gold/10"
              onClick={() => setDrawerOpen(true)}
              aria-label="Ana menüyü aç"
              aria-haspopup="dialog"
              aria-expanded={drawerOpen}
              aria-controls="ana-menu"
              title="Menü"
            >
              <Menu className="size-5" />
            </button>
            <button
              onClick={goHome}
              className="group flex min-w-0 items-center gap-2.5 rounded-xl px-1.5 py-1 text-left transition hover:bg-gold/5 active:scale-[0.98]"
              aria-label={`${appName} ana sayfasına dön`}
              title="Ana terminale dön"
            >
              <span className="grid size-9 shrink-0 place-items-center rounded-xl bg-gradient-to-br from-gold-soft to-gold-deep shadow-[0_0_20px_-6px_rgba(240,185,11,0.55)] transition group-hover:shadow-[0_0_28px_-4px_rgba(240,185,11,0.85)] group-active:from-gold-deep group-active:to-gold">
                <Activity className="size-5 text-night" />
              </span>
              <span className="min-w-0">
                <span className="block truncate text-base font-bold tracking-tight text-white transition group-hover:text-gold sm:text-lg">{appName}</span>
                <span className="hidden truncate text-[11px] text-slate-400 sm:block">Yapay Zekâ Destekli Finans Terminali</span>
              </span>
            </button>
          </div>
          <div className="flex shrink-0 items-center gap-2 text-xs sm:gap-3">
            <span className="hidden items-center gap-1.5 text-slate-400 xl:flex">
              <BrainCircuit className="size-3.5 text-gold" /> XAI · Monte Carlo · Isolation Forest
            </span>
            <span
              className={`flex items-center gap-1.5 rounded-full border px-2.5 py-1 font-medium ${
                backendOnline ? "border-emerald/40 text-emerald-400" : "border-coral/40 text-red-400"
              }`}
              title={backendOnline ? "Canlı bağlantı" : "Sunucuya ulaşılamıyor"}
            >
              <span className={`size-1.5 rounded-full ${backendOnline ? "animate-pulse bg-emerald" : "bg-coral"}`} />
              <span className="hidden sm:inline">{backendOnline ? "Canlı bağlantı" : "Sunucuya ulaşılamıyor"}</span>
            </span>
            {avatar && (
              <button
                onClick={() => setPanel("profile")}
                className="shrink-0 rounded-full ring-2 ring-gold/40 transition hover:ring-gold active:scale-95"
                aria-label="Profilimi aç"
                title={`Profil · ${avatar.name}`}
              >
                <AvatarSvg avatar={avatar} size={36} className="rounded-full" />
              </button>
            )}
          </div>
        </div>
      </header>

      <NavDrawer
        open={drawerOpen}
        active={active}
        onClose={() => setDrawerOpen(false)}
        onNavigate={navigate}
        onOpenProfile={() => setPanel("profile")}
      />
      <ProfileModal open={panel === "profile"} onClose={() => setPanel(null)} />

      <div className="mx-auto grid w-full max-w-[1680px] flex-1 gap-4 px-4 py-4 lg:grid-cols-[320px_minmax(0,1fr)] lg:px-6">
        <Sidebar onOpenProfile={() => setPanel("profile")} />

        <main className="flex min-w-0 flex-col gap-4">
          <nav className="card flex gap-1 overflow-x-auto p-1.5" aria-label="Terminal modülleri">
            {MODULES.map((m, i) => {
              const Icon = m.icon;
              const on = active === m.id;
              return (
                <button
                  key={m.id}
                  onClick={() => setActive(m.id)}
                  aria-current={on ? "page" : undefined}
                  className={`flex min-w-[150px] flex-1 items-center gap-2.5 rounded-xl px-3 py-2 text-left transition ${
                    on ? "bg-gold/10 ring-1 ring-gold/50" : "hover:bg-white/5"
                  }`}
                >
                  <Icon className={`size-4 shrink-0 ${on ? "text-gold" : "text-slate-500"}`} />
                  <span className="min-w-0">
                    <span className={`block truncate text-sm font-semibold ${on ? "text-white" : "text-slate-300"}`}>
                      <span className="mr-1 text-slate-500">{i + 1}.</span>
                      {m.label}
                    </span>
                    <span className="block truncate text-[11px] text-slate-500">{m.hint}</span>
                  </span>
                </button>
              );
            })}
          </nav>

          {active === "terminal" && <MarketTerminal onTrade={() => setActive("trade")} />}
          {active === "radar" && <HeatmapRadar onOpen={() => setActive("terminal")} />}
          {active === "trade" && <TradingDesk />}
          {active === "optimizer" && <Optimizer />}
          {active === "league" && <League />}
        </main>
      </div>

      <footer className="border-t border-line px-4 py-4 text-center text-[11px] leading-relaxed text-slate-500">
        <p className="flex items-center justify-center gap-1.5">
          <ShieldAlert className="size-3.5" />
          {appName} üzerindeki içerikler yapay zekâ modelleri tarafından üretilir ve yatırım tavsiyesi değildir. İşlemler sanal bakiyeyle yapılır.
        </p>
        <p className="mt-1">
          © {new Date().getFullYear()} {appName}
          {config?.app_domain ? ` · ${config.app_domain}` : ""}
          {config?.version ? ` · Sürüm ${config.version}` : ""}
        </p>
      </footer>
    </div>
  );
}
