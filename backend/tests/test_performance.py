"""Portföy getirisi ↔ BIST 100 karşılaştırması: kayıtlardan geçmiş değer, veri boşlukları, gizlilik (ağsız)."""
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal as D

import pandas as pd
import pytest
from sqlalchemy import update

from backend import main
from backend.services import market_data
from backend.services.performance import (
    BENCHMARK_SYMBOL, LEDGER_BROKEN, NOT_STARTED, USDTRY_SYMBOL, CloseSeries, Ledger, LedgerEntry, compare_with_benchmark,
)
from backend.services.portfolio_db import Transaction, User, swap_note, swap_received
from backend.tests.conftest import synthetic_ohlcv
from backend.tests.test_api import NO_AUTH, client, signup  # noqa: F401  (fikstür)
from backend.tests.test_portfolio_db import PW, prices, svc  # noqa: F401  (fikstür)

MON = date(2026, 3, 2)  # pazartesi


def at(day: date, hour: int = 12) -> datetime:
    return datetime(day.year, day.month, day.day, hour, tzinfo=timezone.utc)


def d(offset: int) -> date:
    return MON + timedelta(days=offset)


def series(values: dict[int, float], until: int = 400) -> CloseSeries:
    return CloseSeries({d(i): D(str(v)) for i, v in values.items()}, d(until))


def run(ledger: Ledger, data: dict[str, CloseSeries], today: int):
    asked = {}

    def provider(symbols, since):
        asked.update(symbols=set(symbols), since=since)
        return {s: data[s] for s in symbols if s in data}

    result = compare_with_benchmark(ledger, provider, now=at(d(today)))
    result["asked"] = asked
    return result


def lines(result):
    return ([p["portfolio_return_pct"] for p in result["points"]], [p["benchmark_return_pct"] for p in result["points"]])


INDEX = series({0: 100, 1: 110, 2: 90, 3: 120, 4: 100})
RATE = series({0: 40, 1: 40, 2: 44, 3: 44, 4: 50})


def test_value_from_trades_swaps_and_closes():
    entries = [
        LedgerEntry(at(d(1)), "ALIS", "THYAO.IS", "TRY", D(1000), D(10), D(100)),
        LedgerEntry(at(d(2)), "DOVIZ_TAKASI", None, "TRY", D(440), received=D(10)),
        LedgerEntry(at(d(3)), "ALIS", "NVDA", "USD", D(50), D(1), D(50)),
        LedgerEntry(at(d(4)), "SATIS", "THYAO.IS", "TRY", D(1200), D(10), D(120)),
    ]
    # Başlangıç: 6.000 TL + 100 USD × 40 = 10.000 TL
    ledger = Ledger(at(MON), {"TRY": D(6000 - 1000 - 440 + 1200), "USD": D(60)}, entries)
    result = run(ledger, {
        BENCHMARK_SYMBOL: INDEX, USDTRY_SYMBOL: RATE,
        "THYAO.IS": series({0: 100, 1: 110, 2: 100, 3: 130, 4: 120}), "NVDA": series({0: 50, 1: 50, 2: 50, 3: 60, 4: 50}),
    }, today=5)
    portfolio, benchmark = lines(result)
    assert benchmark == [0, 10, -10, 20, 0]
    assert portfolio == [
        0.0,
        1.0,   # 5.000 + 1.100 + 100×40 = 10.100
        4.0,   # 4.560 + 1.000 + 110×44 = 10.400
        11.4,  # 4.560 + 1.300 + (60+60)×44 = 11.140
        12.6,  # 5.760 + (60+50)×50 = 11.260
    ]
    assert result["gaps"] == [] and result["message"] is None
    assert result["start_date"] == "2026-03-02" and result["end_date"] == "2026-03-06"
    assert result["asked"] == {"symbols": {BENCHMARK_SYMBOL, USDTRY_SYMBOL, "THYAO.IS", "NVDA"}, "since": MON}


CASH = Ledger(at(MON), {"TRY": D(6000), "USD": D(100)}, [])


def test_missing_symbol_close_is_a_gap_not_a_guess():
    entries = [LedgerEntry(at(d(1)), "ALIS", "THYAO.IS", "TRY", D(1000), D(10), D(100)),
               LedgerEntry(at(d(3)), "SATIS", "THYAO.IS", "TRY", D(1000), D(10), D(100))]
    ledger = Ledger(at(MON), {"TRY": D(6000), "USD": D(100)}, entries)
    # 2. gün BIST açık (endeks kapanışı var) ama hissenin kapanışı yok: önceki fiyat taşınmaz
    result = run(ledger, {BENCHMARK_SYMBOL: INDEX, USDTRY_SYMBOL: RATE, "THYAO.IS": series({1: 100})}, today=5)
    portfolio, benchmark = lines(result)
    assert portfolio[2] is None and None not in portfolio[:2] + portfolio[3:] and None not in benchmark
    assert result["gaps"] == [{"series": "portfolio", "start": "2026-03-04", "end": "2026-03-04",
                               "message": "04.03.2026: Portföy getirisi gösterilemiyor. Günlük kapanış yok: THYAO.IS."}]


def test_symbol_without_history_breaks_only_days_it_was_held():
    entries = [LedgerEntry(at(d(1)), "ALIS", "XYZ", "USD", D(50), D(1), D(50))]
    result = run(Ledger(at(MON), {"TRY": D(6000), "USD": D(50)}, entries), {BENCHMARK_SYMBOL: INDEX, USDTRY_SYMBOL: RATE}, today=5)
    assert lines(result)[0] == [0.0, None, None, None, None]
    assert result["gaps"][0]["message"].startswith("03.03.2026 – 06.03.2026: Portföy")


def test_missing_benchmark_or_rate():
    no_index = run(CASH, {USDTRY_SYMBOL: RATE}, today=5)
    assert lines(no_index)[1] == [None] * 5 and lines(no_index)[0][-1] == 10.0
    assert "BIST 100 getirisi gösterilemiyor" in no_index["gaps"][0]["message"]
    no_rate = run(CASH, {BENCHMARK_SYMBOL: INDEX}, today=5)
    assert lines(no_rate)[0] == [None] * 5 and "USD/TRY" in no_rate["gaps"][0]["message"]
    # Başlangıç kapanışı yoksa sonraki ilk kapanış "başlangıç" sayılmaz
    late = run(CASH, {BENCHMARK_SYMBOL: series({2: 90, 3: 120}), USDTRY_SYMBOL: RATE}, today=5)
    assert lines(late)[1] == [None] * 5


def test_closed_market_uses_last_close_but_only_briefly():
    # Cumartesi açılan hesap: cuma kapanışı esas alınır, hafta sonu ekseni şişirmez
    ledger = Ledger(at(d(5)), {"TRY": D(100), "USD": D(0)}, [])
    result = run(ledger, {BENCHMARK_SYMBOL: series({4: 100, 7: 105, 8: 110}), USDTRY_SYMBOL: RATE}, today=9)
    assert [p["time"] for p in result["points"]] == ["2026-03-07", "2026-03-09", "2026-03-10"]
    assert lines(result) == ([0, 0, 0], [0, 5, 10])
    long_gap = run(CASH, {BENCHMARK_SYMBOL: INDEX, USDTRY_SYMBOL: series({0: 40})}, today=9)
    assert [p is None for p in lines(long_gap)[0]] == [False] * 5 + [True] * 2  # 5 günden eski kur kullanılmaz


def test_unfetched_tail_is_a_gap():
    result = run(CASH, {BENCHMARK_SYMBOL: series({0: 100, 1: 110}, until=1), USDTRY_SYMBOL: RATE}, today=4)
    assert lines(result)[1] == [0, 10, None, None]


def test_crypto_weekend_closes_are_shown():
    entries = [LedgerEntry(at(MON), "ALIS", "BTC-USD", "USD", D(50), D(1), D(50))]
    result = run(Ledger(at(MON), {"TRY": D(0), "USD": D(50)}, entries), {
        BENCHMARK_SYMBOL: INDEX, USDTRY_SYMBOL: series({0: 40, 1: 40, 2: 40, 3: 40, 4: 40}),
        "BTC-USD": series({i: 50 + i for i in range(7)}),
    }, today=7)
    assert len(result["points"]) == 7 and lines(result)[0][-1] == 6.0


def test_split_adjusted_history_is_not_used():
    entries = [LedgerEntry(at(d(1)), "ALIS", "THYAO.IS", "TRY", D(1000), D(10), D(100))]
    ledger = Ledger(at(MON), {"TRY": D(5000), "USD": D(100)}, entries)
    halved = series({0: 50, 1: 50, 2: 50, 3: 50, 4: 50})
    result = run(ledger, {BENCHMARK_SYMBOL: INDEX, USDTRY_SYMBOL: RATE, "THYAO.IS": halved}, today=5)
    assert lines(result)[0] == [0.0, None, None, None, None] and "bölünmesi): THYAO.IS" in result["gaps"][0]["message"]
    # Bugünkü işlem kapanışla kıyaslanamaz: sert gün içi hareket geçmişi silmez
    today = Ledger(at(MON), {"TRY": D(5000), "USD": D(100)}, entries + [
        LedgerEntry(at(d(5)), "SATIS", "THYAO.IS", "TRY", D(500), D(10), D(50))])
    flat = series({i: 100 for i in range(5)})
    assert None not in lines(run(today, {BENCHMARK_SYMBOL: INDEX, USDTRY_SYMBOL: RATE, "THYAO.IS": flat}, today=5))[0]


@pytest.mark.parametrize("entries", [
    [LedgerEntry(at(d(1)), "DOVIZ_TAKASI", None, "TRY", D(440), received=None)],
    [LedgerEntry(at(d(1)), "SATIS", "THYAO.IS", "TRY", D(100), D(1), D(100))],
    [LedgerEntry(at(d(1)), "BILINMEYEN", None, "TRY", D(1))],
])
def test_broken_ledger_yields_no_portfolio_line(entries):
    result = run(Ledger(at(MON), {"TRY": D(6000), "USD": D(100)}, entries), {BENCHMARK_SYMBOL: INDEX, USDTRY_SYMBOL: RATE}, today=5)
    assert lines(result)[0] == [None] * 5 and lines(result)[1][1] == 10
    assert LEDGER_BROKEN in result["gaps"][0]["message"]


def test_first_day_has_no_close_yet():
    result = run(CASH, {}, today=0)
    assert result["points"] == [] and result["message"] == NOT_STARTED and result["asked"] == {}


# --------------------------------------------------------------------------- kayıtlar ve kapanışlar
def test_ledger_reads_trades_and_swaps_in_order(svc):  # noqa: F811
    uid = svc.create_user("defter", password=PW)["id"]
    svc.fx_swap(uid, "TRY", 42500)
    svc.buy(uid, "THYAO.IS", quantity=10)
    svc.fx_swap(uid, "USD", 100)
    svc.sell(uid, "THYAO.IS", sell_all=True)
    ledger = svc.ledger(uid)
    assert [e.kind for e in ledger.entries] == ["DOVIZ_TAKASI", "ALIS", "DOVIZ_TAKASI", "SATIS"]
    assert [e.received for e in ledger.entries] == [D("1250.00"), None, D("3400.00"), None]
    assert ledger.balances == {"TRY": D("60900.00"), "USD": D("11150.00")} and ledger.created_at.tzinfo is not None
    result = compare_with_benchmark(ledger, lambda s, since: {USDTRY_SYMBOL: CloseSeries({since: D(34)}, since)},
                                    now=ledger.created_at + timedelta(days=1))
    assert result["points"][0]["portfolio_return_pct"] == 0.0  # makassız takas ve aynı fiyattan al-sat


def test_swap_note_round_trip():
    for value, currency in ((D("1234567.89"), "TRY"), (D("0.05"), "USD")):
        assert swap_received(swap_note(value, currency)) == value
    assert swap_received(None) is None and swap_received("Kopyalama: lider") is None


def test_daily_closes_skip_unfinished_day_and_failed_symbols(monkeypatch):
    today = datetime.now(timezone.utc).date()
    periods = []

    def download(symbol, period, interval):
        periods.append(period)
        if symbol == "NVDA":
            raise ConnectionError("kapalı")
        return pd.DataFrame({"Close": [1.0, 2.0, 3.0]}, index=pd.date_range(end=today, periods=3, freq="D"))

    monkeypatch.setattr(market_data, "_download", download)
    out = market_data.get_daily_closes(["THYAO.IS", "NVDA"], today - timedelta(days=30))
    assert set(out) == {"THYAO.IS"} and out["THYAO.IS"].covered_until == today - timedelta(days=1)
    assert out["THYAO.IS"].closes == {today - timedelta(days=2): D("1.0"), today - timedelta(days=1): D("2.0")}
    market_data.get_daily_closes(["ASELS.IS"], today - timedelta(days=900))
    assert set(periods) == {"2y", "5y"}


# --------------------------------------------------------------------------- uç nokta
def test_endpoint_is_owner_only(client, monkeypatch):  # noqa: F811
    def current(symbol, period="1y", interval="1d"):
        df = synthetic_ohlcv(symbol, period, interval)
        attrs = df.attrs
        df.index = pd.date_range(end=datetime.now(timezone.utc).date(), periods=len(df), freq="D")
        df.attrs = attrs
        return df

    monkeypatch.setattr(market_data, "_download", current)
    owner, oh = signup(client, "sahip")
    _, vh = signup(client, "ziyaretci")
    assert client.post(f"/api/v1/users/{owner}/buy", json={"symbol": "THYAO.IS", "quantity": 10}, headers=oh).status_code == 200
    opened = datetime.now(timezone.utc) - timedelta(days=20)
    with main.app.state.portfolio.SessionLocal.begin() as session:
        session.execute(update(User).where(User.id == owner).values(created_at=opened))
        session.execute(update(Transaction).values(created_at=opened + timedelta(days=19)))

    url = f"/api/v1/users/{owner}/performance"
    assert client.get(url, headers=NO_AUTH).status_code == 401
    r = client.get(url, headers=vh)
    assert r.status_code == 403 and "points" not in r.json()
    body = client.get(url, headers=oh).json()
    assert body["benchmark"] == {"symbol": "XU100.IS", "name": "BIST 100"} and body["gaps"] == []
    first, last = body["points"][0], body["points"][-1]
    assert first == {"time": opened.date().isoformat(), "portfolio_return_pct": 0.0, "benchmark_return_pct": 0.0}
    assert last["portfolio_return_pct"] not in (None, 0.0) and last["time"] < datetime.now(timezone.utc).date().isoformat()
