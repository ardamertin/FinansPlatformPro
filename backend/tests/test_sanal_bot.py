"""Sanal kripto botu — sahte veri akışıyla; ağa çıkmaz."""
import json
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pandas as pd
import pytest

from backend.bot import runner
from backend.bot.feed import BinanceFeed, Quote
from backend.bot.runner import BOT_USERNAME, BotConfig, SanalBot
from backend.services.risk_engine import RiskLimits
from scripts import bot_rapor

LIMITS = RiskLimits(Decimal("100000"), Decimal("25"), Decimal("10000"))


class FakeFeed:
    def __init__(self):
        self.price = Decimal("100")
        self.bar = pd.Timestamp.now(tz="UTC").floor("h")  # son kapanan mum güncel olmalı
        self.age = 0
        self.fail = False

    def quote(self, pair):
        if self.fail:
            raise OSError("ağ yok")
        mid = Decimal("40") if pair == "USDTTRY" else self.price
        at = datetime.now(timezone.utc) - timedelta(seconds=self.age)
        return Quote(pair, mid - Decimal("0.01"), mid + Decimal("0.01"), at, 12.0)

    def closed_bars(self, pair, interval):
        return pd.DataFrame({"Close": [100.0]}, index=pd.DatetimeIndex([self.bar]))


@pytest.fixture
def signal(monkeypatch):
    current = {"value": "AL"}
    monkeypatch.setitem(runner.STRATEGIES, "ema_bollinger", lambda history: current["value"])
    return current


@pytest.fixture
def config(tmp_path):
    return BotConfig(database_url=f"sqlite:///{tmp_path / 'bot.db'}", symbols=("BTC-USD",),
                     log_path=tmp_path / "bot.jsonl", state_path=tmp_path / "durum.json")


@pytest.fixture
def feed():
    return FakeFeed()


@pytest.fixture
def bot(config, feed, signal):
    return SanalBot(config, feed, LIMITS)


def rows(config, kind):
    lines = config.log_path.read_text(encoding="utf-8").splitlines()
    return [r for r in map(json.loads, lines) if r["kind"] == kind]


def next_bar(bot, feed):
    feed.bar += pd.Timedelta(hours=1)
    bot._next_bar_at.clear()


def test_buy_then_sell_records_costs_and_loses_on_flat_price(bot, feed, signal, config):
    assert bot.step("BTC-USD")["status"] == "GERCEKLESTI"
    buy = rows(config, "emir")[0]
    assert buy["fill_price"] > buy["ask"] and buy["fee_usd"] > 0.9 and buy["quote_latency_ms"] == 12.0
    signal["value"] = "SAT"
    next_bar(bot, feed)
    assert bot.step("BTC-USD")["status"] == "GERCEKLESTI"
    summary = bot.summary()
    # Fiyat değişmedi: makas + 2×komisyon + 2×kayma ≈ %0,32 zarar.
    assert -3.5 < summary["realized_pnl_usd"] < -2.9
    assert summary["unrealized_pnl_usd"] == 0 and summary["trades"] == 2
    orders = bot.portfolio.list_orders(bot.user_id)
    assert [o["status"] for o in orders] == ["GERCEKLESTI", "GERCEKLESTI"]
    assert {o["broker"] for o in orders} == {"paper"}


def test_same_bar_is_processed_once_and_restart_does_not_rebuy(bot, feed, config, signal):
    bot.step("BTC-USD")
    bot._next_bar_at.clear()
    assert bot.step("BTC-USD") is None
    restarted = SanalBot(config, feed, LIMITS)
    assert restarted.user_id == bot.user_id and restarted.step("BTC-USD") is None
    assert restarted.summary()["trades"] == 1
    assert [u["username"] for u in restarted.portfolio.list_users()] == [BOT_USERNAME]


def test_kill_switch_blocks_orders_until_resumed(bot, feed, config):
    bot.portfolio.set_global_kill_switch(True)
    assert bot.step("BTC-USD") is None and bot.summary()["trades"] == 0
    assert rows(config, "mum")[-1]["stopped"] is True
    bot.portfolio.set_global_kill_switch(False)
    next_bar(bot, feed)
    assert bot.step("BTC-USD")["status"] == "GERCEKLESTI"


def test_risk_engine_rejects_oversized_order(config, feed, signal):
    bot = SanalBot(config, feed, RiskLimits(Decimal("1000"), Decimal("25"), Decimal("10000")))
    assert bot.step("BTC-USD")["status"] == "REDDEDILDI" and bot.summary()["trades"] == 0


def test_stale_quote_gives_no_order_and_bar_is_retried(bot, feed):
    feed.age = 60
    assert bot.step("BTC-USD")["status"] == "HATA"
    assert bot.portfolio.holding_quantity(bot.user_id, "BTC-USD") == 0
    feed.age = 0
    assert bot.step("BTC-USD")["status"] == "GERCEKLESTI"


def test_stale_bar_gives_no_order_and_is_logged_once(bot, feed, config):
    feed.bar -= pd.Timedelta(hours=2)  # fiyat akıyor, mum akışı takılmış
    assert bot.step("BTC-USD") is None
    bot._next_bar_at.clear()
    assert bot.step("BTC-USD") is None
    assert bot.portfolio.holding_quantity(bot.user_id, "BTC-USD") == 0
    assert [r["symbol"] for r in rows(config, "eski_mum")] == ["BTC-USD"]
    feed.bar += pd.Timedelta(hours=2)  # akış düzeldi
    bot._next_bar_at.clear()
    assert bot.step("BTC-USD")["status"] == "GERCEKLESTI"


def test_network_error_is_logged_and_loop_continues(bot, feed, config):
    feed.fail = True

    class Stop(Exception):
        pass

    waits = []

    def sleep(seconds):
        waits.append(seconds)
        if len(waits) == 2:
            raise Stop

    with pytest.raises(Stop):
        bot.run(sleep=sleep)
    assert waits == [10, 20] and len(rows(config, "hata")) == 2


def test_buy_and_hold_uses_first_seen_price(bot, feed, signal):
    signal["value"] = "TUT"
    bot.step("BTC-USD")
    feed.price = Decimal("110")
    next_bar(bot, feed)
    bot.step("BTC-USD")
    summary = bot.summary()
    assert 96 < summary["buy_and_hold_pnl_usd"] < 98 and summary["total_pnl_usd"] == 0


def test_feed_parses_quotes_and_drops_open_bar(monkeypatch):
    feed = BinanceFeed()
    replies = {
        "/api/v3/ticker/bookTicker": {"bidPrice": "99.5", "askPrice": "100.5"},
        "/api/v3/klines": [[0, "1", "2", "0.5", "1.5", "10", 999], [1000, "1.5", "2", "1", "1.8", "5", 1999]],
    }
    monkeypatch.setattr(feed, "_get_json", lambda path, params: replies[path])
    assert feed.quote("BTCUSDT").mid == Decimal("100")
    assert list(feed.closed_bars("BTCUSDT", "1h", now_ms=1500)["Close"]) == [1.5]
    replies["/api/v3/ticker/bookTicker"] = {"bidPrice": "101", "askPrice": "100"}
    with pytest.raises(ValueError):
        feed.quote("BTCUSDT")


@pytest.mark.parametrize("bad", [{"symbols": ("THYAO.IS",)}, {"interval": "3m"}, {"strategy": "x"}, {"poll_seconds": 0.1},
                                  {"stop_loss_pct": Decimal("1")}, {"max_loss_usd": Decimal("-1")}])
def test_config_rejects_invalid_values(bad):
    with pytest.raises(ValueError):
        BotConfig(**bad)


def test_config_ignores_web_database_url(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://canli")
    assert BotConfig.from_env().database_url == "sqlite:///sanal_bot.db"


def test_stop_loss_sells_between_bars_and_blocks_rebuy_until_signal_changes(bot, feed, signal, config):
    bot.run_once()
    feed.price = Decimal("96")  # zarar %4,3: eşiğin (%5) altında
    bot.run_once()
    assert bot.portfolio.holding_quantity(bot.user_id, "BTC-USD") > 0
    feed.price = Decimal("94")  # mum değişmeden satılır
    bot.run_once()
    assert bot.portfolio.holding_quantity(bot.user_id, "BTC-USD") == 0
    sell = rows(config, "emir")[-1]
    assert sell["trigger"] == "zarar_kes" and sell["side"] == "SAT" and sell["bar_close"] is None
    assert not bot.portfolio.global_kill_switch()
    next_bar(bot, feed)
    assert bot.step("BTC-USD") is None  # sinyal hâlâ AL
    signal["value"] = "TUT"
    next_bar(bot, feed)
    bot.step("BTC-USD")
    signal["value"] = "AL"
    next_bar(bot, feed)
    assert bot.step("BTC-USD")["status"] == "GERCEKLESTI"


def test_total_loss_limit_counts_open_loss_closes_and_halts(config, feed, signal):
    config = replace(config, stop_loss_pct=Decimal(0), max_loss_usd=Decimal("50"))
    bot = SanalBot(config, feed, LIMITS)
    bot.run_once()
    feed.price = Decimal("94")
    bot.run_once()
    assert bot.portfolio.holding_quantity(bot.user_id, "BTC-USD") == 0
    assert bot.portfolio.global_kill_switch() and rows(config, "zarar_siniri")[0]["loss_usd"] > 50
    assert rows(config, "emir")[-1]["trigger"] == "zarar_siniri"
    bot.resume()  # sınır buradan yeniden ölçülür; hemen tekrar durmaz
    next_bar(bot, feed)
    bot.run_once()
    assert not bot.portfolio.global_kill_switch() and bot.portfolio.holding_quantity(bot.user_id, "BTC-USD") > 0


def test_kill_switch_also_stops_protective_sells(bot, feed):
    bot.run_once()
    bot.portfolio.set_global_kill_switch(True)
    feed.price = Decimal("50")
    bot.run_once()
    assert bot.portfolio.holding_quantity(bot.user_id, "BTC-USD") > 0


def test_failed_protective_sell_blocks_buys_and_is_not_repeated_every_poll(config, feed, signal):
    config = replace(config, symbols=("BTC-USD", "ETH-USD"), stop_loss_pct=Decimal(0), max_loss_usd=Decimal("50"))
    bot = SanalBot(config, feed, LIMITS)
    bot.step("BTC-USD")
    bot.orders.limits = RiskLimits(Decimal("1"), Decimal("25"), Decimal("10000"))  # satış da reddedilir
    feed.price = Decimal("90")
    bot.run_once()
    bot.run_once()
    sells = [r for r in rows(config, "emir") if r["side"] == "SAT"]
    assert [r["status"] for r in sells] == ["REDDEDILDI"]
    assert bot.portfolio.holding_quantity(bot.user_id, "ETH-USD") == 0
    assert not bot.portfolio.global_kill_switch()  # pozisyon kapanana kadar satış yeniden denenir


def test_position_above_single_order_limit_is_sold_in_parts(config, feed, signal):
    # Alış 40.000 TL sınırın altında; fiyat ikiye katlanınca satış değeri (~80.000 TL) sınırı aşar.
    bot = SanalBot(config, feed, RiskLimits(Decimal("45000"), Decimal("25"), Decimal("10000")))
    bot.run_once()
    feed.price = Decimal("200")
    signal["value"] = "SAT"
    next_bar(bot, feed)
    assert bot.step("BTC-USD")["status"] == "GERCEKLESTI"
    assert bot.portfolio.holding_quantity(bot.user_id, "BTC-USD") == 0
    sells = [r for r in rows(config, "emir") if r["side"] == "SAT"]
    assert len(sells) == 2 and {r["status"] for r in sells} == {"GERCEKLESTI"}
    assert all(r["fill_price"] * r["quantity"] * 40 <= 45000 for r in sells)
    report = bot_rapor.summarize(bot_rapor.read_events(config.log_path)[0])
    assert report["closed_trades"] == 1 and report["winning_trades"] == 1
    assert abs(report["closed_pnl_usd"] - bot.summary()["realized_pnl_usd"]) < 0.02


def test_stop_loss_also_sells_in_parts_when_above_order_limit(config, feed, signal):
    bot = SanalBot(config, feed, RiskLimits(Decimal("45000"), Decimal("25"), Decimal("10000")))
    bot.run_once()
    bot.orders.limits = RiskLimits(Decimal("15000"), Decimal("25"), Decimal("10000"))
    feed.price = Decimal("90")
    bot.run_once()
    assert bot.portfolio.holding_quantity(bot.user_id, "BTC-USD") == 0
    sells = [r for r in rows(config, "emir") if r["side"] == "SAT"]
    assert len(sells) == 3 and {r["trigger"] for r in sells} == {"zarar_kes"}
