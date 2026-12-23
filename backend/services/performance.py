"""Portföyün geçmiş getirisi: işlem kayıtları + günlük kapanışlar, BIST 100 ile karşılaştırmalı (saf hesap).

Kapanışı bilinmeyen gün için değer üretilmez: nokta boş (None) kalır ve nedeni `gaps` içinde Türkçe yazılır.
İşlem yapılmayan günlerde (hafta sonu, tatil) piyasanın son kapanışı geçerlidir; bu süre `_max_carry` ile sınırlıdır.
Gün sınırı UTC'dir: günlük mumlar (kripto dahil) UTC gününe göre kapanır; bitmemiş günün mumu kapanış sayılmaz.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Any, Callable, Iterable

BENCHMARK_SYMBOL = "XU100.IS"
BENCHMARK_NAME = "BIST 100"
USDTRY_SYMBOL = "USDTRY=X"
BIST_SUFFIX = ".IS"
BIST_MAX_CARRY_DAYS = 10    # en uzun bayram kapanışı hafta sonlarıyla birlikte
OTHER_MAX_CARRY_DAYS = 5    # döviz, ABD, emtia: uzun hafta sonu
PRICE_MISMATCH = Decimal("0.25")  # işlem fiyatı kapanıştan bundan çok saparsa geçmiş, lotla uyumsuzdur (ör. bölünme)

LEDGER_BROKEN = "İşlem kayıtları eksik veya okunamıyor; geçmiş değer hesaplanamadı."
NOT_STARTED = "Karşılaştırma, hesabınızın açıldığı günün kapanışı oluştuktan sonra (en erken yarın) başlar."
NOTE = ("Getiriler TL cinsindendir ve hesabın açıldığı günün kapanışına göre hesaplanır; başlangıçtaki dolar o günkü kurla "
        "değerlenir. Bu nedenle son değer, başlangıçtaki doları bugünkü kurla değerleyen \"Toplam getiri\"den farklı olabilir. "
        "Piyasanın kapalı olduğu günlerde son kapanış geçerlidir; bugünün henüz kesinleşmemiş fiyatı grafiğe girmez.")


@dataclass(frozen=True)
class LedgerEntry:
    at: datetime
    kind: str  # ALIS | SATIS | DOVIZ_TAKASI
    symbol: str | None
    currency: str
    amount: Decimal
    quantity: Decimal | None = None
    price: Decimal | None = None
    received: Decimal | None = None  # döviz takasında karşı cüzdana giren tutar (okunamadıysa None)


@dataclass(frozen=True)
class Ledger:
    created_at: datetime
    balances: dict[str, Decimal]  # bugünkü nakit; başlangıç bakiyesi kayıtlardan geriye doğru bulunur
    entries: list[LedgerEntry]    # eskiden yeniye


@dataclass(frozen=True)
class CloseSeries:
    closes: dict[date, Decimal] = field(default_factory=dict)
    covered_until: date = date.min  # bu günden sonrası için veri alınmadı


CloseProvider = Callable[[Iterable[str], date], dict[str, CloseSeries]]  # alınamayan sembol sözlükte yer almaz


class LedgerError(Exception):
    """Kayıtlardan tutarlı bir geçmiş kurulamıyor."""


def _day(moment: datetime) -> date:
    return moment.astimezone(timezone.utc).date()


def _cash_flows(entry: LedgerEntry) -> dict[str, Decimal]:
    if entry.kind == "ALIS":
        return {entry.currency: -entry.amount}
    if entry.kind == "SATIS":
        return {entry.currency: entry.amount}
    if entry.kind == "DOVIZ_TAKASI" and entry.received is not None:
        return {entry.currency: -entry.amount, "USD" if entry.currency == "TRY" else "TRY": entry.received}
    raise LedgerError(entry.kind)


@dataclass(frozen=True)
class _State:
    cash: dict[str, Decimal]
    holdings: dict[str, tuple[Decimal, str]]  # sembol -> (lot, para birimi)


def _replay(ledger: Ledger, days: list[date]) -> tuple[dict[str, Decimal], list[_State]]:
    """Başlangıç bakiyesi ve her günün SONUNDAKİ nakit + lotlar."""
    cash = {c: ledger.balances.get(c, Decimal(0)) for c in ("TRY", "USD")}
    for entry in ledger.entries:
        for currency, flow in _cash_flows(entry).items():
            cash[currency] -= flow
    opening = dict(cash)
    if min(opening.values()) < 0 or sum(opening.values()) <= 0:
        raise LedgerError("başlangıç bakiyesi")

    holdings: dict[str, tuple[Decimal, str]] = {}
    states, index = [], 0
    for day in days:
        while index < len(ledger.entries) and _day(ledger.entries[index].at) <= day:
            entry = ledger.entries[index]
            index += 1
            for currency, flow in _cash_flows(entry).items():
                cash[currency] += flow
            if entry.symbol is not None:
                if entry.quantity is None:
                    raise LedgerError("lot")
                held = holdings.get(entry.symbol, (Decimal(0), entry.currency))[0]
                held += entry.quantity if entry.kind == "ALIS" else -entry.quantity
                if held < 0:
                    raise LedgerError("lot")
                holdings[entry.symbol] = (held, entry.currency)
                if held == 0:
                    del holdings[entry.symbol]
            if min(cash.values()) < 0:
                raise LedgerError("nakit")
        states.append(_State(dict(cash), dict(holdings)))
    return opening, states


class _Closes:
    def __init__(self, series: dict[str, CloseSeries]):
        self.series = series
        # BIST'te seans yapıldığı bilinen günler: o gün kapanışı olmayan BIST sembolü tatil değil, veri boşluğudur
        self.bist_days = {d for sym, s in series.items() if sym.endswith(BIST_SUFFIX) for d in s.closes}

    def on(self, symbol: str, day: date) -> Decimal | None:
        series = self.series.get(symbol)
        if series is None or day > series.covered_until:
            return None
        is_bist = symbol.endswith(BIST_SUFFIX)
        for back in range((BIST_MAX_CARRY_DAYS if is_bist else OTHER_MAX_CARRY_DAYS) + 1):
            current = day - timedelta(days=back)
            close = series.closes.get(current)
            if close is not None:
                return close
            if is_bist and current in self.bist_days:
                return None
        return None


def _mismatched(ledger: Ledger, closes: _Closes, end: date) -> set[str]:
    """İşlem fiyatı ne o günün ne önceki günün kapanışına yakınsa, sağlayıcı geçmişi sonradan düzeltmiştir (bölünme,
    bedelsiz); eski lotla çarpmak yanlış değer üretir."""
    bad = set()
    for entry in ledger.entries:
        day = _day(entry.at)
        if entry.symbol is None or not entry.price or day > end:  # bugünün kapanışı yok: karşılaştırılamaz
            continue
        near = [c for c in (closes.on(entry.symbol, day), closes.on(entry.symbol, day - timedelta(days=1))) if c]
        if near and all(abs(entry.price / c - 1) > PRICE_MISMATCH for c in near):
            bad.add(entry.symbol)
    return bad


def _pct(value: Decimal, base: Decimal) -> float:
    return round(float((value / base - 1) * 100), 4) + 0.0


def _fmt_range(start: date, end: date) -> str:
    return f"{start:%d.%m.%Y}" if start == end else f"{start:%d.%m.%Y} – {end:%d.%m.%Y}"


def _gaps(series: str, label: str, days: list[date], reasons: list[str | None]) -> list[dict[str, Any]]:
    """Aynı nedenle boş kalan ardışık günler tek satırda birleşir."""
    rows: list[dict[str, Any]] = []
    previous = None
    for day, reason in zip(days, reasons):
        if reason is not None:
            if reason != previous:
                rows.append({"series": series, "start": day, "end": day, "reason": reason})
            rows[-1]["end"] = day
        previous = reason
    return [{"series": series, "start": r["start"].isoformat(), "end": r["end"].isoformat(),
             "message": f"{_fmt_range(r['start'], r['end'])}: {label} gösterilemiyor. {r['reason']}"} for r in rows]


def _axis(start: date, end: date, closes: _Closes, symbols: set[str]) -> list[date]:
    """Hafta içi günler + tutulan bir varlığın (kripto) kapanışı olan hafta sonu günleri + başlangıç günü."""
    weekend = {d for sym in symbols if sym in closes.series for d in closes.series[sym].closes if d.weekday() >= 5}
    days = (start + timedelta(days=i) for i in range((end - start).days + 1))
    return [d for d in days if d == start or d.weekday() < 5 or d in weekend]


def compare_with_benchmark(ledger: Ledger, provider: CloseProvider, now: datetime | None = None) -> dict[str, Any]:
    start = _day(ledger.created_at)
    end = _day(now or datetime.now(timezone.utc)) - timedelta(days=1)
    result: dict[str, Any] = {
        "start_date": start.isoformat(), "end_date": None, "benchmark": {"symbol": BENCHMARK_SYMBOL, "name": BENCHMARK_NAME},
        "points": [], "gaps": [], "message": None, "note": NOTE,
    }
    if end < start:
        return {**result, "message": NOT_STARTED}
    result["end_date"] = end.isoformat()

    traded = {e.symbol for e in ledger.entries if e.symbol}
    closes = _Closes(provider({BENCHMARK_SYMBOL, USDTRY_SYMBOL, *traded}, start))
    days = _axis(start, end, closes, traded)

    benchmark_base = closes.on(BENCHMARK_SYMBOL, start)
    benchmark: list[float | None] = []
    benchmark_reasons: list[str | None] = []
    for day in days:
        close = closes.on(BENCHMARK_SYMBOL, day)
        ok = benchmark_base is not None and close is not None
        benchmark.append(_pct(close, benchmark_base) if ok else None)
        benchmark_reasons.append(None if ok else "Başlangıç gününün kapanışı yok." if benchmark_base is None
                                 else "Günlük kapanış yok.")

    portfolio, portfolio_reasons = _portfolio_returns(ledger, closes, days)
    result["points"] = [{"time": d.isoformat(), "portfolio_return_pct": p, "benchmark_return_pct": b}
                        for d, p, b in zip(days, portfolio, benchmark)]
    result["gaps"] = (_gaps("portfolio", "Portföy getirisi", days, portfolio_reasons)
                      + _gaps("benchmark", f"{BENCHMARK_NAME} getirisi", days, benchmark_reasons))
    return result


def _portfolio_returns(ledger: Ledger, closes: _Closes, days: list[date]) -> tuple[list[float | None], list[str | None]]:
    def unavailable(reason: str) -> tuple[list[float | None], list[str | None]]:
        return [None] * len(days), [reason] * len(days)

    try:
        opening, states = _replay(ledger, days)
    except LedgerError:
        return unavailable(LEDGER_BROKEN)
    opening_rate = closes.on(USDTRY_SYMBOL, days[0]) if opening["USD"] else Decimal(1)
    if opening_rate is None:
        return unavailable("Başlangıç gününün USD/TRY kapanışı yok.")
    base = opening["TRY"] + opening["USD"] * opening_rate
    mismatched = _mismatched(ledger, closes, days[-1])

    values: list[float | None] = []
    reasons: list[str | None] = []
    for day, state in zip(days, states):
        totals: dict[str, Decimal] = defaultdict(Decimal, state.cash)
        missing, uneven = [], []
        for symbol, (quantity, currency) in sorted(state.holdings.items()):
            close = closes.on(symbol, day)
            if symbol in mismatched:
                uneven.append(symbol)
            elif close is None:
                missing.append(symbol)
            else:
                totals[currency] += quantity * close
        rate = closes.on(USDTRY_SYMBOL, day) if totals["USD"] or any(c == "USD" for _, c in state.holdings.values()) else Decimal(1)
        if rate is None:
            missing.append("USD/TRY")
        parts = []
        if missing:
            parts.append(f"Günlük kapanış yok: {', '.join(missing)}.")
        if uneven:
            parts.append(f"Fiyat geçmişi işlem fiyatıyla uyuşmuyor (ör. hisse bölünmesi): {', '.join(uneven)}.")
        reasons.append(" ".join(parts) or None)
        values.append(None if parts else _pct(totals["TRY"] + totals["USD"] * rate, base))
    return values, reasons
