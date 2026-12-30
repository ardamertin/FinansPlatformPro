"""Bot raporu — sahte veri akışıyla üretilen gerçek bot kaydı üzerinde; ağa çıkmaz."""
import json

from backend.tests.test_sanal_bot import bot, config, feed, next_bar, signal  # noqa: F401 (pytest fixture)
from scripts import bot_rapor


def test_report_reads_a_real_bot_log(bot, feed, signal, config, capsys):  # noqa: F811
    bot.step("BTC-USD")
    signal["value"] = "SAT"
    next_bar(bot, feed)
    bot.step("BTC-USD")

    events, bad = bot_rapor.read_events(config.log_path)
    report = bot_rapor.summarize(events)
    assert bad == 0 and report["order_status"] == {"GERCEKLESTI": 2}
    assert report["closed_trades"] == 1 and report["winning_trades"] == 0
    # İşlemden hesaplanan zarar defterdeki gerçekleşen zararla aynıdır.
    assert abs(report["closed_pnl_usd"] - report["last_bar"]["realized_pnl_usd"]) < 0.02
    assert 1.9 < report["fee_usd"] < 2.1 and report["slippage_usd"] > 0.9 and report["spread_usd"] > 0
    assert report["quote_latency_ms"] == {"count": 2, "median": 12.0, "p95": 12.0, "max": 12.0}
    assert report["fills_after_last_bar"] == 0

    assert bot_rapor.main([str(config.log_path)]) == 0
    text = capsys.readouterr().out
    assert "Bot toplamı: −" in text and "sonuç çıkarmak için az" in text and "Eksik" not in text


def test_partial_line_errors_and_stale_total_are_reported(tmp_path):
    rows = [
        {"time": "t1", "kind": "mum", "realized_pnl_usd": 0.0, "unrealized_pnl_usd": 0.0, "total_pnl_usd": 0.0,
         "buy_and_hold_pnl_usd": 1234.5, "unpriced_symbols": ["ETH-USD"]},
        {"time": "t2", "kind": "emir", "symbol": "BTC-USD", "side": "AL", "status": "GERCEKLESTI",
         "quantity": 1.0, "bid": 99.0, "ask": 101.0, "fill_price": 101.0, "seconds_after_bar_close": None},
        {"time": "t3", "kind": "hata", "consecutive": 3},
    ]
    path = tmp_path / "bot.jsonl"
    path.write_text("\n".join(map(json.dumps, rows)) + '\n{"kind": "mu', encoding="utf-8")
    events, bad = bot_rapor.read_events(path)
    report = bot_rapor.summarize(events)
    assert bad == 1 and report["fills_after_last_bar"] == 1 and report["max_consecutive_errors"] == 3
    assert report["closed_trades"] == 0 and report["seconds_after_bar_close"] is None and report["spread_usd"] == 1.0
    text = bot_rapor.format_report(report, bad)
    for part in ("1.234,50", "ETH-USD", "1 emir gerçekleşti", "Okunamayan satır: 1", "ölçüm yok"):
        assert part in text


def test_percentile_uses_nearest_rank():
    assert bot_rapor.spread(list(range(1, 101))) == {"count": 100, "median": 50.5, "p95": 95, "max": 100}
    assert bot_rapor.spread([]) is None


def test_missing_or_empty_log_returns_error(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("BOT_LOG", str(tmp_path / "yok.jsonl"))
    assert bot_rapor.main([]) == 1 and "bulunamadı" in capsys.readouterr().out
    empty = tmp_path / "bos.jsonl"
    empty.write_text("", encoding="utf-8")
    assert bot_rapor.main([str(empty)]) == 1
