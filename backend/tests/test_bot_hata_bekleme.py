"""Bot: veri hatasında bekleme süresi; zarar-kes yoklaması seyrekleşmemeli. Sahte veriyle, ağa çıkmaz."""
from urllib.error import HTTPError

import pandas as pd
import pytest

from backend.tests.test_sanal_bot import bot, config, feed, rows, signal  # noqa: F401 (pytest fikstürleri)


def _buy_then_fail(bot, feed, monkeypatch, error):
    # Güncel ama yenisi beklenen mum: veri eski sayılmaz, sonraki turda mum verisi yeniden istenir.
    feed.bar = pd.Timestamp.now(tz="UTC").floor("s") - pd.Timedelta(minutes=90)
    assert bot.step("BTC-USD")["status"] == "GERCEKLESTI"

    def closed_bars(pair, interval):
        raise error

    monkeypatch.setattr(feed, "closed_bars", closed_bars)


def _run_with_fake_sleep(bot, rounds=8):
    waits = []

    class Stop(Exception):
        pass

    def sleep(seconds):
        waits.append(seconds)
        if len(waits) == rounds:
            raise Stop

    with pytest.raises(Stop):
        bot.run(sleep=sleep)
    return waits


def test_failing_symbol_does_not_slow_down_protection(bot, feed, config, monkeypatch):
    _buy_then_fail(bot, feed, monkeypatch, OSError("ağ yok"))
    waits = _run_with_fake_sleep(bot)
    assert max(waits) <= config.poll_seconds * 2      # koruma seyrekleşmez
    assert len(rows(config, "hata")) == 1             # hatalı sembol kendi bekleme süresi dolmadan denenmez


def test_rate_limit_still_slows_down_the_whole_bot(bot, feed, config, monkeypatch):
    _buy_then_fail(bot, feed, monkeypatch, HTTPError("https://ornek.invalid", 429, "Too Many Requests", None, None))
    assert _run_with_fake_sleep(bot)[-1] >= config.poll_seconds * 32
