"""Bot: borsa hız sınırı (429/418) koruma yoklamasında da bekletilir. Sahte veriyle, ağa çıkmaz."""
from email.message import Message
from urllib.error import HTTPError

import pytest

from backend.tests.test_bot_hata_bekleme import _run_with_fake_sleep
from backend.tests.test_sanal_bot import bot, config, feed, rows, signal  # noqa: F401 (pytest fikstürleri)


def _limit(code=429, retry_after=None):
    headers = Message()
    if retry_after is not None:
        headers["Retry-After"] = retry_after
    return HTTPError("https://ornek.invalid", code, "Too Many Requests", headers, None)


def _fail_quotes(feed, monkeypatch, error):
    calls = []

    def quote(pair):
        calls.append(pair)
        raise error

    monkeypatch.setattr(feed, "quote", quote)
    return calls


@pytest.mark.parametrize("code", [429, 418])
def test_rate_limit_in_protection_slows_down_the_bot(bot, feed, monkeypatch, code):
    assert bot.step("BTC-USD")["status"] == "GERCEKLESTI"
    calls = _fail_quotes(feed, monkeypatch, _limit(code))
    waits = _run_with_fake_sleep(bot, rounds=8)
    assert waits[0] == 10 and waits[-1] == 300
    assert len(calls) == 8                      # tur başına tek istek: ilk 429'dan sonrası gönderilmez


@pytest.mark.parametrize("value, first_wait", [("3600", 3600), ("1", 10), ("yarın", 10)])
def test_retry_after_is_honoured(bot, feed, monkeypatch, value, first_wait):
    assert bot.step("BTC-USD")["status"] == "GERCEKLESTI"
    _fail_quotes(feed, monkeypatch, _limit(retry_after=value))
    assert _run_with_fake_sleep(bot, rounds=1) == [first_wait]


def test_rate_limit_without_position_stops_the_round(bot, feed, monkeypatch):
    calls = _fail_quotes(feed, monkeypatch, _limit())
    with pytest.raises(HTTPError):
        bot.run_once()
    assert len(calls) == 1                      # diğer semboller sorulmaz


def test_rate_limit_after_order_keeps_the_bar_record(bot, config, monkeypatch):
    error = _limit()
    monkeypatch.setattr(bot, "refresh_all", lambda: error)
    with pytest.raises(HTTPError):
        bot.step("BTC-USD")
    assert len(rows(config, "mum")) == 1
