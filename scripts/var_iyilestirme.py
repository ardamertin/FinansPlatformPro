"""Monte Carlo VaR iyileştirme araştırması (komut satırı; ürüne uç nokta eklemez, modeli değiştirmez).

PROTOKOL — hiçbir aday ölçülmeden önce sabitlendi:
- Veri: `toplu_backtest.ASSET_GROUPS` varlıkları, 10 yıllık günlük kapanış, tek seferlik anlık görüntü (son gün `DATA_END`).
- Kilitli test: her varlığın son 2 yılı (`var_dogruluk.py` ile aynı günler). Geliştirme: ondan öncesi. Geliştirme
  aşamasında veri, en erken kilitli başlangıçtan önce kesilir; ufku kilitli döneme taşan pencere oluşamaz.
- Adaylar (hepsi yalnızca son 2 yıllık pencereyi görür, ürünün senaryo sayısı ve tohumuyla simüle edilir):
  EWMA oynaklık (λ=0,94 / 0,97; ürünün t(5) şokları), filtrelenmiş tarihsel simülasyon (λ=0,94 / 0,97), pencereye en çok
  olabilirlikle uydurulan Student-t. Her biri iki sürüklenmeyle: ürününki ve sıfır. Toplam 10 aday.
- Seçim (yalnızca geliştirme): %95 kantil kaybı mevcut modelden kötü olan aday elenir; kalanlardan Kupiec LR(%95) +
  Kupiec LR(%99) toplamı en küçük olan seçilir. Fark 1'den azsa %95 kantil kaybı küçük olan yeğlenir.
- Kilitli test yalnızca seçilen adayla, bir kez çalışır (sonuç dosyası varsa betik durur).
- "İyileşme" ancak üçü birden sağlanırsa: %95 ihlal oranının %5'ten sapması mevcut modele göre en az 1 yüzde puan
  küçülür; %99 sapması büyümez; %95 kantil kaybı büyümez. Sağlanmazsa ürün değişmez, yeniden ayar yapılmaz.

Kantil (pinball) kaybı: VaR'ı gereksiz büyütmeyi de cezalandırır; pencerenin 2 yıllık oynaklığı × √ufuk ile ölçeklenir.

Kullanım (proje kökünden, sırayla):
    python -m scripts.var_iyilestirme veri         # anlık görüntü + mevcut durum (kilitli dönem çıktısı gösterilmez)
    python -m scripts.var_iyilestirme gelistirme   # mevcut durum + 10 aday, seçim
    python -m scripts.var_iyilestirme kilitli      # seçilen aday, tek sefer
    python -m scripts.var_iyilestirme karne        # ürüne uygulandıktan sonra: aynı görüntüyle var_dogruluk özeti
Çıktı: reports/var_iyilestirme/ (karne: reports/). Sonuçlar: docs/VAR_IYILESTIRME.md.
Ölçümler 28.12.2026'da `forecast` değişmeden yapıldı; değişiklikten sonra "model" satırı yeni yöntemi gösterir.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from datetime import date
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

from scripts import var_dogruluk as vd

from backend.core.config import settings
from backend.services import ai_engine

OUT = vd.ROOT / "reports" / "var_iyilestirme"
DATA_END = "2026-12-27"  # ölçüm günü 28.12.2026; o günün bitmemiş mumu alınmaz
DEV_PERIOD = "10y"
MIN_IMPROVEMENT_PP = 1.0
TIE_LR = 1.0
BOOTSTRAP_N = 2000
MAX_WORKERS = max(1, min(6, (os.cpu_count() or 2) // 2))

CANDIDATES: dict[str, dict] = {
    f"{kind}{suffix}_{drift}": {"kind": kind, "drift": drift, **params}
    for kind, suffix, params in (
        ("ewma", "94", {"lam": 0.94}), ("ewma", "97", {"lam": 0.97}),
        ("fhs", "94", {"lam": 0.94}), ("fhs", "97", {"lam": 0.97}),
        ("student_t", "", {}),
    )
    for drift in ("urun", "sifir")
}


# --------------------------------------------------------------------------- adaylar (saf)
def ewma_variances(returns: np.ndarray, lam: float, seed_days: int = vd.EWMA_SEED_DAYS) -> np.ndarray:
    """`seed_days`. günden başlayarak bir sonraki güne ait varyans tahminleri; son eleman yarının tahminidir."""
    out = [float(np.mean(returns[:seed_days] ** 2))]
    for x in returns[seed_days:]:
        out.append(lam * out[-1] + (1 - lam) * x * x)
    return np.array(out)


def fit_student_t(returns: np.ndarray) -> tuple[float, float]:
    return _fit_student_t(np.asarray(returns, float).tobytes())


@lru_cache(maxsize=4)
def _fit_student_t(raw: bytes) -> tuple[float, float]:
    """(serbestlik derecesi, ölçek); derece varyansın sonlu kalması için [2,5; 30] aralığında tutulur."""
    from scipy.stats import t as student_t

    returns = np.frombuffer(raw)
    df, _, scale = student_t.fit(returns)
    clipped = float(np.clip(df, 2.5, 30.0))
    if clipped != df:
        _, _, scale = student_t.fit(returns, f0=clipped)
    return clipped, float(scale)


def simulate_terminal(returns: np.ndarray, spec: dict, drift: float, horizon: int, simulations: int, seed: int) -> np.ndarray:
    """Ufuk sonu basit getirileri."""
    rng = np.random.default_rng(seed)
    size = (simulations, horizon)
    if spec["kind"] == "student_t":
        df, scale = fit_student_t(returns)
        steps = scale * rng.standard_t(df, size=size)
    elif spec["kind"] == "ewma":
        sigma = math.sqrt(ewma_variances(returns, spec["lam"])[-1])
        steps = sigma * rng.standard_t(5, size=size) / math.sqrt(5 / 3)
    elif spec["kind"] == "fhs":
        lam = spec["lam"]
        variances = ewma_variances(returns, lam)
        z = returns[vd.EWMA_SEED_DAYS:] / np.sqrt(np.maximum(variances[:-1], 1e-12))
        draws = rng.choice(z - z.mean(), size=size)
        steps = np.empty(size)
        var = np.full(simulations, variances[-1])
        for i in range(horizon):
            steps[:, i] = np.sqrt(var) * draws[:, i]
            var = lam * var + (1 - lam) * steps[:, i] ** 2
    else:
        raise ValueError(f"Bilinmeyen yöntem: {spec['kind']}")
    return np.exp(drift * horizon + steps.sum(axis=1)) - 1


def candidate_var(window: pd.DataFrame, name: str, product_drift: float, horizon: int, simulations: int,
                  seed: int = vd.MODEL_SEED) -> dict[int, float]:
    spec = CANDIDATES[name]
    returns = np.diff(np.log(window["Close"].astype(float).to_numpy()))
    drift = product_drift if spec["drift"] == "urun" else 0.0
    terminal = simulate_terminal(returns, spec, drift, horizon, simulations, seed)
    return {lvl: max(0.0, -float(np.percentile(terminal, 100 - lvl))) for lvl in vd.LEVELS}


def add_candidates(df: pd.DataFrame, records: pd.DataFrame, names: list[str], horizon: int, simulations: int) -> pd.DataFrame:
    """`vd.walk_forward` kayıtlarına, aynı günlerde ve yalnızca o güne kadarki veriyle aday VaR'larını ekler."""
    out = records.copy()
    for i, now in out["date"].items():
        window = df[(df.index <= now) & (df.index > now - pd.DateOffset(years=vd.FORECAST_WINDOW_YEARS))]
        drift = float(ai_engine.forecast(window, horizon=horizon, simulations=1, seed=vd.MODEL_SEED)["daily_drift"])
        returns = np.diff(np.log(window["Close"].astype(float).to_numpy()))
        out.loc[i, "scale"] = float(returns.std(ddof=1)) * math.sqrt(horizon)
        for name in names:
            for lvl, value in candidate_var(window, name, drift, horizon, simulations).items():
                out.loc[i, f"{name}_{lvl}"] = value
    return out


# --------------------------------------------------------------------------- ölçüt (saf)
def quantile_loss(records: pd.DataFrame, method: str, level: int) -> np.ndarray:
    p = 1 - level / 100
    gap = records["ret"] + records[f"{method}_{level}"]  # getiri − (−VaR)
    return (np.where(gap < 0, (p - 1) * gap, p * gap) / records["scale"]).to_numpy(float)


def score(per_asset: dict[str, pd.DataFrame], method: str) -> dict:
    pooled = pd.concat(per_asset.values(), ignore_index=True)
    out: dict = {"levels": {}}
    total = 0.0
    for lvl in vd.LEVELS:
        ev = vd.evaluate(per_asset, method, lvl)
        lr = vd.kupiec_pof(ev["violations"], ev["observations"], 1 - lvl / 100)[0]
        total += lr
        out["levels"][str(lvl)] = {**ev, "kupiec_lr": round(lr, 4),
                                   "quantile_loss": round(float(quantile_loss(pooled, method, lvl).mean()), 6)}
    out["score"] = round(total, 4)
    return out


def select(scores: dict[str, dict], reference: str = "model") -> str | None:
    limit = scores[reference]["levels"]["95"]["quantile_loss"]
    eligible = [n for n in CANDIDATES if n in scores and scores[n]["levels"]["95"]["quantile_loss"] <= limit]
    if not eligible:
        return None
    best = min(scores[n]["score"] for n in eligible)
    return min((n for n in eligible if scores[n]["score"] < best + TIE_LR),
               key=lambda n: scores[n]["levels"]["95"]["quantile_loss"])


def improvement(current: dict, chosen: dict) -> dict:
    def gap(s: dict, lvl: str) -> float:
        n = s["levels"][lvl]
        return abs(100 * n["violations"] / n["observations"] - n["expected_violation_pct"])

    checks = {
        "sapma_95_en_az_1_puan_kuculdu": gap(current, "95") - gap(chosen, "95") >= MIN_IMPROVEMENT_PP,
        "sapma_99_buyumedi": gap(chosen, "99") <= gap(current, "99"),
        "kantil_kaybi_95_buyumedi": chosen["levels"]["95"]["quantile_loss"] <= current["levels"]["95"]["quantile_loss"],
    }
    return {"checks": checks, "improved": all(checks.values())}


def month_bootstrap(per_asset: dict[str, pd.DataFrame], method: str, seed: int = 0) -> dict:
    """Aday − mevcut model farkları için %95 aralık; ortak şoklar nedeniyle takvim ayları birlikte örneklenir (bilgi amaçlı)."""
    pooled = pd.concat(per_asset.values(), ignore_index=True)
    diffs = pd.DataFrame({"month": pd.to_datetime(pooled["date"]).dt.to_period("M"), "n": 1})
    for name in ("model", method):
        sign = 1 if name == method else -1
        hit = 100.0 * (pooled["ret"] < -pooled[f"{name}_95"])
        diffs["violation"] = diffs.get("violation", 0) + sign * hit
        diffs["loss"] = diffs.get("loss", 0) + sign * quantile_loss(pooled, name, 95)
    blocks = diffs.groupby("month")[["n", "violation", "loss"]].sum().to_numpy(float)
    rng = np.random.default_rng(seed)
    sums = np.array([blocks[rng.integers(0, len(blocks), len(blocks))].sum(axis=0) for _ in range(BOOTSTRAP_N)])
    out = {"months": len(blocks)}
    for col, key in ((1, "violation_diff_pp"), (2, "quantile_loss_diff")):
        means = sums[:, col] / sums[:, 0]
        out[key] = {"mean": round(float(blocks[:, col].sum() / blocks[:, 0].sum()), 5),
                    "ci_low": round(float(np.percentile(means, 2.5)), 5), "ci_high": round(float(np.percentile(means, 97.5)), 5)}
    return out


# --------------------------------------------------------------------------- aşamalar
def lock_start(df: pd.DataFrame) -> int:
    """`var_dogruluk.collect` ile aynı başlangıç satırı."""
    return int(df.index.searchsorted(df.index[-1] - pd.DateOffset(years=vd.EVAL_YEARS), side="right"))


def development_frames(frames: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    cutoff = min(df.index[lock_start(df)] for df in frames.values())
    return {s: df[df.index < cutoff] for s, df in frames.items()}


def _evaluate_one(df: pd.DataFrame, start: int, names: list[str], simulations: int) -> pd.DataFrame:
    records = vd.walk_forward(df, start, vd.HORIZON_DAYS, simulations)
    return add_candidates(df, records, names, vd.HORIZON_DAYS, simulations) if len(records) else records


def evaluate_frames(frames: dict[str, pd.DataFrame], start_of, names: list[str], simulations: int,
                    workers: int = 1) -> dict[str, pd.DataFrame]:
    """Varlıklar bağımsızdır; `workers` > 1 yalnızca süreyi kısaltır, sonucu değiştirmez."""
    jobs = [(df, start_of(df), names, simulations) for df in frames.values()]
    if workers > 1:
        with ProcessPoolExecutor(workers) as pool:
            results = list(pool.map(_evaluate_one, *zip(*jobs)))
    else:
        results = [_evaluate_one(*job) for job in jobs]
    return {s: r for s, r in zip(frames, results) if len(r)}


def development_start(df: pd.DataFrame) -> int:
    """İlk değerlendirme günü: üründeki 2 yıllık pencere dolduğunda."""
    return int(df.index.searchsorted(df.index[0] + pd.DateOffset(years=vd.FORECAST_WINDOW_YEARS), side="right"))


def report(per_asset: dict[str, pd.DataFrame], methods: list[str], groups: dict[str, str]) -> dict:
    dates = pd.concat([d[["date", "end"]] for d in per_asset.values()])
    by_group = {g: {m: score({s: d for s, d in per_asset.items() if groups[s] == g}, m) for m in methods}
                for g in dict.fromkeys(groups[s] for s in per_asset)}
    return {"start": vd._iso(dates["date"].min()), "end": vd._iso(dates["end"].max()), "assets": len(per_asset),
            "scores": {m: score(per_asset, m) for m in methods}, "by_group": by_group}


def print_scores(rep: dict) -> None:
    print(f"{rep['start']} → {rep['end']}, {rep['assets']} varlık")
    print(f"{'yöntem':<18}{'n':>6}{'ihlal95':>9}{'p95':>8}{'ihlal99':>9}{'p99':>8}{'VaR95':>8}{'kayıp95':>10}{'skor':>9}")
    for name, s in rep["scores"].items():
        a, b = s["levels"]["95"], s["levels"]["99"]
        print(f"{name:<18}{a['observations']:>6}{a['observed_violation_pct']:>9.2f}{a['kupiec_p']:>8.4f}"
              f"{b['observed_violation_pct']:>9.2f}{b['kupiec_p']:>8.4f}{a['mean_var_pct']:>8.2f}{a['quantile_loss']:>10.5f}{s['score']:>9.2f}")


def _write(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _load(out: Path) -> tuple[dict[str, pd.DataFrame], dict[str, str]]:
    meta = json.loads((out / "veri.json").read_text(encoding="utf-8"))
    raw = pd.read_csv(out / "kapanislar.csv", parse_dates=["Date"])
    frames = {s: g.set_index("Date")[["Close"]] for s, g in raw.groupby("symbol", sort=False)}
    return frames, meta["groups"]


def phase_data(out: Path) -> None:
    if (out / "veri.json").exists():
        raise SystemExit("Anlık görüntü zaten var; ölçüm aynı veriyle sürmeli.")
    from backend.services import market_data

    frames, groups, skipped = {}, {}, []

    def fetch(symbol: str):
        try:
            return market_data.get_history(symbol, DEV_PERIOD, "1d").sort_index()
        except Exception as exc:
            return exc

    todo = [(vd.REPORT_GROUPS[g], s) for g, symbols in vd.ASSET_GROUPS.items() for s in symbols]
    with ThreadPoolExecutor(4) as pool:
        fetched = list(pool.map(fetch, [s for _, s in todo]))
    for (group, symbol), df in zip(todo, fetched):
        if isinstance(df, Exception):
            skipped.append([symbol, str(df)])
            continue
        frames[symbol] = df.loc[df.index < pd.Timestamp(DATA_END) + pd.Timedelta(days=1), ["Close"]]
        groups[symbol] = group
    pd.concat([d.rename_axis("Date").reset_index().assign(symbol=s) for s, d in frames.items()]).to_csv(
        out / "kapanislar.csv", index=False)
    _write(out / "veri.json", {"generated_at": date.today().isoformat(), "groups": groups, "skipped": skipped})
    for s, d in frames.items():
        r = d["Close"].pct_change()
        dev = r[r.index < d.index[lock_start(d)]]
        print(f"{s:<10}{len(d):>6} {vd._iso(d.index[0])} → {vd._iso(d.index[-1])}  geliştirmede en büyük günlük hareket "
              f"{dev.min() * 100:7.1f}% / {dev.max() * 100:6.1f}%")
    print("Atlanan:", skipped or "yok")
    # Mevcut durum: var_dogruluk.py'nin kendi akışı, aynı anlık görüntüyle. Kilitli dönemi ölçtüğü için sonucu yazdırılmaz.
    _write(out / "mevcut_durum_kilitli_donem.json", product_summary(out))
    print("Mevcut durum kaydedildi: mevcut_durum_kilitli_donem.json (yöntem seçilene kadar açılmaz)")


def product_summary(out: Path) -> dict:
    """`var_dogruluk.py`nin kendi ölçümü, indirme yerine anlık görüntüyle."""
    frames, _ = _load(out)
    simulations = settings.monte_carlo_simulations
    per_asset, groups, skipped, unfinished = vd.collect(frames.__getitem__, simulations=simulations)
    skipped = [(s, "veri alınamadı" if s not in frames else r) for s, r in skipped]
    return vd.summary_json(per_asset, groups, skipped, date.today().isoformat(), vd.HORIZON_DAYS, simulations, unfinished)


def phase_scorecard(out: Path) -> None:
    summary = product_summary(out)
    locked = json.loads((out / "kilitli.json").read_text(encoding="utf-8"))
    for lvl, methods in summary["overall"].items():
        measured = locked["scores"][locked["selected"]]["levels"][lvl]
        if methods["model"]["violations"] != measured["violations"]:
            raise SystemExit(f"%{lvl}: üründeki yöntem kilitli testte ölçülenle aynı değil.")
    path = out.parent / f"var_dogruluk_{summary['generated_at']}.json"
    _write(path, summary)
    path.with_suffix(".md").write_text(vd.render_markdown(summary), encoding="utf-8")
    print(f"Ürün, kilitli testte ölçülen yöntemle birebir aynı ihlalleri verdi. Özet: {path}")


def phase_development(out: Path) -> None:
    frames, groups = _load(out)
    per_asset = evaluate_frames(development_frames(frames), development_start, list(CANDIDATES),
                                settings.monte_carlo_simulations, MAX_WORKERS)
    rep = report(per_asset, [*vd.METHODS, *CANDIDATES], groups)
    rep["selected"] = select(rep["scores"])
    _write(out / "gelistirme.json", rep)
    print_scores(rep)
    print("Seçilen:", rep["selected"] or "yok (hiçbir aday elemeyi geçmedi)")


def phase_locked(out: Path) -> None:
    target = out / "kilitli.json"
    if target.exists():
        raise SystemExit("Kilitli test zaten bir kez çalıştırıldı; tekrarlanmaz.")
    chosen = json.loads((out / "gelistirme.json").read_text(encoding="utf-8"))["selected"]
    if not chosen:
        raise SystemExit("Seçilmiş aday yok; kilitli test çalıştırılmaz.")
    frames, groups = _load(out)
    per_asset = evaluate_frames(frames, lock_start, [chosen], settings.monte_carlo_simulations, MAX_WORKERS)
    rep = report(per_asset, [*vd.METHODS, chosen], groups)
    rep |= {"selected": chosen, **improvement(rep["scores"]["model"], rep["scores"][chosen]),
            "bootstrap": month_bootstrap(per_asset, chosen)}
    _write(target, rep)
    print_scores(rep)
    print(json.dumps({k: rep[k] for k in ("checks", "improved", "bootstrap")}, ensure_ascii=False, indent=2))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Monte Carlo VaR iyileştirme araştırması (geliştirme / kilitli test).")
    parser.add_argument("asama", choices=["veri", "gelistirme", "kilitli", "karne"])
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args.out.mkdir(parents=True, exist_ok=True)
    phases = {"veri": phase_data, "gelistirme": phase_development, "kilitli": phase_locked, "karne": phase_scorecard}
    phases[args.asama](args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
