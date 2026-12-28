"""Haftalık yön tahmini araştırması (komut satırı; ürüne uç nokta eklemez). Protokol: docs/YON_TAHMINI.md.

Kullanım (proje kökünden):
    python -m scripts.yon_tahmini veri          # veriyi bir kez indirir (reports/yon_tahmini_veri.pkl)
    python -m scripts.yon_tahmini gelistirme    # adayları geliştirme döneminde ölçer ve birini seçer
    python -m scripts.yon_tahmini kilitli       # seçilen adayı kilitli testte TEK KEZ ölçer
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from backend.services.backtest import BacktestParams
from backend.services.strategies import RSI_PERIOD
from scripts.arastirma_istatistik import bootstrap_median_excess_ci, bootstrap_pooled_mean_ci
from scripts.toplu_backtest import ASSET_GROUPS, PERIODS_PER_YEAR

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "reports"
HORIZON = 5
DATA_END = pd.Timestamp("2026-12-27")
DEV_START = pd.Timestamp("2019-01-01")
LOCK_START = pd.Timestamp("2024-12-28")
CANDIDATES = ("lojistik", "agac", "momentum12ay", "donus")
LEARNED = ("lojistik", "agac")
FEATURES = ["g1", "g5", "g21", "g63", "gyil", "oynaklik", "rsi", "sma200"]
TIE_POINTS = 0.2
DEV_BLOCKS, LOCK_BLOCKS = 72, 24  # ~1 aylık bloklar


def rsi_series(close: pd.Series, period: int = RSI_PERIOD) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
    return (100 * gain / (gain + loss)).fillna(50.0)


def build_rows(df: pd.DataFrame, periods_per_year: int) -> pd.DataFrame:
    """Karar günü başına bir satır. Özellikler yalnızca o günün kapanışına kadarki veriyi kullanır.

    `acilis_getiri`: ertesi açılıştan HORIZON mum sonraki açılışa (işlemin gerçekleşebildiği getiri).
    """
    df = df.sort_index()
    close, opens = df["Close"].astype(float), df["Open"].astype(float)
    daily = close.pct_change()
    vol21 = daily.rolling(21).std()
    vol_year = daily.rolling(periods_per_year).std()
    out = pd.DataFrame(index=df.index)
    for name, h in (("g1", 1), ("g5", 5), ("g21", 21), ("g63", 63), ("gyil", periods_per_year)):
        out[name] = close.pct_change(h) / (vol21 * np.sqrt(h))
    out["oynaklik"] = vol21 / vol_year
    out["rsi"] = rsi_series(close) / 100
    out["sma200"] = close / close.rolling(200).mean() - 1
    out["ileri_getiri"] = close.shift(-HORIZON) / close - 1
    out["acilis_getiri"] = opens.shift(-HORIZON - 1) / opens.shift(-1) - 1
    out["bitis"] = pd.Series(df.index, index=df.index).shift(-HORIZON - 1)
    out = out.replace([np.inf, -np.inf], np.nan).dropna()
    # Karar günleri takvimde sabit ızgaradadır: tüm serinin her HORIZON'uncu mumu.
    position = pd.Series(np.arange(len(df)), index=df.index)
    out = out[position[out.index] % HORIZON == 0]
    return out.rename_axis("tarih").reset_index()


def make_model(name: str):
    if name == "lojistik":
        from sklearn.linear_model import LogisticRegression
        from sklearn.pipeline import make_pipeline
        from sklearn.preprocessing import StandardScaler
        return make_pipeline(StandardScaler(), LogisticRegression(C=0.1, max_iter=1000))
    from sklearn.ensemble import HistGradientBoostingClassifier
    return HistGradientBoostingClassifier(max_depth=3, max_iter=100, learning_rate=0.05,
                                          min_samples_leaf=200, early_stopping=False, random_state=42)


def predict(name: str, rows: pd.DataFrame, start: pd.Timestamp) -> pd.Series:
    """`start` ve sonrasındaki satırlar için yukarı (True) / aşağı (False) tahmini."""
    target = rows[rows["tarih"] >= start]
    if name == "momentum12ay":
        return target["gyil"] > 0
    if name == "donus":
        return target["g5"] < 0
    out = pd.Series(False, index=target.index)
    for year, block in target.groupby(target["tarih"].dt.year):
        cutoff = max(start, pd.Timestamp(year=int(year), month=1, day=1))
        train = rows[rows["bitis"] < cutoff]  # etiketi tamamlanmamış gözlem eğitime giremez
        model = make_model(name).fit(train[FEATURES], train["ileri_getiri"] > 0)
        out.loc[block.index] = model.predict(block[FEATURES]).astype(bool)
    return out


def net_returns(positions: np.ndarray, returns: np.ndarray, cost: float) -> np.ndarray:
    """Dönem başına net getiri: pozisyon (0/1) × getiri, her pozisyon değişiminde `cost`; sonda açık pozisyon kapatılır."""
    positions = np.asarray(positions, float)
    changes = np.abs(np.diff(positions, prepend=0.0))
    net = (1 - cost * changes) * (1 + positions * np.asarray(returns, float)) - 1
    if len(net) and positions[-1]:
        net[-1] = (1 + net[-1]) * (1 - cost) - 1
    return net


def measure(rows: pd.DataFrame, pred: pd.Series, blocks: int) -> dict:
    """Tek adayın isabet ve maliyetli getiri ölçümü. `rows`: varlık sütunlu karar satırları; `pred` aynı indeksli."""
    cost = BacktestParams().commission_pct + BacktestParams().slippage_pct
    up = rows["ileri_getiri"] > 0
    counted = rows["ileri_getiri"] != 0
    share_up = float(up[counted].mean())
    hit = (pred == up).astype(float)
    weight = pd.Series(np.where(up, 0.5 / share_up, 0.5 / (1 - share_up)), index=rows.index)
    edge = hit - up.astype(float)
    per_asset = [(g[g["ileri_getiri"] != 0].sort_values("tarih").index) for _, g in rows.groupby("varlik")]
    pooled = lambda s: bootstrap_pooled_mean_ci([s[i].to_numpy() for i in per_asset], n_blocks=blocks)
    pairs = []
    for _, g in rows.groupby("varlik"):
        g = g.sort_values("tarih")
        strategy = net_returns(pred[g.index].to_numpy(), g["acilis_getiri"].to_numpy(), cost)
        hold = net_returns(np.ones(len(g)), g["acilis_getiri"].to_numpy(), cost)
        pairs.append((strategy, hold))
    return {
        "gozlem": int(counted.sum()),
        "yukari_payi_pct": share_up * 100,
        "yukari_tahmin_payi_pct": float(pred[counted].mean()) * 100,
        "isabet_pct": float(hit[counted].mean()) * 100,
        "dengeli_isabet_pct": [x * 100 for x in pooled(hit * weight)],
        "hep_yukariya_fark_puan": [x * 100 for x in pooled(edge)],
        "al_tut_net_fark_puan": list(bootstrap_median_excess_ci(pairs, n_blocks=blocks)),
        "medyan_strateji_getiri_pct": float(np.median([np.prod(1 + s) - 1 for s, _ in pairs])) * 100,
        "medyan_al_tut_getiri_pct": float(np.median([np.prod(1 + h) - 1 for _, h in pairs])) * 100,
    }


def select(results: dict[str, dict]) -> str:
    best = max(r["dengeli_isabet_pct"][0] for r in results.values())
    close = [n for n, r in results.items() if best - r["dengeli_isabet_pct"][0] < TIE_POINTS]
    return max(close, key=lambda n: results[n]["al_tut_net_fark_puan"][0])


def passed(result: dict) -> bool:
    return (result["dengeli_isabet_pct"][1] > 50 and result["hep_yukariya_fark_puan"][1] > 0
            and result["al_tut_net_fark_puan"][1] > 0)


def development_rows(data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Tüm varlıkların karar satırları (varlık sütunlu, tekil indeksli)."""
    groups = {s: g for g, symbols in ASSET_GROUPS.items() for s in symbols}
    frames = [build_rows(df[df.index <= DATA_END], PERIODS_PER_YEAR[groups[s]]).assign(varlik=s)
              for s, df in sorted(data.items())]
    return pd.concat(frames, ignore_index=True)


def run_stage(rows: pd.DataFrame, stage: str, names: tuple[str, ...]) -> dict[str, dict]:
    if stage == "gelistirme":
        rows = rows[rows["bitis"] < LOCK_START]  # kilitli dönem hiç görülmez
        start, blocks = DEV_START, DEV_BLOCKS
    else:
        start, blocks = LOCK_START, LOCK_BLOCKS
    target = rows[rows["tarih"] >= start]
    return {n: measure(target, predict(n, rows, start), blocks) for n in names}


def fetch_data() -> dict[str, pd.DataFrame]:
    import os
    os.environ.setdefault("EXTERNAL_TIMEOUT", "60")
    os.environ.setdefault("WARMUP_ENABLED", "false")
    from backend.services import market_data
    data = {}
    for symbol in [s for symbols in ASSET_GROUPS.values() for s in symbols]:
        try:
            data[symbol] = market_data.get_history(symbol, "10y", "1d").sort_index()[["Open", "Close"]]
            data[symbol].index = pd.DatetimeIndex(data[symbol].index).tz_localize(None).normalize()
            print(f"{symbol}: {len(data[symbol])} mum")
        except Exception as exc:  # araştırma betiği: eksik varlık yazılır, diğerleri sürer
            print(f"{symbol}: alınamadı ({exc})")
    return data


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Haftalık yön tahmini araştırması.")
    parser.add_argument("asama", choices=["veri", "gelistirme", "kilitli"])
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    cache = args.out / "yon_tahmini_veri.pkl"
    dev_file, lock_file = args.out / "yon_tahmini_gelistirme.json", args.out / "yon_tahmini_kilitli.json"
    if args.asama == "veri":
        pd.to_pickle(fetch_data(), cache)
        return 0
    if args.asama == "kilitli" and lock_file.exists():
        print("Kilitli test zaten koşuldu; ikinci kez koşulmaz.", file=sys.stderr)
        return 1
    data = pd.read_pickle(cache)  # yalnızca bu betiğin yazdığı yerel dosya
    rows = development_rows(data)
    if args.asama == "gelistirme":
        results = run_stage(rows, "gelistirme", CANDIDATES)
        payload = {"secilen": select(results), "sonuclar": results, "varliklar": sorted(data)}
        target = dev_file
    else:
        chosen = json.loads(dev_file.read_text(encoding="utf-8"))["secilen"]
        results = run_stage(rows, "kilitli", (chosen,))
        payload = {"secilen": chosen, "basarili": passed(results[chosen]), "sonuclar": results, "varliklar": sorted(data)}
        target = lock_file
    text = json.dumps(payload, ensure_ascii=False, indent=2)
    target.write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
