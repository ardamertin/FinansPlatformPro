/**
 * Proje içinde çizilen 24 özgün avatar (harici görsel yok, kırık bağlantı riski yok).
 * Her kategori bir türü temsil eden özgün arketiplerden oluşur; belirli bir karakterin kopyası değildir.
 */

export type AvatarCategory = "marvel" | "disney" | "dizi" | "anime";

export const AVATAR_CATEGORIES: { id: AvatarCategory; label: string; hint: string }[] = [
  { id: "marvel", label: "Süper Kahraman", hint: "Süper kahraman arketipleri" },
  { id: "disney", label: "Masal", hint: "Masal ve animasyon arketipleri" },
  { id: "dizi", label: "Dizi", hint: "Dizi karakteri arketipleri" },
  { id: "anime", label: "Anime", hint: "Anime arketipleri" },
];

export type HairStyle = "short" | "long" | "spiky" | "bun" | "topknot" | "bob" | "twin" | "none";
export type Headwear =
  | "mask" | "cowl" | "visor" | "tiara" | "crown" | "wings" | "mane" | "tricorn" | "fedora"
  | "beanie" | "astronaut" | "headband" | "goggles" | "catEars" | "hood" | "none";
export type Extra = "glasses" | "beard" | "goatee" | "eyepatch" | "scar" | "earrings" | "streak" | "cape" | "nose";
export type Emblem = "star" | "bolt" | "diamond" | "shell" | "ring" | "eye" | "none";

export interface AvatarDef {
  id: string;
  name: string;
  category: AvatarCategory;
  bg: [string, string];
  skin: string;
  hair: string;
  hairStyle: HairStyle;
  outfit: string;
  accent: string;
  head: Headwear;
  eyes: "dot" | "anime" | "glow";
  brows?: "angry" | "soft";
  extras?: Extra[];
  emblem: Emblem;
}

const SKIN = { light: "#F5D0B5", tan: "#D9A27A", deep: "#8D5A3B", warm: "#E8B48F" };

export const AVATARS: AvatarDef[] = [
  // ---------------------------------------------------------------- Marvel (6)
  { id: "m-kalkan", name: "Yıldız Kalkan", category: "marvel", bg: ["#1E3A8A", "#0B0E11"], skin: SKIN.light, hair: "#C8A15A", hairStyle: "short", outfit: "#1D4ED8", accent: "#F8FAFC", head: "mask", eyes: "glow", brows: "angry", emblem: "star" },
  { id: "m-zirh", name: "Demir Zırh", category: "marvel", bg: ["#7F1D1D", "#0B0E11"], skin: SKIN.light, hair: "#2B2B2B", hairStyle: "none", outfit: "#B91C1C", accent: "#F0B90B", head: "visor", eyes: "glow", emblem: "ring" },
  { id: "m-yildirim", name: "Yıldırım Savaşçısı", category: "marvel", bg: ["#334155", "#0B0E11"], skin: SKIN.warm, hair: "#E5C06B", hairStyle: "long", outfit: "#475569", accent: "#DC2626", head: "wings", eyes: "dot", brows: "angry", extras: ["beard", "cape"], emblem: "bolt" },
  { id: "m-pence", name: "Gece Pençesi", category: "marvel", bg: ["#3B0764", "#0B0E11"], skin: SKIN.deep, hair: "#111", hairStyle: "none", outfit: "#1F1B2E", accent: "#C084FC", head: "cowl", eyes: "glow", emblem: "diamond" },
  { id: "m-dev", name: "Yeşil Dev", category: "marvel", bg: ["#14532D", "#0B0E11"], skin: "#6BBF59", hair: "#1C1917", hairStyle: "spiky", outfit: "#6D28D9", accent: "#A3E635", head: "none", eyes: "dot", brows: "angry", emblem: "none" },
  { id: "m-buyucu", name: "Mistik Büyücü", category: "marvel", bg: ["#9A3412", "#0B0E11"], skin: SKIN.light, hair: "#3F2A1D", hairStyle: "short", outfit: "#1E3A8A", accent: "#F0B90B", head: "none", eyes: "dot", extras: ["goatee", "streak", "cape"], emblem: "eye" },

  // ---------------------------------------------------------------- Disney (6)
  { id: "d-kar", name: "Kar Prensesi", category: "disney", bg: ["#0EA5E9", "#0B0E11"], skin: SKIN.light, hair: "#F1F5F9", hairStyle: "long", outfit: "#38BDF8", accent: "#E0F2FE", head: "tiara", eyes: "anime", brows: "soft", emblem: "diamond" },
  { id: "d-deniz", name: "Deniz Kızı", category: "disney", bg: ["#0F766E", "#0B0E11"], skin: SKIN.light, hair: "#DC2626", hairStyle: "long", outfit: "#7C3AED", accent: "#5EEAD4", head: "none", eyes: "anime", brows: "soft", emblem: "shell" },
  { id: "d-cin", name: "Lamba Cini", category: "disney", bg: ["#4338CA", "#0B0E11"], skin: "#60A5FA", hair: "#0F172A", hairStyle: "topknot", outfit: "#F0B90B", accent: "#FCD535", head: "none", eyes: "dot", extras: ["earrings", "goatee"], emblem: "none" },
  { id: "d-aslan", name: "Savan Aslanı", category: "disney", bg: ["#B45309", "#0B0E11"], skin: "#E9A23B", hair: "#7C2D12", hairStyle: "none", outfit: "#C2410C", accent: "#FDE68A", head: "mane", eyes: "dot", extras: ["nose"], emblem: "none" },
  { id: "d-peri", name: "Orman Perisi", category: "disney", bg: ["#15803D", "#0B0E11"], skin: SKIN.warm, hair: "#FACC15", hairStyle: "bun", outfit: "#22C55E", accent: "#BBF7D0", head: "none", eyes: "anime", brows: "soft", emblem: "star" },
  { id: "d-korsan", name: "Masal Korsanı", category: "disney", bg: ["#78350F", "#0B0E11"], skin: SKIN.tan, hair: "#292524", hairStyle: "long", outfit: "#7F1D1D", accent: "#F0B90B", head: "tricorn", eyes: "dot", extras: ["eyepatch", "beard"], emblem: "none" },

  // ---------------------------------------------------------------- Dizi (6)
  { id: "s-dedektif", name: "Dedektif", category: "dizi", bg: ["#44403C", "#0B0E11"], skin: SKIN.light, hair: "#3F2A1D", hairStyle: "short", outfit: "#57534E", accent: "#D6D3D1", head: "fedora", eyes: "dot", extras: ["scar"], emblem: "none" },
  { id: "s-kimyager", name: "Kimyager", category: "dizi", bg: ["#3F6212", "#0B0E11"], skin: SKIN.light, hair: "#57534E", hairStyle: "none", outfit: "#A3A3A3", accent: "#FACC15", head: "none", eyes: "dot", extras: ["glasses", "goatee"], emblem: "diamond" },
  { id: "s-varis", name: "Taht Vârisi", category: "dizi", bg: ["#581C87", "#0B0E11"], skin: SKIN.light, hair: "#E2E8F0", hairStyle: "long", outfit: "#1E1B4B", accent: "#F0B90B", head: "crown", eyes: "dot", brows: "soft", emblem: "none" },
  { id: "s-kacak", name: "Kaçak Dâhi", category: "dizi", bg: ["#991B1B", "#0B0E11"], skin: SKIN.tan, hair: "#1C1917", hairStyle: "short", outfit: "#DC2626", accent: "#0B0E11", head: "beanie", eyes: "dot", extras: ["glasses", "beard"], emblem: "none" },
  { id: "s-hayatta", name: "Hayatta Kalan", category: "dizi", bg: ["#3F3F46", "#0B0E11"], skin: SKIN.warm, hair: "#3F2A1D", hairStyle: "short", outfit: "#4D7C0F", accent: "#A16207", head: "headband", eyes: "dot", brows: "angry", extras: ["beard", "scar"], emblem: "none" },
  { id: "s-kasif", name: "Uzay Kâşifi", category: "dizi", bg: ["#1E1B4B", "#0B0E11"], skin: SKIN.deep, hair: "#111", hairStyle: "short", outfit: "#E2E8F0", accent: "#F97316", head: "astronaut", eyes: "dot", emblem: "ring" },

  // ---------------------------------------------------------------- Anime (6)
  { id: "a-ninja", name: "Gölge Ninja", category: "anime", bg: ["#C2410C", "#0B0E11"], skin: SKIN.warm, hair: "#1E293B", hairStyle: "spiky", outfit: "#EA580C", accent: "#94A3B8", head: "headband", eyes: "anime", brows: "angry", emblem: "none" },
  { id: "a-ronin", name: "Ronin Samuray", category: "anime", bg: ["#7F1D1D", "#0B0E11"], skin: SKIN.light, hair: "#991B1B", hairStyle: "topknot", outfit: "#1E293B", accent: "#F8FAFC", head: "none", eyes: "anime", brows: "angry", extras: ["scar"], emblem: "none" },
  { id: "a-sihirli", name: "Sihirli Kız", category: "anime", bg: ["#BE185D", "#0B0E11"], skin: SKIN.light, hair: "#F472B6", hairStyle: "twin", outfit: "#F8FAFC", accent: "#F0B90B", head: "tiara", eyes: "anime", brows: "soft", emblem: "star" },
  { id: "a-mecha", name: "Mecha Pilotu", category: "anime", bg: ["#1D4ED8", "#0B0E11"], skin: SKIN.light, hair: "#38BDF8", hairStyle: "bob", outfit: "#F8FAFC", accent: "#DC2626", head: "goggles", eyes: "anime", emblem: "bolt" },
  { id: "a-enerji", name: "Enerji Savaşçısı", category: "anime", bg: ["#A16207", "#0B0E11"], skin: SKIN.warm, hair: "#FCD535", hairStyle: "spiky", outfit: "#EA580C", accent: "#1D4ED8", head: "none", eyes: "anime", brows: "angry", emblem: "ring" },
  { id: "a-kedi", name: "Kedi Kulaklı", category: "anime", bg: ["#6D28D9", "#0B0E11"], skin: SKIN.light, hair: "#C4B5FD", hairStyle: "bob", outfit: "#1E1B4B", accent: "#F9A8D4", head: "catEars", eyes: "anime", brows: "soft", emblem: "none" },
];

const BY_ID = new Map(AVATARS.map((a) => [a.id, a]));

export function getAvatar(id: string | null | undefined): AvatarDef | undefined {
  return id ? BY_ID.get(id) : undefined;
}

/** Avatar seçilmemiş kullanıcıya kimliğinden türetilen sabit bir varsayılan atanır. */
export function defaultAvatarFor(userId: number): AvatarDef {
  return AVATARS[Math.abs(userId) % AVATARS.length];
}
