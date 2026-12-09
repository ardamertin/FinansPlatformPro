"use client";

import { useRef, type ReactNode } from "react";
import { BrainCircuit, Home, LogOut, Newspaper, UserRound, X } from "lucide-react";
import { useApp } from "./AppContext";
import { AvatarSvg } from "./Avatar";
import { MODULES, SECTION_ANCHORS } from "./navigation";
import { Backdrop, useOverlay } from "./Overlay";
import { useProfile } from "@/lib/profile";
import type { ViewId } from "@/lib/viewState";

export function NavDrawer({ open, active, onClose, onNavigate, onOpenProfile }: {
  open: boolean;
  active: ViewId;
  onClose: () => void;
  onNavigate: (view: ViewId, anchor?: string) => void;
  onOpenProfile: () => void;
}) {
  const { appName, user, logout } = useApp();
  const { avatar, prefs } = useProfile(user?.id);
  const panelRef = useRef<HTMLElement>(null);
  useOverlay(open, onClose, panelRef);
  if (!open) return null;

  const go = (view: ViewId, anchor?: string) => {
    onClose();
    onNavigate(view, anchor);
  };
  const byId = (id: ViewId) => MODULES.find((m) => m.id === id)!;
  const moduleItem = (id: ViewId) => {
    const m = byId(id);
    return <Item key={id} icon={<m.icon className="size-4" />} label={m.label} hint={m.hint} on={active === id} onClick={() => go(id)} />;
  };

  return (
    <Backdrop onClose={onClose}>
      <nav
        ref={panelRef}
        id="ana-menu"
        aria-label="Ana menü"
        role="dialog"
        aria-modal="true"
        className="drawer-in flex h-full w-[min(320px,86vw)] flex-col overflow-y-auto border-r border-gold/20 bg-glass shadow-[24px_0_60px_-20px_rgba(0,0,0,0.9)]"
      >
        <div className="flex items-center justify-between border-b border-line px-4 py-3.5">
          <span className="text-sm font-bold tracking-tight text-gold">{appName}</span>
          <button className="rounded-lg p-1.5 text-slate-400 transition hover:bg-white/5 hover:text-gold" onClick={onClose} aria-label="Menüyü kapat" data-autofocus>
            <X className="size-5" />
          </button>
        </div>

        {user && (
          <button
            className="mx-3 mt-3 flex items-center gap-3 rounded-xl border border-line bg-panel p-3 text-left transition hover:border-gold/50"
            onClick={() => {
              onClose();
              onOpenProfile();
            }}
          >
            {avatar && <AvatarSvg avatar={avatar} size={44} className="shrink-0 rounded-full ring-2 ring-gold/50" />}
            <span className="min-w-0">
              <span className="block truncate text-sm font-semibold text-white">{user.display_name}</span>
              <span className="block truncate text-[11px] text-slate-400">{prefs.bio || `@${user.username}`}</span>
            </span>
          </button>
        )}

        <div className="flex-1 space-y-4 px-3 py-4">
          <Group title="Genel">
            <Item icon={<Home className="size-4" />} label="Ana Sayfa" hint="Terminal görünümü" on={false} onClick={() => go("terminal")} />
          </Group>
          <Group title="Piyasalar">
            {moduleItem("terminal")}
            {moduleItem("radar")}
          </Group>
          <Group title="Portföy ve İşlemler">
            {moduleItem("trade")}
            {moduleItem("optimizer")}
            {moduleItem("league")}
          </Group>
          <Group title="Analiz">
            <Item icon={<BrainCircuit className="size-4" />} label="XAI ve Risk Analizi" hint="Karar, Monte Carlo, VaR" on={false} onClick={() => go("terminal", SECTION_ANCHORS.analysis)} />
            <Item icon={<Newspaper className="size-4" />} label="Haber Duygusu" hint="KAP ve haber analizi" on={false} onClick={() => go("terminal", SECTION_ANCHORS.news)} />
          </Group>
          <Group title="Hesap">
            <Item
              icon={<UserRound className="size-4" />}
              label="Profil ve Avatar"
              hint="24 avatar, 4 kategori"
              on={false}
              onClick={() => {
                onClose();
                onOpenProfile();
              }}
            />
          </Group>
        </div>

        <div className="border-t border-line p-3">
          <button
            className="flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium text-slate-300 transition hover:bg-coral/10 hover:text-red-300"
            onClick={() => {
              onClose();
              logout();
            }}
          >
            <LogOut className="size-4" /> Oturumu kapat
          </button>
        </div>
      </nav>
    </Backdrop>
  );
}

function Group({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div>
      <p className="mb-1.5 px-3 text-[10px] font-semibold uppercase tracking-[0.14em] text-slate-500">{title}</p>
      <div className="space-y-0.5">{children}</div>
    </div>
  );
}

function Item({ icon, label, hint, on, onClick }: { icon: ReactNode; label: string; hint: string; on: boolean; onClick: () => void }) {
  return (
    <button
      onClick={onClick}
      aria-current={on ? "page" : undefined}
      className={`flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left transition ${
        on ? "bg-gold/10 text-white ring-1 ring-gold/40" : "text-slate-300 hover:bg-white/5 hover:text-white"
      }`}
    >
      <span className={on ? "text-gold" : "text-slate-500"}>{icon}</span>
      <span className="min-w-0">
        <span className="block truncate text-sm font-semibold">{label}</span>
        <span className="block truncate text-[11px] text-slate-500">{hint}</span>
      </span>
    </button>
  );
}
