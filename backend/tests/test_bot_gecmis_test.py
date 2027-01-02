import math

import pandas as pd
import pytest

from backend.bot.feed import BinanceFeed
from scripts import bot_gecmis_test as gt


def frame(prices, lows=None):
    index = pd.date_range("2026-01-01", periods=len(prices), freq="1h", tz="UTC")
    return pd.DataFrame({"Open": prices, "High": prices, "Low": lows or prices, "Close": prices, "Volume": 1.0}, index=index)


def run(bars, marks, fee=0.0, stop=0.0):
    return gt.simulate(bars, marks, 1, len(bars), 1000.0, fee, 0.0, stop)


def test_order_fills_on_the_bar_after_the_signal():
    result = run(frame([100.0, 110.0, 120.0, 130.0]), ["AL", "TUT", "SAT", None])
    assert result["closed"] == 1 and result["pnl"] == pytest.approx(1000 / 110 * 130 - 1000)


def test_costs_make_a_flat_round_trip_lose():
    result = run(frame([100.0] * 4), ["AL", "SAT", "TUT", None], fee=0.001)
    assert result["pnl"] == pytest.approx(1000 * 0.999 - 1000 * 1.001) and result["wins"] == 0


def test_stop_loss_sells_at_threshold_and_waits_for_signal_to_reset():
    bars = frame([100.0] * 5, lows=[100.0, 100.0, 90.0, 100.0, 100.0])
    result = run(bars, ["AL", "AL", "AL", "AL", None], stop=0.05)
    assert result["closed"] == 1 and result["pnl"] == pytest.approx(-50.0)


def test_open_position_is_valued_at_last_close():
    result = run(frame([100.0, 100.0, 150.0]), ["AL", "TUT", None])
    assert result["closed"] == 0 and result["pnl"] == pytest.approx(500.0)


def test_signals_use_only_bars_up_to_that_close():
    seen = []
    gt.signals(frame([100.0] * (gt.WINDOW + 2)), lambda h: seen.append((len(h), h.index[-1])) or "TUT")
    assert [n for n, _ in seen] == [gt.WINDOW] * 3 and len({t for _, t in seen}) == 3


def test_history_pages_until_now_and_drops_open_bar(monkeypatch):
    feed, calls = BinanceFeed(), []

    def fake(path, params):
        calls.append(params["startTime"])
        start, count = params["startTime"], 1000 if len(calls) == 1 else 5
        return [[start + i * 10, "1", "1", "1", "1", "1", start + i * 10 + 9] for i in range(count)]

    monkeypatch.setattr(feed, "_get_json", fake)
    bars = feed.history("BTCUSDT", "1m", 0, now_ms=10_045)
    assert calls == [0, 10_000] and len(bars) == 1004


def test_main_prints_table_and_verdict(monkeypatch, capsys):
    prices = [100 + 10 * math.sin(i / 20) for i in range(gt.WINDOW + 300)]
    feed = BinanceFeed()
    monkeypatch.setattr(feed, "history", lambda *a, **k: frame(prices))
    assert gt.main(["--araliklar", "1h", "--semboller", "BTC-USD"], feed=feed) == 0
    out = capsys.readouterr().out
    assert "Geliştirmede en iyi" in out and "rsi_reversion" in out


def test_verdict_fails_a_losing_test_period():
    part = {"pnl": -5.0, "hold": 10.0, "closed": 40}
    rows = [{"strategy": "x", "interval": "1h", "dev": {"pnl": 1.0}, "test": part}]
    assert "BAŞARISIZ" in gt.verdict(rows)
