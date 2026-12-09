"use client";

import { useId } from "react";
import type { AvatarDef } from "@/lib/avatars";

const INK = "#1A1A1A";

function HairBack({ a }: { a: AvatarDef }) {
  if (a.hairStyle === "long")
    return <path d="M18 28 C17 12 47 12 46 28 L48 50 C44 52 41 50 40 47 L24 47 C23 50 20 52 16 50 Z" fill={a.hair} />;
  if (a.hairStyle === "twin")
    return (
      <g fill={a.hair}>
        <path d="M19 26 C10 32 9 46 14 54 C17 48 18 40 22 34 Z" />
        <path d="M45 26 C54 32 55 46 50 54 C47 48 46 40 42 34 Z" />
      </g>
    );
  return null;
}

function HairFront({ a }: { a: AvatarDef }) {
  const cap = <path d="M19 27 C19 12 45 12 45 27 C41 21 36 19 32 19 C27 19 22 21 19 27 Z" fill={a.hair} />;
  switch (a.hairStyle) {
    case "short":
    case "long":
      return cap;
    case "bob":
      return <path d="M18 31 C16 12 48 12 46 31 L46 39 L42 39 L42 25 C38 20 26 20 22 25 L22 39 L18 39 Z" fill={a.hair} />;
    case "spiky":
      return <polygon points="18,29 15,17 22,20 21,9 28,15 32,5 36,15 43,9 42,20 49,17 46,29 41,21 32,18 23,21" fill={a.hair} />;
    case "bun":
      return (
        <g fill={a.hair}>
          <circle cx="32" cy="12" r="5.5" />
          {cap}
        </g>
      );
    case "topknot":
      return (
        <g fill={a.hair}>
          <ellipse cx="32" cy="12" rx="3" ry="4.5" />
          {cap}
        </g>
      );
    case "twin":
      return (
        <g fill={a.hair}>
          {cap}
          <circle cx="19" cy="17" r="4" />
          <circle cx="45" cy="17" r="4" />
        </g>
      );
    default:
      return null;
  }
}

function HeadwearBack({ a }: { a: AvatarDef }) {
  if (a.head === "mane")
    return (
      <g>
        <circle cx="32" cy="30" r="21" fill={a.hair} />
        <circle cx="21" cy="17" r="4" fill={a.skin} />
        <circle cx="43" cy="17" r="4" fill={a.skin} />
      </g>
    );
  if (a.head === "hood") return <path d="M14 44 C12 18 52 18 50 44 Z" fill={a.outfit} />;
  return null;
}

function HeadwearFront({ a }: { a: AvatarDef }) {
  switch (a.head) {
    case "mask":
      return <path d="M18 26 Q32 22 46 26 L45 32 Q39 34 35 31 L29 31 Q25 34 19 32 Z" fill={a.outfit} />;
    case "cowl":
      return (
        <g fill={a.outfit}>
          <path d="M18 30 C17 14 47 14 46 30 L46 34 L42 32 Q32 26 22 32 L18 34 Z" />
          <polygon points="20,20 21,8 27,17" />
          <polygon points="44,20 43,8 37,17" />
        </g>
      );
    case "visor":
      return (
        <g>
          <circle cx="32" cy="29" r="14.5" fill={a.outfit} />
          <path d="M22 25 Q32 21 42 25 L41 37 Q32 42 23 37 Z" fill={a.accent} />
          <rect x="24.5" y="27.5" width="6" height="2" rx="1" fill="#E0F7FF" />
          <rect x="33.5" y="27.5" width="6" height="2" rx="1" fill="#E0F7FF" />
        </g>
      );
    case "tiara":
      return <polygon points="24,19 27,16 29.5,18 32,13 34.5,18 37,16 40,19 32,21" fill={a.accent} stroke="#F0B90B" strokeWidth="0.6" />;
    case "crown":
      return <polygon points="22,17 22,7 27,12 32,5 37,12 42,7 42,17" fill="#F0B90B" stroke="#C99400" strokeWidth="0.8" />;
    case "wings":
      return (
        <g>
          <path d="M19 25 C19 13 45 13 45 25 Z" fill="#94A3B8" />
          <path d="M19 21 L9 13 L12 20 L8 22 L18 25 Z" fill="#E2E8F0" />
          <path d="M45 21 L55 13 L52 20 L56 22 L46 25 Z" fill="#E2E8F0" />
        </g>
      );
    case "tricorn":
      return (
        <g fill="#1C1917">
          <path d="M10 21 Q32 27 54 21 Q48 16 44 17 Q38 6 32 7 Q26 6 20 17 Q16 16 10 21 Z" />
          <path d="M22 20 Q32 23 42 20" stroke={a.accent} strokeWidth="1.2" fill="none" />
        </g>
      );
    case "fedora":
      return (
        <g fill="#292524">
          <ellipse cx="32" cy="20" rx="19" ry="3.5" />
          <path d="M21 20 L23 9 Q32 6 41 9 L43 20 Z" />
          <rect x="22" y="16" width="20" height="2.5" fill={a.accent} />
        </g>
      );
    case "beanie":
      return (
        <g>
          <path d="M18 23 C18 9 46 9 46 23 Z" fill={a.outfit} />
          <rect x="17" y="21" width="30" height="4.5" rx="2" fill={a.accent} />
        </g>
      );
    case "headband":
      return (
        <g>
          <rect x="18" y="19.5" width="28" height="4" rx="1.5" fill={a.outfit === "#EA580C" ? "#1E3A8A" : "#3F3F46"} />
          <rect x="27" y="19" width="10" height="5" rx="1" fill={a.accent} />
        </g>
      );
    case "goggles":
      return (
        <g>
          <rect x="18" y="17.5" width="28" height="3" fill="#1E293B" />
          <circle cx="26" cy="19" r="3.8" fill="#FCD535" stroke="#1E293B" strokeWidth="1.2" />
          <circle cx="38" cy="19" r="3.8" fill="#FCD535" stroke="#1E293B" strokeWidth="1.2" />
        </g>
      );
    case "catEars":
      return (
        <g>
          <polygon points="18,22 17,8 27,16" fill={a.hair} />
          <polygon points="46,22 47,8 37,16" fill={a.hair} />
          <polygon points="19.5,18 19,12 24,16" fill={a.accent} />
          <polygon points="44.5,18 45,12 40,16" fill={a.accent} />
        </g>
      );
    default:
      return null;
  }
}

function Eyes({ a }: { a: AvatarDef }) {
  if (a.eyes === "glow")
    return a.head === "visor" ? null : (
      <g fill="#F8FAFC">
        <ellipse cx="27" cy="28.5" rx="3" ry="1.8" />
        <ellipse cx="37" cy="28.5" rx="3" ry="1.8" />
      </g>
    );
  if (a.eyes === "anime")
    return (
      <g>
        <ellipse cx="27" cy="29" rx="2.3" ry="3.1" fill={INK} />
        <ellipse cx="37" cy="29" rx="2.3" ry="3.1" fill={INK} />
        <circle cx="27.8" cy="27.8" r="0.9" fill="#fff" />
        <circle cx="37.8" cy="27.8" r="0.9" fill="#fff" />
      </g>
    );
  return (
    <g fill={INK}>
      <circle cx="27" cy="29" r="1.6" />
      <circle cx="37" cy="29" r="1.6" />
    </g>
  );
}

function Brows({ a }: { a: AvatarDef }) {
  if (!a.brows || a.head === "visor") return null;
  const d = a.brows === "angry" ? "M23.5 24 L30 25.8 M40.5 24 L34 25.8" : "M24 24.5 Q27 23 30 24.5 M34 24.5 Q37 23 40 24.5";
  return <path d={d} stroke={a.head === "mask" || a.head === "cowl" ? "#0B0E11" : INK} strokeWidth="1.3" strokeLinecap="round" fill="none" />;
}

function Extras({ a }: { a: AvatarDef }) {
  const x = new Set(a.extras ?? []);
  return (
    <g>
      {x.has("beard") && <path d="M20 31 Q21 45 32 45 Q43 45 44 31 Q40 38 32 38 Q24 38 20 31 Z" fill={a.hair} />}
      {x.has("goatee") && <path d="M29 37 Q32 44 35 37 Z" fill={a.hair === "#0F172A" ? "#0F172A" : a.hair} />}
      {x.has("glasses") && (
        <g stroke={INK} strokeWidth="1.1" fill="rgba(255,255,255,0.15)">
          <circle cx="27" cy="29" r="3.6" />
          <circle cx="37" cy="29" r="3.6" />
          <path d="M30.6 29 L33.4 29" />
        </g>
      )}
      {x.has("eyepatch") && (
        <g>
          <path d="M19 24 L45 31" stroke={INK} strokeWidth="1" />
          <ellipse cx="37" cy="29" rx="3.4" ry="3" fill={INK} />
        </g>
      )}
      {x.has("scar") && <path d="M39 31 L42 37" stroke="#9F1239" strokeWidth="1" strokeLinecap="round" />}
      {x.has("earrings") && (
        <g fill="#F0B90B">
          <circle cx="18.6" cy="33" r="1.8" />
          <circle cx="45.4" cy="33" r="1.8" />
        </g>
      )}
      {x.has("streak") && <path d="M37 13 Q41 15 43 22 L41 21 Q39 16 36 15 Z" fill="#E5E7EB" />}
      {x.has("nose") && <path d="M29.5 32 L34.5 32 L32 35 Z" fill="#3F1D0B" />}
    </g>
  );
}

function EmblemMark({ a }: { a: AvatarDef }) {
  const c = a.accent;
  switch (a.emblem) {
    case "star":
      return <polygon points="32,49 33.6,52.6 37.4,52.8 34.4,55.2 35.4,59 32,56.9 28.6,59 29.6,55.2 26.6,52.8 30.4,52.6" fill={c} />;
    case "bolt":
      return <polygon points="33.5,48 28,55 31.5,55 30.5,61 36,53.5 32.5,53.5" fill={c} />;
    case "diamond":
      return <polygon points="32,49 36,54.5 32,60 28,54.5" fill={c} />;
    case "shell":
      return (
        <g fill={c}>
          <path d="M26 57 Q32 46 38 57 Z" />
          <path d="M32 49 L32 57 M29 51 L30 57 M35 51 L34 57" stroke={a.outfit} strokeWidth="0.7" />
        </g>
      );
    case "ring":
      return <circle cx="32" cy="55" r="3.6" fill={a.head === "visor" ? "#E0F7FF" : "none"} stroke={c} strokeWidth="1.8" />;
    case "eye":
      return (
        <g>
          <path d="M26 55 Q32 49 38 55 Q32 61 26 55 Z" fill={c} />
          <circle cx="32" cy="55" r="1.7" fill={a.outfit} />
        </g>
      );
    default:
      return null;
  }
}

/** Avatarı verilen boyutta çizer; `title` erişilebilirlik için avatar adını taşır. */
export function AvatarSvg({ avatar, size = 40, className = "", title }: {
  avatar: AvatarDef;
  size?: number;
  className?: string;
  title?: string;
}) {
  const uid = useId().replace(/:/g, "");
  const a = avatar;
  const hasCape = a.extras?.includes("cape");
  return (
    <svg
      viewBox="0 0 64 64"
      width={size}
      height={size}
      className={className}
      role="img"
      aria-label={title ?? a.name}
    >
      <defs>
        <linearGradient id={`bg${uid}`} x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor={a.bg[0]} />
          <stop offset="100%" stopColor={a.bg[1]} />
        </linearGradient>
        <clipPath id={`clip${uid}`}>
          <circle cx="32" cy="32" r="32" />
        </clipPath>
      </defs>
      <g clipPath={`url(#clip${uid})`}>
        <rect width="64" height="64" fill={`url(#bg${uid})`} />
        {hasCape && <path d="M6 64 L14 44 L50 44 L58 64 Z" fill={a.accent} opacity="0.85" />}
        <HeadwearBack a={a} />
        <HairBack a={a} />
        <path d="M10 64 C12 49 22 44 32 44 C42 44 52 49 54 64 Z" fill={a.outfit} />
        <rect x="28" y="38" width="8" height="7" fill={a.skin} />
        <circle cx="32" cy="29" r="13" fill={a.skin} />
        <HairFront a={a} />
        <HeadwearFront a={a} />
        <Eyes a={a} />
        <Brows a={a} />
        <Extras a={a} />
        {a.head !== "visor" && (
          <path d="M28.5 35.5 Q32 38 35.5 35.5" stroke={a.extras?.includes("beard") ? "#F8FAFC" : INK} strokeWidth="1.2" strokeLinecap="round" fill="none" />
        )}
        <EmblemMark a={a} />
        {a.head === "astronaut" && (
          <g>
            <circle cx="32" cy="29" r="18" fill="rgba(186,230,253,0.14)" stroke="#F8FAFC" strokeWidth="2.2" />
            <path d="M21 20 Q24 15 29 14" stroke="#fff" strokeWidth="1.6" strokeLinecap="round" fill="none" opacity="0.8" />
          </g>
        )}
      </g>
    </svg>
  );
}
