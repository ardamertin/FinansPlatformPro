"use client";

import { useCallback, useSyncExternalStore } from "react";
import { defaultAvatarFor, getAvatar, type AvatarDef } from "./avatars";

/** Kullanıcıya özel, yalnızca bu tarayıcıda tutulan profil tercihleri. */
export interface ProfilePrefs {
  avatarId: string | null;
  bio: string;
}

const EMPTY: ProfilePrefs = { avatarId: null, bio: "" };
export const BIO_MAX = 80;

const keyFor = (userId: number) => `fc.profile.${userId}`;
const listeners = new Set<() => void>();
const snapshots = new Map<number, { raw: string | null; value: ProfilePrefs }>();

function read(userId: number): ProfilePrefs {
  let raw: string | null = null;
  try {
    raw = localStorage.getItem(keyFor(userId));
  } catch {}
  const cached = snapshots.get(userId);
  if (cached && cached.raw === raw) return cached.value;
  let value = EMPTY;
  if (raw) {
    try {
      const parsed = JSON.parse(raw) as Partial<ProfilePrefs>;
      value = {
        avatarId: getAvatar(parsed.avatarId) ? parsed.avatarId! : null,
        bio: typeof parsed.bio === "string" ? parsed.bio.slice(0, BIO_MAX) : "",
      };
    } catch {}
  }
  snapshots.set(userId, { raw, value });
  return value;
}

function subscribe(cb: () => void) {
  listeners.add(cb);
  const onStorage = (e: StorageEvent) => e.key?.startsWith("fc.profile.") && cb();
  window.addEventListener("storage", onStorage);
  return () => {
    listeners.delete(cb);
    window.removeEventListener("storage", onStorage);
  };
}

/** Profil tercihleri; aynı sayfadaki tüm bileşenler (üst bar, menü, profil) birlikte güncellenir. */
export function useProfile(userId: number | null | undefined) {
  const prefs = useSyncExternalStore(
    subscribe,
    () => (userId == null ? EMPTY : read(userId)),
    () => EMPTY,
  );
  const update = useCallback(
    (patch: Partial<ProfilePrefs>) => {
      if (userId == null) return;
      const next = { ...read(userId), ...patch };
      try {
        localStorage.setItem(keyFor(userId), JSON.stringify(next));
      } catch {}
      listeners.forEach((l) => l());
    },
    [userId],
  );
  const avatar: AvatarDef | null = userId == null ? null : getAvatar(prefs.avatarId) ?? defaultAvatarFor(userId);
  return { prefs, avatar, update };
}
