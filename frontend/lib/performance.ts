// Portföy ↔ BIST 100 grafiği: boş günlerde çizgi birleştirilmez, bölünür.
import type { PerformancePoint } from "./api";

export type ReturnKey = "portfolio_return_pct" | "benchmark_return_pct";
export interface ReturnPoint {
  time: string;
  value: number;
}

/** Ardışık dolu günleri ayrı parçalara böler; parçalar ayrı çizilince veri olmayan aralık boş kalır. */
export function returnSegments(points: PerformancePoint[], key: ReturnKey): ReturnPoint[][] {
  const segments: ReturnPoint[][] = [];
  let open = false;
  for (const point of points) {
    const value = point[key];
    if (value == null) {
      open = false;
      continue;
    }
    if (!open) segments.push([]);
    open = true;
    segments[segments.length - 1].push({ time: point.time, value });
  }
  return segments;
}

/** Çizgi için en az iki gün gerekir. */
export function hasDrawableLine(points: PerformancePoint[]): boolean {
  return (["portfolio_return_pct", "benchmark_return_pct"] as const).some((key) => points.filter((p) => p[key] != null).length > 1);
}
