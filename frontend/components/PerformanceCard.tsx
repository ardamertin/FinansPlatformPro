"use client";

import { LineChart } from "lucide-react";
import { useApp } from "./AppContext";
import { CachedDataTag } from "./CachedDataTag";
import { ReturnCompareChart } from "./charts/ReturnCompareChart";
import { Card, Empty, ErrorNote, Loading } from "./ui";
import type { Performance } from "@/lib/api";
import { useFetch, useReloadOnChange } from "@/lib/hooks";
import { hasDrawableLine } from "@/lib/performance";

/** Oturum sahibinin portföy getirisi ile BIST 100, hesap açılışından bu yana. */
export function PerformanceCard() {
  const { user, portfolioVersion } = useApp();
  const perf = useFetch<Performance>(user ? `/api/v1/users/${user.id}/performance` : null);
  useReloadOnChange(portfolioVersion, perf.reload);
  const data = perf.data;
  return (
    <Card title="Portföyüm ve BIST 100" icon={<LineChart className="size-4 text-electric" />} badge={<CachedDataTag state={perf} />}>
      {perf.loading ? (
        <Loading text="Getiri geçmişi yükleniyor…" />
      ) : !data ? (
        perf.error && <ErrorNote text={perf.error} onRetry={perf.reload} />
      ) : (
        <>
          <p className="mb-3 text-xs text-slate-400">Başlangıçtan bu yana yüzde getiri</p>
          {hasDrawableLine(data.points) ? (
            <ReturnCompareChart points={data.points} benchmarkName={data.benchmark.name} />
          ) : (
            <Empty text={data.message ?? "Grafik için en az iki günlük kapanış gerekir; henüz yeterli veri yok."} />
          )}
          {data.gaps.length > 0 && (
            <div className="mt-3 rounded-xl border border-amber-400/40 bg-amber-400/10 px-3 py-2 text-xs text-amber-200">
              <p className="font-semibold">Veri olmayan günler boş bırakıldı</p>
              <ul className="mt-1 max-h-32 space-y-0.5 overflow-y-auto">
                {data.gaps.map((gap) => (
                  <li key={`${gap.series}-${gap.start}`}>{gap.message}</li>
                ))}
              </ul>
            </div>
          )}
          <p className="mt-3 border-t border-line pt-2 text-[11px] leading-relaxed text-slate-400">{data.note}</p>
        </>
      )}
    </Card>
  );
}
