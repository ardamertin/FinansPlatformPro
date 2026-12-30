"""Sanal botun `sanal_bot.jsonl` kaydından gecikme ve maliyet raporu. Yalnızca okur; ağa ve veritabanına dokunmaz.

Kullanım (proje kökünden): python scripts/bot_rapor.py [kayıt dosyası]
Yol verilmezse BOT_LOG, o da yoksa sanal_bot.jsonl okunur.
"""
from __future__ import annotations

import json
import math
import os
import statistics
import sys
from collections import Counter
from pathlib import Path

FILLED = "GERCEKLESTI"
MIN_CLOSED_TRADES = 30  # bunun altında isabet ve kâr rakamlarından sonuç çıkarılmaz


def read_events(path: Path) -> tuple[list[dict], int]:
    """Kayıttaki olaylar ve okunamayan satır sayısı (bot kapanırken yarım kalan satır olabilir)."""
    events, bad = [], 0
    with path.open(encoding="utf-8", errors="replace") as handle:
        for line in handle:
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except ValueError:
                row = None
            if isinstance(row, dict) and "kind" in row:
                events.append(row)
            else:
                bad += 1
    return events, bad


def spread(values: list[float]) -> dict | None:
    """Ortanca, %95'lik (en yakın sıra) ve en yüksek değer; ölçüm yoksa None."""
    ordered = sorted(v for v in values if v is not None)
    if not ordered:
        return None
    return {"count": len(ordered), "median": statistics.median(ordered),
            "p95": ordered[math.ceil(0.95 * len(ordered)) - 1], "max": ordered[-1]}


def summarize(events: list[dict]) -> dict:
    orders = [e for e in events if e["kind"] == "emir"]
    filled = [e for e in orders if e.get("status") == FILLED]
    errors = [e for e in events if e["kind"] == "hata"]
    last_bar = next((i for i in range(len(events) - 1, -1, -1) if events[i]["kind"] == "mum"), None)

    open_buys: dict[str, dict] = {}
    closed: list[float] = []
    for order in filled:
        if order["side"] == "AL":
            open_buys[order["symbol"]] = dict(order)
        elif order["symbol"] in open_buys:
            buy = open_buys[order["symbol"]]
            # Gerçekleşme fiyatı komisyon ve kaymayı zaten içerir.
            buy["pnl"] = buy.get("pnl", 0.0) + (order["fill_price"] - buy["fill_price"]) * order["quantity"]
            buy["sold"] = buy.get("sold", 0.0) + order["quantity"]
            # Parçalı satış, pozisyon bitince tek kapanan işlem sayılır.
            if buy["sold"] >= buy["quantity"] - 1e-9:
                closed.append(open_buys.pop(order["symbol"])["pnl"])

    return {
        "first_time": events[0].get("time") if events else None,
        "last_time": events[-1].get("time") if events else None,
        "order_status": dict(Counter(e.get("status") for e in orders)),
        "triggers": dict(Counter(e.get("trigger", "sinyal") for e in filled)),
        "fee_usd": sum(e.get("fee_usd", 0) for e in filled),
        "slippage_usd": sum(e.get("slippage_usd", 0) for e in filled),
        "spread_usd": sum(e["quantity"] * (e["ask"] - e["bid"]) / 2 for e in filled),
        "quote_latency_ms": spread([e.get("quote_latency_ms") for e in orders]),
        "order_processing_ms": spread([e.get("order_processing_ms") for e in orders]),
        "seconds_after_bar_close": spread([e.get("seconds_after_bar_close") for e in orders]),
        "closed_trades": len(closed), "winning_trades": sum(1 for p in closed if p > 0),
        "closed_pnl_usd": sum(closed),
        "errors": len(errors), "max_consecutive_errors": max((e.get("consecutive", 1) for e in errors), default=0),
        "last_bar": None if last_bar is None else events[last_bar],
        "fills_after_last_bar": 0 if last_bar is None else
        sum(1 for e in events[last_bar + 1:] if e["kind"] == "emir" and e.get("status") == FILLED),
    }


def num(value: float, digits: int = 2) -> str:
    text = f"{abs(value):,.{digits}f}".replace(",", " ").replace(".", ",").replace(" ", ".")
    return f"−{text}" if value < 0 and round(value, digits) != 0 else text


def format_report(report: dict, bad_lines: int = 0) -> str:
    lines = ["Sanal bot raporu (sanal para; yatırım tavsiyesi değildir)",
             f"Dönem (UTC): {report['first_time']} – {report['last_time']}"]

    last = report["last_bar"]
    lines.append("\nKâr/zarar (USDT, maliyetler düşülmüş)")
    if last is None:
        lines.append("  Henüz kapanan mum kaydı yok.")
    else:
        lines += [f"  Gerçekleşen: {num(last['realized_pnl_usd'])}   Açık: {num(last['unrealized_pnl_usd'])}",
                  f"  Bot toplamı: {num(last['total_pnl_usd'])}   Al-ve-tut: {num(last['buy_and_hold_pnl_usd'])}"
                  f"   Fark: {num(last['total_pnl_usd'] - last['buy_and_hold_pnl_usd'])}",
                  f"  Son mum kaydı: {last.get('time')}"]
        if last.get("unpriced_symbols"):
            lines.append(f"  Eksik: fiyatı alınamayan semboller toplamda yok: {', '.join(last['unpriced_symbols'])}")
        if report["fills_after_last_bar"]:
            lines.append(f"  Eski: bu kayıttan sonra {report['fills_after_last_bar']} emir gerçekleşti.")

    status = ", ".join(f"{k}: {v}" for k, v in sorted(report["order_status"].items(), key=str)) or "yok"
    lines += ["\nEmirler", f"  Durum: {status}"]
    if report["triggers"]:
        lines.append("  Gerçekleşenlerin tetikleyicisi: " +
                     ", ".join(f"{k}: {v}" for k, v in sorted(report["triggers"].items())))
    n = report["closed_trades"]
    if n:
        lines.append(f"  Kapanan işlem: {n}   Kârlı: {report['winning_trades']}"
                     f"   Toplam: {num(report['closed_pnl_usd'])} USDT (gerçekleşme fiyatlarından)")
    if n < MIN_CLOSED_TRADES:
        lines.append(f"  Uyarı: {n} kapanan işlem, sonuç çıkarmak için az (en az {MIN_CLOSED_TRADES}).")

    lines += ["\nTahmini maliyet (USDT; kâr/zarara zaten yansımıştır)",
              f"  Komisyon: {num(report['fee_usd'])}   Kayma: {num(report['slippage_usd'])}"
              f"   Alış-satış makası (yarısı): {num(report['spread_usd'])}",
              "\nGecikme (ortanca / %95 / en yüksek; yalnızca emir anlarında)"]
    for key, label, unit in (("quote_latency_ms", "Fiyat isteği gidiş-dönüş", "ms"),
                             ("order_processing_ms", "Emir işleme", "ms"),
                             ("seconds_after_bar_close", "Mum kapanışından fiyat isteğine", "sn")):
        stat = report[key]
        value = "ölçüm yok" if stat is None else (
            f"{num(stat['median'], 1)} / {num(stat['p95'], 1)} / {num(stat['max'], 1)} {unit} ({stat['count']} ölçüm)")
        lines.append(f"  {label}: {value}")

    lines.append(f"\nHata kaydı: {report['errors']}   En uzun ardışık hata: {report['max_consecutive_errors']}")
    if bad_lines:
        lines.append(f"Okunamayan satır: {bad_lines}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    path = Path(args[0] if args else os.environ.get("BOT_LOG", "sanal_bot.jsonl"))
    if not path.is_file():
        print(f"Kayıt dosyası bulunamadı: {path}")
        return 1
    events, bad = read_events(path)
    if not events:
        print(f"Kayıtta okunabilir olay yok: {path}")
        return 1
    print(format_report(summarize(events), bad))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # Windows konsolu "−" yazarken hata vermesin
    sys.exit(main())
