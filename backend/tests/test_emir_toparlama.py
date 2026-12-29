"""'İşleniyor' durumunda kalan emirler: durum para hareketiyle birlikte yazılır, eski kayıtlar kapatılır."""
from datetime import timedelta
from decimal import Decimal

import pytest

from backend.services.brokers import PaperBroker
from backend.services.order_service import ORDER_CLOSED, OrderService
from backend.services.portfolio_db import (
    STALE_ORDER_AGE, STALE_ORDER_MESSAGE, OrderAudit, PortfolioError, PortfolioService, _now,
)
from backend.services.risk_engine import RiskLimits


class Crash(BaseException):
    """Sürecin ansızın kapanmasını taklit eder: hiçbir hata işleyicisi yakalamaz."""


@pytest.fixture
def svc():
    return PortfolioService("sqlite://", lambda s: (100.0, "TRY"), lambda: 34.0)


@pytest.fixture
def orders(svc):
    return OrderService(svc, PaperBroker(svc), RiskLimits(Decimal("50000"), Decimal("100"), Decimal("10000")))


@pytest.fixture
def uid(svc):
    return svc.create_user("toparlayan", password="Yildiz7Kule")["id"]


def crash(*args, **kwargs):
    raise Crash


def age(svc, order_id):
    with svc._write_tx(invalidate=False) as session:
        session.get(OrderAudit, order_id).updated_at = _now() - STALE_ORDER_AGE - timedelta(seconds=1)


def only_order(svc, uid):
    [order] = svc.list_orders(uid)
    return order


def lots(svc, uid):
    return svc.holding_quantity(uid, "THYAO.IS")


def test_crash_after_money_moves_leaves_order_filled(svc, orders, uid, monkeypatch):
    monkeypatch.setattr(svc, "update_order", crash)
    with pytest.raises(Crash):
        orders.submit(uid, "THYAO.IS", "AL", quantity=5)
    assert only_order(svc, uid)["status"] == "GERCEKLESTI"
    assert lots(svc, uid) == 5


def test_crash_before_commit_is_closed_later_without_moving_money(svc, orders, uid, monkeypatch):
    before = svc.get_user(uid)["balances"]
    monkeypatch.setattr(svc, "_buy_locked", crash)
    with pytest.raises(Crash):
        orders.submit(uid, "THYAO.IS", "AL", quantity=5)
    order = only_order(svc, uid)
    assert order["status"] == "ISLENIYOR"  # henüz yeni: başka bir süreç işliyor olabilir
    age(svc, order["id"])
    order = only_order(svc, uid)
    assert (order["status"], order["result_message"]) == ("HATA", STALE_ORDER_MESSAGE)
    assert svc.get_user(uid)["balances"] == before and lots(svc, uid) == 0


def test_closed_order_cannot_move_money_afterwards(svc, orders, uid, monkeypatch):
    quotes = svc.risk_quotes

    def slow_quotes(user_id, symbol):
        rows = svc.list_orders(user_id)
        if rows:  # emir kaydı açıldı: broker'a gitmeden zaman aşımına uğrasın
            age(svc, rows[0]["id"])
            svc.recover_stale_orders(user_id)
        return quotes(user_id, symbol)

    monkeypatch.setattr(svc, "risk_quotes", slow_quotes)
    with pytest.raises(PortfolioError, match=ORDER_CLOSED):
        orders.submit(uid, "THYAO.IS", "AL", quantity=5)
    assert lots(svc, uid) == 0


def test_failed_money_movement_is_not_marked_filled(svc, orders, uid, monkeypatch):
    def fail(*args, **kwargs):
        raise PortfolioError("Yetersiz TRY bakiyesi.")

    monkeypatch.setattr(svc, "_buy_locked", fail)
    with pytest.raises(PortfolioError):
        orders.submit(uid, "THYAO.IS", "AL", quantity=5)
    assert only_order(svc, uid)["status"] == "HATA"


def test_old_pending_order_approved_now_is_not_treated_as_stale(svc, orders, uid, monkeypatch):
    svc.set_automation_level(uid, "onayli")
    order_id = orders.ai_order(uid, "THYAO.IS", {"decision": "AL", "summary": "AL"}, quantity=5)["order_id"]
    age(svc, order_id)
    monkeypatch.setattr(svc, "_buy_locked", crash)
    with pytest.raises(Crash):
        orders.approve(uid, order_id)
    assert only_order(svc, uid)["status"] == "ISLENIYOR"
