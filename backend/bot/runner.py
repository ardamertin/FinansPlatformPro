"""Bot döngüsü: kapanan mum → sabit strateji sinyali → OrderService (risk motoru + denetim kaydı) → PaperBroker.

Alış en iyi satış fiyatından, satış en iyi alış fiyatından gerçekleşir; kayma ve komisyon gerçekleşme fiyatına
gömülür, bu yüzden portföyün kâr/zararı maliyetler düşülmüş hâlidir. Al-ve-tut karşılaştırması aynı maliyetle,
botun ilk çalıştığı andaki fiyattan sembol başına bir emir tutarı alınmış gibi hesaplanır.
"""
from __future__ import annotations

import json
import logging
import os
import secrets
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

from backend.bot.feed import DEFAULT_FEED_URL, INTERVAL_SECONDS, BinanceFeed, Quote
from backend.services.brokers import PaperBroker
from backend.services.order_service import OrderService
from backend.services.portfolio_db import PortfolioError, PortfolioService
from backend.services.risk_engine import SIDE_BUY, SIDE_SELL, RiskLimits
from backend.services.strategies import STRATEGIES

logger = logging.getLogger("sanal_bot")

BOT_USERNAME = "sanalbot"
PAIRS = {"BTC-USD": "BTCUSDT", "ETH-USD": "ETHUSDT", "SOL-USD": "SOLUSDT", "BNB-USD": "BNBUSDT"}
FX_PAIR = "USDTTRY"
MAX_QUOTE_AGE_SECONDS = 10
MAX_ATTEMPTS_PER_BAR = 3


@dataclass(frozen=True)
class BotConfig:
    # Web uygulamasının DATABASE_URL değeri bilerek okunmaz: bot kendi veritabanını kullanır.
    database_url: str = "sqlite:///sanal_bot.db"
    symbols: tuple[str, ...] = ("BTC-USD", "ETH-USD")
    interval: str = "1h"
    strategy: str = "ema_bollinger"
    order_usd: Decimal = Decimal("1000")
    fee_pct: Decimal = Decimal("0.001")        # komisyon varsayımı %0,1 (tek yön)
    slippage_pct: Decimal = Decimal("0.0005")  # kayma varsayımı %0,05 (tek yön)
    poll_seconds: float = 5.0
    log_path: Path = Path("sanal_bot.jsonl")
    state_path: Path = Path("sanal_bot_durum.json")
    feed_url: str = DEFAULT_FEED_URL

    def __post_init__(self):
        unknown = [s for s in self.symbols if s not in PAIRS]
        if unknown or not self.symbols:
            raise ValueError(f"Desteklenen semboller: {', '.join(PAIRS)}.")
        if self.interval not in INTERVAL_SECONDS:
            raise ValueError(f"Desteklenen mum aralıkları: {', '.join(INTERVAL_SECONDS)}.")
        if self.strategy not in STRATEGIES:
            raise ValueError(f"Desteklenen stratejiler: {', '.join(STRATEGIES)}.")
        if self.order_usd <= 0 or self.poll_seconds < 1:
            raise ValueError("Emir tutarı pozitif, yoklama aralığı en az 1 saniye olmalıdır.")

    @classmethod
    def from_env(cls) -> "BotConfig":
        env, d = os.environ, cls()
        return cls(
            database_url=env.get("BOT_DATABASE_URL", d.database_url),
            symbols=tuple(s.strip() for s in env.get("BOT_SYMBOLS", ",".join(d.symbols)).split(",") if s.strip()),
            interval=env.get("BOT_INTERVAL", d.interval),
            strategy=env.get("BOT_STRATEGY", d.strategy),
            order_usd=Decimal(env.get("BOT_ORDER_USD", str(d.order_usd))),
            fee_pct=Decimal(env.get("BOT_FEE_PCT", str(d.fee_pct))),
            slippage_pct=Decimal(env.get("BOT_SLIPPAGE_PCT", str(d.slippage_pct))),
            poll_seconds=float(env.get("BOT_POLL_SECONDS", d.poll_seconds)),
            log_path=Path(env.get("BOT_LOG", str(d.log_path))),
            state_path=Path(env.get("BOT_STATE", str(d.state_path))),
            feed_url=env.get("BOT_FEED_URL", d.feed_url),
        )


class SanalBot:
    def __init__(self, config: BotConfig, feed: BinanceFeed | None = None, limits: RiskLimits | None = None):
        self.config = config
        self.feed = feed or BinanceFeed(config.feed_url)
        self.quotes: dict[str, Quote] = {}
        self._pending: tuple[str, str] | None = None   # (sembol, yön): yalnızca emir sırasında dolu
        self._done_bar: dict[str, object] = {}
        self._next_bar_at: dict[str, float] = {}
        self._attempts: dict[tuple[str, object], int] = {}
        self.portfolio = PortfolioService(config.database_url, self._price, self._fx)
        self.orders = OrderService(self.portfolio, PaperBroker(self.portfolio), limits or RiskLimits.from_settings())
        self.user_id = self._ensure_user()

    # ---------------------------------------------------------------- fiyat sağlayıcı
    def _fresh(self, key: str) -> Quote:
        quote = self.quotes.get(key)
        if quote is None or (datetime.now(timezone.utc) - quote.requested_at).total_seconds() > MAX_QUOTE_AGE_SECONDS:
            raise PortfolioError("Güncel fiyat alınamadığı için emir verilemedi.", 503)
        return quote

    def _effective(self, quote: Quote, side: str) -> Decimal:
        if side == SIDE_BUY:
            return quote.ask * (1 + self.config.slippage_pct) * (1 + self.config.fee_pct)
        return quote.bid * (1 - self.config.slippage_pct) * (1 - self.config.fee_pct)

    def _price(self, symbol: str):
        """Emri verilen sembolde yönüne göre maliyetli fiyat; diğer her durumda satış (tasfiye) değeri."""
        quote = self._fresh(symbol)
        side = self._pending[1] if self._pending and self._pending[0] == symbol else SIDE_SELL
        return float(self._effective(quote, side)), "USD", {"as_of": quote.requested_at.isoformat()}

    def _fx(self) -> float:
        return float(self._fresh(FX_PAIR).mid)

    def _refresh(self, symbol: str) -> None:
        self.quotes[FX_PAIR] = self.feed.quote(FX_PAIR)
        self.quotes[symbol] = self.feed.quote(PAIRS[symbol])

    def refresh_all(self) -> None:
        """Toplamlar için bütün fiyatları tazeler; alınamayan sembol özette `unpriced_symbols` içinde görünür."""
        for symbol in self.config.symbols:
            try:
                self._refresh(symbol)
            except Exception as exc:
                self.quotes.pop(symbol, None)
                logger.warning("%s fiyatı alınamadı: %s", symbol, type(exc).__name__)

    # ---------------------------------------------------------------- hesap ve kayıt
    def _ensure_user(self) -> int:
        existing = next((u for u in self.portfolio.list_users() if u["username"] == BOT_USERNAME), None)
        if existing:
            user_id = existing["id"]
        else:  # şifre rastgeledir, saklanmaz: bot hesabıyla giriş yapılmaz
            user_id = self.portfolio.create_user(BOT_USERNAME, password="Aa1" + secrets.token_urlsafe(24))["id"]
        self.portfolio.set_automation_level(user_id, "otomatik")
        return user_id

    def _log(self, kind: str, **fields) -> None:
        row = {"time": datetime.now(timezone.utc).isoformat(), "kind": kind, **fields}
        with self.config.log_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")
        logger.info("%s %s", kind, fields)

    def _baseline(self, symbol: str) -> Decimal:
        """Al-ve-tut giriş fiyatı (maliyet dahil); ilk görülen fiyat kalıcı saklanır."""
        path = self.config.state_path
        state = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        if symbol not in state:
            state[symbol] = str(self._effective(self.quotes[symbol], SIDE_BUY))
            path.write_text(json.dumps(state), encoding="utf-8")
        return Decimal(state[symbol])

    def summary(self) -> dict:
        """Gerçekleşen + açık pozisyon K/Z (maliyetler düşülmüş) ve al-ve-tut karşılığı, USD (USDT)."""
        ledger = self.portfolio.transactions(self.user_id, limit=1_000_000)
        realized = sum((Decimal(str(t["realized_pnl"] or 0)) for t in ledger), Decimal(0))
        unrealized = hold = Decimal(0)
        for holding in self.portfolio.get_portfolio(self.user_id)["holdings"]:
            symbol = holding["symbol"]
            if symbol in self.quotes:
                liquidation = self._effective(self.quotes[symbol], SIDE_SELL)
                unrealized += (liquidation - Decimal(str(holding["avg_cost"]))) * Decimal(str(holding["quantity"]))
        for symbol in self.config.symbols:
            if symbol in self.quotes:
                entry = self._baseline(symbol)
                hold += self.config.order_usd * (self._effective(self.quotes[symbol], SIDE_SELL) / entry - 1)
        cents = Decimal("0.01")
        return {"realized_pnl_usd": float(realized.quantize(cents)), "unrealized_pnl_usd": float(unrealized.quantize(cents)),
                "total_pnl_usd": float((realized + unrealized).quantize(cents)),
                "buy_and_hold_pnl_usd": float(hold.quantize(cents)), "trades": len(ledger),
                "unpriced_symbols": [s for s in self.config.symbols if s not in self.quotes]}

    # ---------------------------------------------------------------- döngü
    def step(self, symbol: str) -> dict | None:
        """Yeni kapanan mum varsa sinyali işler; emir verildiyse emir sonucunu döner."""
        if time.time() < self._next_bar_at.get(symbol, 0):
            return None
        bars = self.feed.closed_bars(PAIRS[symbol], self.config.interval)
        if bars.empty or self._done_bar.get(symbol) == bars.index[-1]:
            return None
        bar = bars.index[-1]
        signal = STRATEGIES[self.config.strategy](bars)
        self._refresh(symbol)
        self._baseline(symbol)
        held = self.portfolio.holding_quantity(self.user_id, symbol)
        result = None
        stopped = self.portfolio.global_kill_switch()
        if not stopped and ((signal == SIDE_BUY and held == 0) or (signal == SIDE_SELL and held > 0)):
            result = self._order(symbol, signal, bar)
            if result["status"] == "HATA":
                attempts = self._attempts[(symbol, bar)] = self._attempts.get((symbol, bar), 0) + 1
                if attempts < MAX_ATTEMPTS_PER_BAR:
                    return result  # mum işlenmiş sayılmaz; sonraki turda yeniden denenir
        self._done_bar[symbol] = bar
        # Bir sonraki mum kapanmadan mum verisi yeniden istenmez.
        self._next_bar_at[symbol] = bar.timestamp() + INTERVAL_SECONDS[self.config.interval]
        self.refresh_all()
        self._log("mum", symbol=symbol, bar_close=bar.isoformat(), signal=signal, stopped=stopped, **self.summary())
        return result

    def _order(self, symbol: str, side: str, bar) -> dict:
        quote = self.quotes[symbol]
        self._pending = (symbol, side)
        start = time.monotonic()
        try:
            result = self.orders.ai_order(
                self.user_id, symbol, {"decision": side, "summary": f"Sanal bot: {self.config.strategy}, {self.config.interval} mum."},
                amount=self.config.order_usd if side == SIDE_BUY else None,
            )
        finally:
            self._pending = None
        fill = result.get("fill") or {}
        quantity = Decimal(str(fill.get("quantity", 0)))
        raw = quote.ask * (1 + self.config.slippage_pct) if side == SIDE_BUY else quote.bid * (1 - self.config.slippage_pct)
        self._log(
            "emir", symbol=symbol, side=side, status=result["status"], message=result.get("message"), bar_close=bar.isoformat(),
            bid=float(quote.bid), ask=float(quote.ask), fill_price=fill.get("price"), quantity=float(quantity),
            fee_usd=round(float(quantity * raw * self.config.fee_pct), 4),
            slippage_usd=round(float(quantity * (quote.ask if side == SIDE_BUY else quote.bid) * self.config.slippage_pct), 4),
            quote_latency_ms=quote.latency_ms, order_processing_ms=round((time.monotonic() - start) * 1000, 1),
            seconds_after_bar_close=round(quote.requested_at.timestamp() - bar.timestamp(), 1),
        )
        return result

    def run_once(self) -> None:
        error = None
        for symbol in self.config.symbols:
            try:
                self.step(symbol)
            except Exception as exc:  # bir sembolün hatası diğerlerini bekletmez
                error = exc
        if error:
            raise error

    def run(self, sleep=time.sleep) -> None:
        failures = 0
        self._log("basladi", symbols=list(self.config.symbols), interval=self.config.interval, strategy=self.config.strategy)
        while True:
            try:
                self.run_once()
                failures = 0
            except Exception as exc:  # ağ/veri hatası botu düşürmez; artan aralıkla yeniden denenir
                failures += 1
                self._log("hata", error=f"{type(exc).__name__}: {exc}", consecutive=failures)
            sleep(min(self.config.poll_seconds * 2 ** min(failures, 6), 300))
