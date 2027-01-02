"""Herkese açık Binance piyasa verisi (anahtar ve hesap gerekmez). Ağ çağrısı yalnızca `_get_json` içindedir."""
from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

import pandas as pd

DEFAULT_FEED_URL = "https://data-api.binance.vision"
TIMEOUT = 5.0
INTERVAL_SECONDS = {"1m": 60, "5m": 300, "15m": 900, "1h": 3600, "4h": 14400, "1d": 86400}


@dataclass(frozen=True)
class Quote:
    pair: str
    bid: Decimal                # en iyi alış: piyasa satışı buradan gerçekleşir
    ask: Decimal                # en iyi satış: piyasa alışı buradan gerçekleşir
    requested_at: datetime      # veri yaşı buradan ölçülür (sunucu zaman damgası vermez)
    latency_ms: float           # isteğin gidiş-dönüş süresi; borsa içi gecikme değildir

    @property
    def mid(self) -> Decimal:
        return (self.bid + self.ask) / 2


class BinanceFeed:
    def __init__(self, base_url: str = DEFAULT_FEED_URL):
        if not base_url.startswith("https://"):
            raise ValueError("Veri adresi https:// ile başlamalıdır.")
        self.base_url = base_url.rstrip("/")

    def _get_json(self, path: str, params: dict[str, Any]) -> Any:
        url = f"{self.base_url}{path}?{urllib.parse.urlencode(params)}"
        with urllib.request.urlopen(url, timeout=TIMEOUT) as response:
            return json.load(response)

    def quote(self, pair: str) -> Quote:
        requested_at, start = datetime.now(timezone.utc), time.monotonic()
        data = self._get_json("/api/v3/ticker/bookTicker", {"symbol": pair})
        latency = (time.monotonic() - start) * 1000
        bid, ask = Decimal(data["bidPrice"]), Decimal(data["askPrice"])
        if not 0 < bid <= ask:
            raise ValueError(f"{pair} için geçersiz alış/satış fiyatı.")
        return Quote(pair, bid, ask, requested_at, round(latency, 1))

    def closed_bars(self, pair: str, interval: str, limit: int = 300, now_ms: int | None = None) -> pd.DataFrame:
        """Yalnızca kapanmış mumlar; oluşmakta olan mumdan sinyal üretilmez."""
        rows = self._get_json("/api/v3/klines", {"symbol": pair, "interval": interval, "limit": limit})
        now_ms = int(time.time() * 1000) if now_ms is None else now_ms
        closed = [r for r in rows if int(r[6]) < now_ms]
        return pd.DataFrame(
            [[float(v) for v in r[1:6]] for r in closed], columns=["Open", "High", "Low", "Close", "Volume"],
            index=pd.to_datetime([int(r[6]) for r in closed], unit="ms", utc=True),
        )

    def history(self, pair: str, interval: str, start_ms: int, now_ms: int | None = None) -> pd.DataFrame:
        """`start_ms` anından bugüne kapanmış mumlar (geçmiş testi için; 1000'lik sayfalarla)."""
        now_ms = int(time.time() * 1000) if now_ms is None else now_ms
        rows: list[list[Any]] = []
        while start_ms < now_ms:
            page = self._get_json("/api/v3/klines",
                                  {"symbol": pair, "interval": interval, "limit": 1000, "startTime": start_ms})
            rows += [r for r in page if int(r[6]) < now_ms]
            if len(page) < 1000:
                break
            start_ms = int(page[-1][6]) + 1
        return pd.DataFrame(
            [[float(v) for v in r[1:6]] for r in rows], columns=["Open", "High", "Low", "Close", "Volume"],
            index=pd.to_datetime([int(r[6]) for r in rows], unit="ms", utc=True),
        )
