"""Onay bekleyen emir yalnızca bir kez işlenir: eşzamanlı onay/onay ve onay/iptal çakışmaları.

SQLite ve PostgreSQL (`TEST_POSTGRES_URL`) ile çalışır. Yarış belirlenimcidir: istekler emri "onay bekliyor" olarak
okuduktan sonra araya girilir."""
import threading

import pytest

from backend.services.portfolio_db import PortfolioError
from backend.tests.test_postgresql_kilit import services  # noqa: F401 (fixture)
from backend.tests.test_risk_kilidi import desks, new_user  # noqa: F401 (fixture)
from backend.tests.test_zero_trust import run_parallel

SIGNAL = {"decision": "AL", "summary": "Test sinyali"}


@pytest.fixture
def pending(desks):  # noqa: F811
    """(kullanıcı, onay bekleyen 10.000 TL'lik alış emri)"""
    uid = new_user(desks[0])
    desks[0].portfolio.set_automation_level(uid, "onayli")
    return uid, desks[0].ai_order(uid, "THYAO.IS", SIGNAL, amount=10_000)["order_id"]


def after_read(desk, monkeypatch, action):
    """`desk` emri okuyup fiyatlamaya geçtiğinde (durum yazılmadan önce) `action` çalışır."""
    original = desk.price_order

    def hooked(*args, **kwargs):
        action()
        return original(*args, **kwargs)

    monkeypatch.setattr(desk, "price_order", hooked)


def assert_state(desk, uid, order_id, status, fills):
    svc = desk.portfolio
    assert svc.get_order(uid, order_id)["status"] == status
    assert len(svc.transactions(uid)) == fills
    assert svc.holding_quantity(uid, "THYAO.IS") == 100 * fills
    assert svc.get_user(uid)["balances"]["TRY"] == 100_000 - 10_000 * fills


def test_two_simultaneous_approvals_fill_once(desks, pending, monkeypatch):  # noqa: F811
    uid, order_id = pending
    gate = threading.Barrier(2, timeout=10)
    for desk in desks:
        after_read(desk, monkeypatch, gate.wait)
    ok, errors = run_parallel(lambda i: desks[i].approve(uid, order_id), n=2)
    assert_state(desks[0], uid, order_id, "GERCEKLESTI", 1)
    assert len(ok) == 1 and len(errors) == 1
    assert errors[0].status_code == 409 and "Yalnızca onay bekleyen" in errors[0].message


def test_cancel_during_approval_wins(desks, pending, monkeypatch):  # noqa: F811
    first, second = desks
    uid, order_id = pending
    after_read(first, monkeypatch, lambda: second.cancel(uid, order_id))
    with pytest.raises(PortfolioError, match="İptal edildi") as err:
        first.approve(uid, order_id)
    assert err.value.status_code == 409
    assert_state(first, uid, order_id, "IPTAL", 0)


def test_failed_approval_does_not_overwrite_cancel(desks, pending, monkeypatch):  # noqa: F811
    """Fiyat hatası ya da risk reddi, araya giren iptalin üzerine yazmaz."""
    first, second = desks
    uid, order_id = pending

    def cancel_then_fail():
        second.cancel(uid, order_id)
        raise PortfolioError("fiyat yok", 503)

    after_read(first, monkeypatch, cancel_then_fail)
    with pytest.raises(PortfolioError):
        first.approve(uid, order_id)
    assert_state(first, uid, order_id, "IPTAL", 0)


def test_risk_rejection_does_not_overwrite_cancel(desks, pending, monkeypatch):  # noqa: F811
    first, second = desks
    uid, order_id = pending

    def cancel_then_stop():
        second.cancel(uid, order_id)
        second.portfolio.set_user_kill_switch(uid, True)

    after_read(first, monkeypatch, cancel_then_stop)
    with pytest.raises(PortfolioError):
        first.approve(uid, order_id)
    assert_state(first, uid, order_id, "IPTAL", 0)


def test_approval_during_cancel_wins(desks, pending, monkeypatch):  # noqa: F811
    """İptal emri okuduktan sonra onay gerçekleşirse kayıt "iptal" görünmez; iptal isteği 409 alır."""
    first, second = desks
    uid, order_id = pending
    svc = second.portfolio
    original = svc.get_order

    def approve_after_read(*args):
        record = original(*args)
        monkeypatch.setattr(svc, "get_order", original)
        first.approve(uid, order_id)
        return record

    monkeypatch.setattr(svc, "get_order", approve_after_read)
    with pytest.raises(PortfolioError, match="zaten gerçekleşti") as err:
        second.cancel(uid, order_id)
    assert err.value.status_code == 409
    assert_state(first, uid, order_id, "GERCEKLESTI", 1)


def test_parallel_approvals_and_cancels_have_single_winner(desks, pending):  # noqa: F811
    uid, order_id = pending
    ok, errors = run_parallel(
        lambda i: (desks[i // 2 % 2].approve if i % 2 else desks[i // 2 % 2].cancel)(uid, order_id), n=12)
    status = desks[0].portfolio.get_order(uid, order_id)["status"]
    assert status in ("GERCEKLESTI", "IPTAL")
    assert_state(desks[0], uid, order_id, status, 1 if status == "GERCEKLESTI" else 0)
    assert len(ok) == 1 and all(e.status_code == 409 for e in errors)


def test_only_owner_can_claim_order(desks, pending):  # noqa: F811
    uid, order_id = pending
    stranger = new_user(desks[0], "yabanci")
    for action in (desks[0].approve, desks[0].cancel):
        with pytest.raises(PortfolioError, match="bulunamadı"):
            action(stranger, order_id)
    assert_state(desks[0], uid, order_id, "ONAY_BEKLIYOR", 0)
