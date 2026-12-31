"""Kuruş yuvarlaması kullanıcı lehine olamaz: alış bedeli yukarı, satış geliri aşağı yuvarlanır."""
import pytest

from backend.services.portfolio_db import PortfolioError, PortfolioService

PW = "Yildiz7Kule"


@pytest.fixture
def svc():
    return PortfolioService("sqlite://", lambda s: (40.0, "USD"), lambda: 34.0)


def _uid(svc):
    return svc.create_user("kurus", password=PW)["id"]


def test_tiny_buy_is_never_free(svc):
    uid = _uid(svc)
    result = svc.buy(uid, "NVDA", quantity=0.0001)  # 0,004 USD
    assert result["total"] == 0.01
    assert result["balances"]["USD"] == 9999.99


def test_split_sales_cannot_create_money(svc):
    uid = _uid(svc)
    svc.buy(uid, "NVDA", quantity=0.0005)  # 0,02 USD
    for _ in range(4):
        svc.sell(uid, "NVDA", quantity=0.000125)  # parça başına 0,005 USD
    assert svc.get_user(uid)["balances"]["USD"] <= 10000.0


def test_small_fx_round_trip_cannot_create_money(svc):
    uid = _uid(svc)
    before = svc.get_user(uid)["balances"]
    svc.fx_swap(uid, "TRY", 0.60)  # 0,0176 USD
    after = svc.get_user(uid)["balances"]
    assert after["TRY"] + after["USD"] * 34 <= before["TRY"] + before["USD"] * 34


def test_fx_amount_that_buys_nothing_is_rejected(svc):
    uid = _uid(svc)
    before = svc.get_user(uid)["balances"]
    with pytest.raises(PortfolioError, match="çok küçük"):
        svc.fx_swap(uid, "TRY", 0.01)
    assert svc.get_user(uid)["balances"] == before
