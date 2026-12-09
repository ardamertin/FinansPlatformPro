"use client";

import { useRef, useState } from "react";
import { Check, UserRound, X } from "lucide-react";
import { useApp } from "./AppContext";
import { AvatarSvg } from "./Avatar";
import { Backdrop, useOverlay } from "./Overlay";
import { AVATAR_CATEGORIES, AVATARS, type AvatarCategory } from "@/lib/avatars";
import { BIO_MAX, useProfile } from "@/lib/profile";

type Filter = AvatarCategory | "all";

export function ProfileModal({ open, onClose }: { open: boolean; onClose: () => void }) {
  const { user, notify } = useApp();
  const { avatar, prefs, update } = useProfile(user?.id);
  const [filter, setFilter] = useState<Filter>("all");
  const [bio, setBio] = useState<string | null>(null);
  const panelRef = useRef<HTMLDivElement>(null);
  useOverlay(open, onClose, panelRef);
  if (!open || !user || !avatar) return null;

  const visible = filter === "all" ? AVATARS : AVATARS.filter((a) => a.category === filter);
  const bioValue = bio ?? prefs.bio;
  const bioDirty = bio !== null && bio.trim() !== prefs.bio;
  const tabs: { id: Filter; label: string; count: number }[] = [
    { id: "all", label: "Tümü", count: AVATARS.length },
    ...AVATAR_CATEGORIES.map((c) => ({ id: c.id, label: c.label, count: AVATARS.filter((a) => a.category === c.id).length })),
  ];

  return (
    <Backdrop onClose={onClose} className="grid place-items-center overflow-y-auto p-3 sm:p-6">
      <div
        ref={panelRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby="profil-baslik"
        className="pop-in my-auto flex max-h-[calc(100dvh-1.5rem)] w-full max-w-2xl flex-col overflow-hidden rounded-2xl border border-gold/25 bg-glass shadow-[0_30px_80px_-20px_rgba(0,0,0,0.95)]"
      >
        <div className="flex items-center justify-between border-b border-line px-4 py-3 sm:px-5">
          <h2 id="profil-baslik" className="card-title">
            <UserRound className="size-4 text-gold" /> Profilim
          </h2>
          <button className="rounded-lg p-1.5 text-slate-400 transition hover:bg-white/5 hover:text-gold" onClick={onClose} aria-label="Profili kapat" data-autofocus>
            <X className="size-5" />
          </button>
        </div>

        <div className="overflow-y-auto px-4 py-4 sm:px-5">
          <div className="flex flex-col items-center gap-4 rounded-xl border border-line bg-panel p-4 sm:flex-row sm:items-start">
            <AvatarSvg avatar={avatar} size={88} className="shrink-0 rounded-full ring-2 ring-gold shadow-[0_0_30px_-6px_rgba(240,185,11,0.6)]" />
            <div className="w-full min-w-0 flex-1 text-center sm:text-left">
              <p className="truncate text-lg font-bold text-white">{user.display_name}</p>
              <p className="truncate text-xs text-slate-400">
                @{user.username} · Yatırımcı No. {user.id}
              </p>
              <p className="mt-1 text-xs text-gold">
                Seçili avatar: {avatar.name} · {AVATAR_CATEGORIES.find((c) => c.id === avatar.category)?.label}
              </p>
              <form
                className="mt-3 flex gap-2"
                onSubmit={(e) => {
                  e.preventDefault();
                  update({ bio: bioValue.trim().slice(0, BIO_MAX) });
                  setBio(null);
                  notify("Profil notunuz kaydedildi.", "success");
                }}
              >
                <input
                  className="input"
                  maxLength={BIO_MAX}
                  placeholder="Kısa profil notu (ör. Uzun vadeli yatırımcı)"
                  aria-label="Kısa profil notu"
                  value={bioValue}
                  onChange={(e) => setBio(e.target.value)}
                />
                <button className="btn-primary shrink-0" disabled={!bioDirty}>
                  Kaydet
                </button>
              </form>
            </div>
          </div>

          <div className="mt-4 flex gap-1 overflow-x-auto rounded-xl border border-line bg-night/60 p-1" role="tablist" aria-label="Avatar kategorileri">
            {tabs.map((t) => (
              <button
                key={t.id}
                role="tab"
                aria-selected={filter === t.id}
                onClick={() => setFilter(t.id)}
                className={`flex shrink-0 flex-1 items-center justify-center gap-1.5 whitespace-nowrap rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                  filter === t.id ? "bg-gold text-night" : "text-slate-400 hover:bg-white/5 hover:text-white"
                }`}
              >
                {t.label}
                <span className={`rounded px-1 text-[10px] ${filter === t.id ? "bg-night/15" : "bg-white/5 text-slate-500"}`}>{t.count}</span>
              </button>
            ))}
          </div>

          <div className="mt-3 grid grid-cols-3 gap-2 sm:grid-cols-4 md:grid-cols-6" role="radiogroup" aria-label="Avatar seçimi">
            {visible.map((a) => {
              const on = a.id === avatar.id;
              return (
                <button
                  key={a.id}
                  role="radio"
                  aria-checked={on}
                  title={a.name}
                  onClick={() => {
                    if (on) return;
                    update({ avatarId: a.id });
                    notify(`Avatarınız “${a.name}” olarak güncellendi.`, "success");
                  }}
                  className={`group relative flex flex-col items-center gap-1.5 rounded-xl border p-2 transition ${
                    on ? "border-gold bg-gold/10" : "border-line bg-panel hover:border-gold/50 hover:bg-gold/5"
                  }`}
                >
                  <AvatarSvg avatar={a} size={56} className="rounded-full transition group-hover:scale-105" />
                  <span className={`w-full truncate text-center text-[11px] font-medium ${on ? "text-gold" : "text-slate-300"}`}>{a.name}</span>
                  {on && (
                    <span className="absolute right-1.5 top-1.5 grid size-4 place-items-center rounded-full bg-gold text-night">
                      <Check className="size-3" strokeWidth={3} />
                    </span>
                  )}
                </button>
              );
            })}
          </div>
          <p className="mt-3 text-center text-[11px] text-slate-500">
            Avatarlar platforma özgü çizimlerdir. Seçiminiz bu tarayıcıda saklanır ve sayfa yenilendiğinde korunur.
          </p>
        </div>
      </div>
    </Backdrop>
  );
}
