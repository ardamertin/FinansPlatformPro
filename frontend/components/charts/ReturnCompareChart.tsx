"use client";

import { useEffect, useRef, useState } from "react";
import { createChart, LineSeries, LineStyle, type Time } from "lightweight-charts";
import type { PerformancePoint } from "@/lib/api";
import { pct } from "@/lib/format";
import { useThemePalette } from "@/lib/hooks";
import { returnSegments, type ReturnKey } from "@/lib/performance";
import { chartTheme, formatTime, tickFormatter } from "./CandleChart";

/** İki getiri çizgisi (portföy düz, endeks kesikli). Veri olmayan günlerde çizgi kopar. */
export function ReturnCompareChart({ points, benchmarkName }: { points: PerformancePoint[]; benchmarkName: string }) {
  const box = useRef<HTMLDivElement>(null);
  const palette = useThemePalette();
  const last = points.at(-1) ?? null;
  const [hovered, setHovered] = useState<PerformancePoint | null>(null);

  useEffect(() => {
    if (!box.current || !palette) return;
    const p = palette;
    const theme = chartTheme(p);
    const chart = createChart(box.current, {
      ...theme,
      autoSize: true,
      localization: { ...theme.localization, priceFormatter: (v: number) => pct(v, 2, true) },
      timeScale: { borderColor: p.line, tickMarkFormatter: tickFormatter },
      handleScale: false,
      handleScroll: false,
    });
    // Değersiz noktalar: iki serinin de boş olduğu günler zaman ekseninde yerini korur
    chart.addSeries(LineSeries, { priceLineVisible: false, lastValueVisible: false }).setData(points.map((point) => ({ time: point.time as Time })));
    const draw = (key: ReturnKey, color: string, lineStyle: LineStyle) =>
      returnSegments(points, key).map((segment) => {
        const series = chart.addSeries(LineSeries, {
          color, lineWidth: 2, lineStyle, priceLineVisible: false, lastValueVisible: false, pointMarkersVisible: segment.length === 1,
        });
        series.setData(segment.map((s) => ({ time: s.time as Time, value: s.value })));
        return series;
      });
    const benchmark = draw("benchmark_return_pct", p.fg, LineStyle.Dashed);
    const portfolio = draw("portfolio_return_pct", p.chart1, LineStyle.Solid);
    (portfolio[0] ?? benchmark[0])?.createPriceLine({ price: 0, color: p.muted, lineWidth: 1, lineStyle: LineStyle.Dotted, axisLabelVisible: false });
    chart.timeScale().fitContent();

    const byTime = new Map(points.map((point) => [point.time, point]));
    chart.subscribeCrosshairMove((param) => setHovered(param.time != null ? (byTime.get(String(param.time)) ?? null) : null));
    return () => chart.remove();
  }, [points, palette]);

  const shown = hovered ?? last;
  return (
    <div>
      <div className="mb-2 flex flex-wrap items-center gap-x-5 gap-y-1 text-xs">
        <LegendItem label="Portföyüm" value={shown?.portfolio_return_pct} color="var(--t-chart-1)" />
        <LegendItem label={benchmarkName} value={shown?.benchmark_return_pct} color="var(--t-fg)" dashed />
        {shown && <span className="text-slate-400">{formatTime(shown.time as Time, true)}</span>}
      </div>
      <div ref={box} className="h-[260px] w-full" role="img" aria-label={`Portföy getirisi ile ${benchmarkName} getirisinin çizgi grafiği`} />
    </div>
  );
}

function LegendItem({ label, value, color, dashed = false }: { label: string; value: number | null | undefined; color: string; dashed?: boolean }) {
  return (
    <span className="flex items-center gap-1.5 text-slate-300">
      <span aria-hidden="true" className="w-5 border-t-2" style={{ borderColor: color, borderStyle: dashed ? "dashed" : "solid" }} />
      {label}
      <b className="font-mono tabular-nums text-white">{value == null ? "veri yok" : pct(value, 2, true)}</b>
    </span>
  );
}
