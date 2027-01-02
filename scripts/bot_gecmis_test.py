"""Sanal botun stratejilerini geçmiş Binance mumlarında, maliyetlerle karşılaştırır. Emir vermez, dosya yazmaz.

Kullanım: python scripts/bot_gecmis_test.py [--gun 730] [--semboller BTC-USD,ETH-USD] [--araliklar 15m,1h,4h,1d]

Ayar yalnızca ilk %70'lik "geliştirme" döneminde seçilir; son %30'luk "test" dönemi seçimden sonra bakılır.
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.bot.feed import INTERVAL_SECONDS, BinanceFeed  # noqa: E402
from backend.bot.runner import PAIRS, BotConfig  # noqa: E402
from backend.services.strategies import STRATEGIES  # noqa: E402

WINDOW = 300          # botun her turda stratejiye verdiği mum sayısı
DEVELOPMENT = 0.7


def signals(bars: pd.DataFrame, strategy) -> list[str | None]:
    """Her mum kapanışındaki sinyal; ilk `WINDOW - 1` mum ısınmadır."""
    return [None if i < WINDOW - 1 else strategy(bars.iloc[i - WINDOW + 1 : i + 1]) for i in range(len(bars))]


def simulate(bars: pd.DataFrame, marks: list[str | None], first: int, last: int, amount: float,
             fee: float, slippage: float, stop_loss: float) -> dict:
    """`first..last` mumlarında işlem yapar. Sinyal kapanışta üretilir, emir sonraki mumun açılışında gerçekleşir.

    Zarar-kes mumun en düşük fiyatıyla sınanır ve eşikten (boşlukla açılmışsa açılıştan) satılır.
    """
    buy_factor, sell_factor = (1 + slippage) * (1 + fee), (1 - slippage) * (1 - fee)
    quantity = cost = profit = 0.0
    closed = wins = 0
    blocked = False

    def sell(price: float) -> None:
        nonlocal quantity, profit, closed, wins
        result = quantity * price * sell_factor - cost
        profit += result
        closed += 1
        wins += result > 0
        quantity = 0.0

    opens, lows, closes = bars["Open"].tolist(), bars["Low"].tolist(), bars["Close"].tolist()
    for i in range(first, last):
        signal = marks[i - 1]
        if signal != "AL":
            blocked = False
        if signal == "AL" and not quantity and not blocked:
            cost = amount * buy_factor
            quantity = amount / opens[i]
        elif signal == "SAT" and quantity:
            sell(opens[i])
        if quantity and stop_loss:
            threshold = cost * (1 - stop_loss) / (quantity * sell_factor)
            if lows[i] <= threshold:
                sell(min(opens[i], threshold))
                blocked = True
    if quantity:
        profit += quantity * closes[last - 1] * sell_factor - cost
    return {"pnl": profit, "closed": closed, "wins": wins}


def buy_and_hold(bars: pd.DataFrame, first: int, last: int, amount: float, fee: float, slippage: float) -> float:
    quantity = amount / float(bars["Open"].iloc[first])
    proceeds = quantity * float(bars["Close"].iloc[last - 1]) * (1 - slippage) * (1 - fee)
    return proceeds - amount * (1 + slippage) * (1 + fee)


def evaluate(data: dict[str, pd.DataFrame], config: BotConfig) -> list[dict]:
    """Tek aralığın mumları (sembol → DataFrame) için strateji başına geliştirme ve test toplamları."""
    amount, fee = float(config.order_usd), float(config.fee_pct)
    slippage, stop = float(config.slippage_pct), float(config.stop_loss_pct)
    results = []
    for name, strategy in STRATEGIES.items():
        totals = {part: {"pnl": 0.0, "gross": 0.0, "hold": 0.0, "closed": 0, "wins": 0} for part in ("dev", "test")}
        for bars in data.values():
            marks = signals(bars, strategy)
            split = WINDOW + int((len(bars) - WINDOW) * DEVELOPMENT)
            for part, first, last in (("dev", WINDOW, split), ("test", split, len(bars))):
                net = simulate(bars, marks, first, last, amount, fee, slippage, stop)
                row = totals[part]
                row["pnl"] += net["pnl"]
                row["closed"] += net["closed"]
                row["wins"] += net["wins"]
                row["gross"] += simulate(bars, marks, first, last, amount, 0.0, 0.0, stop)["pnl"]
                row["hold"] += buy_and_hold(bars, first, last, amount, fee, slippage)
        results.append({"strategy": name, **totals})
    return results


def verdict(rows: list[dict]) -> str:
    """Geliştirmede en iyi ayarın test sonucunu değerlendirir."""
    best = max(rows, key=lambda r: r["dev"]["pnl"])
    test = best["test"]
    label = f"{best['strategy']} {best['interval']}"
    if test["closed"] < 30:
        outcome = "testte 30'dan az kapanan işlem var, sonuç çıkarılamaz"
    elif test["pnl"] <= 0:
        outcome = "testte zararda: BAŞARISIZ"
    elif test["pnl"] <= test["hold"]:
        outcome = "testte kârlı ama al-ve-tut'un gerisinde: BAŞARISIZ"
    else:
        outcome = "testte al-ve-tut'u geçti (tek dönem; kanıt değil, sanal botta izlenmeli)"
    return f"Geliştirmede en iyi: {label} → {outcome}. Test {test['pnl']:.2f} USDT, al-ve-tut {test['hold']:.2f} USDT."


def render(rows: list[dict]) -> str:
    lines = ["aralik strateji        | gelistirme net  al-tut | test net   maliyetsiz  al-tut  islem"]
    for r in rows:
        dev, test = r["dev"], r["test"]
        lines.append(
            f"{r['interval']:<6} {r['strategy']:<15} | {dev['pnl']:>14.2f} {dev['hold']:>7.2f} | "
            f"{test['pnl']:>8.2f} {test['gross']:>12.2f} {test['hold']:>7.2f} {test['closed']:>6}"
        )
    return "\n".join(lines + ["", verdict(rows), f"{len(rows)} ayar denendi; en iyisi şans eseri de iyi görünebilir."])


def main(argv: list[str] | None = None, feed: BinanceFeed | None = None) -> int:
    config = BotConfig.from_env()
    parser = argparse.ArgumentParser(description="Sanal bot geçmiş testi")
    parser.add_argument("--gun", type=int, default=730)
    parser.add_argument("--semboller", default=",".join(config.symbols))
    parser.add_argument("--araliklar", default="15m,1h,4h,1d")
    args = parser.parse_args(argv)
    feed = feed or BinanceFeed(config.feed_url)
    start_ms = int((time.time() - args.gun * 86400) * 1000)
    rows = []
    for interval in args.araliklar.split(","):
        if interval not in INTERVAL_SECONDS:
            parser.error(f"Desteklenen mum aralıkları: {', '.join(INTERVAL_SECONDS)}.")
        data = {}
        for symbol in args.semboller.split(","):
            bars = feed.history(PAIRS[symbol], interval, start_ms)
            if len(bars) < WINDOW + 100:
                print(f"{symbol} {interval}: yeterli veri yok ({len(bars)} mum), atlandı.")
                continue
            data[symbol] = bars
        if data:
            rows += [{"interval": interval, **r} for r in evaluate(data, config)]
            print(f"{interval} tamamlandı.", flush=True)
    if not rows:
        print("Sonuç üretilemedi.")
        return 1
    print(render(rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
