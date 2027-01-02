"""Bot: BOT_SYMBOLS'tan çıkarılan sembol K/Z ve al-ve-tut toplamından sessizce düşmemeli. Sahte veriyle."""
from dataclasses import replace
from decimal import Decimal

from backend.bot.runner import SanalBot
from backend.tests.test_sanal_bot import LIMITS, bot, config, feed, signal  # noqa: F401 (pytest fikstürleri)


def _restart_without_btc(config, feed):
    """BTC alınmışken bot yalnızca ETH ile yeniden başlatılır; `durum` komutundaki gibi fiyatlar tazelenir."""
    restarted = SanalBot(replace(config, symbols=("ETH-USD",)), feed, LIMITS)
    restarted.refresh_all()
    return restarted


def test_open_position_of_removed_symbol_stays_in_totals(bot, feed, config):
    assert bot.step("BTC-USD")["status"] == "GERCEKLESTI"
    feed.price = Decimal("97")
    summary = _restart_without_btc(config, feed).summary()
    assert summary["unrealized_pnl_usd"] < -25
    assert summary["unpriced_symbols"] == []


def test_buy_and_hold_still_covers_a_removed_symbol_after_it_is_sold(bot, feed, config, signal):
    bot.step("BTC-USD")
    signal["value"] = "SAT"
    bot._next_bar_at.clear()
    bot._done_bar.clear()  # aynı mum satış sinyaliyle yeniden işlenir
    assert bot.step("BTC-USD")["status"] == "GERCEKLESTI"
    feed.price = Decimal("120")
    summary = _restart_without_btc(config, feed).summary()
    assert summary["buy_and_hold_pnl_usd"] > 150   # BTC'nin ilk fiyatından bu yana yükseliş sayılır


def test_unpriced_removed_symbol_is_reported(bot, feed, config, monkeypatch):
    bot.step("BTC-USD")
    quote = feed.quote

    def without_btc(pair):
        if pair == "BTCUSDT":
            raise OSError("ağ yok")
        return quote(pair)

    monkeypatch.setattr(feed, "quote", without_btc)
    assert _restart_without_btc(config, feed).summary()["unpriced_symbols"] == ["BTC-USD"]
