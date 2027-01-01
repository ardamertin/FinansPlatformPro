"""Bot döngüsü: kapanan mum → sabit strateji sinyali → OrderService (risk motoru + denetim kaydı) → PaperBroker.

Alış en iyi satış fiyatından, satış en iyi alış fiyatından gerçekleşir; kayma ve komisyon gerçekleşme fiyatına
gömülür, bu yüzden portföyün kâr/zararı maliyetler düşülmüş hâlidir. Al-ve-tut karşılaştırması aynı maliyetle,
botun ilk çalıştığı andaki fiyattan sembol başına bir emir tutarı alınmış gibi hesaplanır.

Koruma (`guard`) her yoklamada çalışır: pozisyon başına zarar-kes ve açık pozisyon zararı dahil toplam zarar
sınırı. Sınır aşılınca pozisyonlar risk motorundan geçen emirlerle satılır, sonra acil durdurma açılır.
"""
from __future__ import annotations

import json
import logging
import os
import secrets
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import ROUND_DOWN, Decimal
from pathlib import Path
from urllib.error import HTTPError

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
MAX_BACKOFF_SECONDS = 300
RATE_LIMIT_CODES = (418, 429)     # borsa "yavaşla" diyor: bütün bot bekler
MAX_ATTEMPTS_PER_BAR = 3
CLOSE_RETRY_SECONDS = 60          # başarısız koruma satışı her yoklamada yinelenmez
MAX_SELL_PARTS = 20               # tek emir sınırını aşan pozisyon en çok bu kadar parçada satılır
STOPPED_OUT = "_zarar_kes"        # durum dosyası: sinyal AL dışına dönene kadar yeniden alınmayacak semboller
LOSS_REFERENCE = "_zarar_referansi"
LOSS_HALT = "_zarar_siniri"       # acil durdurmayı zarar sınırı açtı
STALE_BAR_RETRY_SECONDS = 60      # eski mum verisi her yoklamada yeniden istenmez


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
    stop_loss_pct: Decimal = Decimal("0.05")   # pozisyon başına zarar-kes (oran, maliyetler dahil); 0 kapatır
    max_loss_usd: Decimal = Decimal("200")     # gerçekleşen + açık toplam zarar sınırı (USDT); 0 kapatır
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
        if not 0 <= self.stop_loss_pct < 1 or self.max_loss_usd < 0:
            raise ValueError("Zarar-kes oranı 0 ile 1 arasında, toplam zarar sınırı negatif olmayan bir sayı olmalıdır.")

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
            stop_loss_pct=Decimal(env.get("BOT_STOP_LOSS_PCT", str(d.stop_loss_pct))),
            max_loss_usd=Decimal(env.get("BOT_MAX_LOSS_USD", str(d.max_loss_usd))),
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
        self._stale_bar: dict[str, object] = {}
        self._retry_close_at: dict[str, float] = {}
        self._loss_breached = False
        self._step_failures: dict[str, int] = {}
        self._step_retry_at: dict[str, float] = {}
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
        state = self._state()
        if symbol not in state:
            state[symbol] = str(self._effective(self.quotes[symbol], SIDE_BUY))
            self._save_state(**{symbol: state[symbol]})
        return Decimal(state[symbol])

    def _state(self) -> dict:
        path = self.config.state_path
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}

    def _save_state(self, **values) -> None:
        path = self.config.state_path
        temp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
        temp.write_text(json.dumps({**self._state(), **values}), encoding="utf-8")
        temp.replace(path)

    def _realized(self, ledger: list[dict]) -> Decimal:
        return sum((Decimal(str(t["realized_pnl"] or 0)) for t in ledger), Decimal(0))

    def _holdings(self) -> list[dict]:
        return self.portfolio.get_portfolio(self.user_id)["holdings"]

    def _unrealized(self, holdings: list[dict]) -> Decimal:
        """Fiyatı bilinen açık pozisyonların tasfiye değeri eksi maliyeti."""
        return sum(((self._effective(self.quotes[h["symbol"]], SIDE_SELL) - Decimal(str(h["avg_cost"])))
                    * Decimal(str(h["quantity"])) for h in holdings if h["symbol"] in self.quotes), Decimal(0))

    def summary(self) -> dict:
        """Gerçekleşen + açık pozisyon K/Z (maliyetler düşülmüş) ve al-ve-tut karşılığı, USD (USDT)."""
        ledger = self.portfolio.transactions(self.user_id, limit=1_000_000)
        realized = self._realized(ledger)
        unrealized = self._unrealized(self._holdings())
        hold = Decimal(0)
        for symbol in self.config.symbols:
            if symbol in self.quotes:
                entry = self._baseline(symbol)
                hold += self.config.order_usd * (self._effective(self.quotes[symbol], SIDE_SELL) / entry - 1)
        cents = Decimal("0.01")
        return {"realized_pnl_usd": float(realized.quantize(cents)), "unrealized_pnl_usd": float(unrealized.quantize(cents)),
                "total_pnl_usd": float((realized + unrealized).quantize(cents)),
                "buy_and_hold_pnl_usd": float(hold.quantize(cents)), "trades": len(ledger),
                "unpriced_symbols": [s for s in self.config.symbols if s not in self.quotes]}

    # ---------------------------------------------------------------- koruma
    def _held(self) -> list[str]:
        # BOT_SYMBOLS değişse bile eski açık pozisyon korumasız kalmaz.
        return [s for s in PAIRS if self.portfolio.holding_quantity(self.user_id, s) > 0]

    def guard(self) -> None:
        """Zarar-kes ve toplam zarar sınırı. Acil durdurma açıkken hiçbir emir verilmez."""
        if self.portfolio.global_kill_switch():
            return
        held = self._held()
        for symbol in held:
            try:
                self._refresh(symbol)
            except Exception as exc:
                self.quotes.pop(symbol, None)
                logger.warning("%s fiyatı alınamadı, koruma bu turda atlandı: %s", symbol, type(exc).__name__)
        priced = [s for s in held if s in self.quotes]
        if priced and self.config.stop_loss_pct:
            costs = {h["symbol"]: Decimal(str(h["avg_cost"])) for h in self._holdings()}
            for symbol in priced:
                threshold = costs[symbol] * (1 - self.config.stop_loss_pct)
                if self._effective(self.quotes[symbol], SIDE_SELL) <= threshold and self._close(symbol, "zarar_kes"):
                    self._save_state(**{STOPPED_OUT: sorted({*self._state().get(STOPPED_OUT, []), symbol})})
        self._check_total_loss()

    def _check_total_loss(self) -> None:
        self._loss_breached = False
        if not self.config.max_loss_usd:
            return
        pnl = self._realized(self.portfolio.transactions(self.user_id, limit=1_000_000))
        if self._held():
            if not any(s in self.quotes for s in self._held()):
                return
            pnl += self._unrealized(self._holdings())
        loss = Decimal(self._state().get(LOSS_REFERENCE, "0")) - pnl
        if loss < self.config.max_loss_usd:
            return
        self._loss_breached = True  # tüm satışlar bitene kadar yeni alış yok
        for symbol in self._held():
            if symbol in self.quotes:
                self._close(symbol, "zarar_siniri")
        if not self._held():
            self._save_state(**{LOSS_HALT: True})
            self.portfolio.set_global_kill_switch(True)
            self._log("zarar_siniri", loss_usd=round(float(loss), 2), limit_usd=float(self.config.max_loss_usd))

    def _close(self, symbol: str, trigger: str) -> bool:
        if time.time() < self._retry_close_at.get(symbol, 0):
            return False
        result = self._sell(symbol, trigger=trigger)
        if result["status"] == "GERCEKLESTI":
            self._retry_close_at.pop(symbol, None)
            return True
        self._retry_close_at[symbol] = time.time() + CLOSE_RETRY_SECONDS
        return False

    def resume(self) -> None:
        """Acil durdurmayı kapatır; durdurmayı zarar sınırı açtıysa sınır bugünkü K/Z'den yeniden ölçülür."""
        if self._state().get(LOSS_HALT):
            pnl = self._realized(self.portfolio.transactions(self.user_id, limit=1_000_000))
            self._save_state(**{LOSS_REFERENCE: str(pnl), LOSS_HALT: False})
        self.portfolio.set_global_kill_switch(False)

    # ---------------------------------------------------------------- döngü
    def step(self, symbol: str) -> dict | None:
        """Yeni kapanan mum varsa sinyali işler; emir verildiyse emir sonucunu döner.

        Son kapanan mum iki mum aralığından eskiyse akış geride sayılır: sinyal üretilmez.
        """
        if time.time() < self._next_bar_at.get(symbol, 0):
            return None
        bars = self.feed.closed_bars(PAIRS[symbol], self.config.interval)
        if bars.empty or self._done_bar.get(symbol) == bars.index[-1]:
            return None
        bar = bars.index[-1]
        age = time.time() - bar.timestamp()
        if age >= 2 * INTERVAL_SECONDS[self.config.interval]:
            self._next_bar_at[symbol] = time.time() + STALE_BAR_RETRY_SECONDS
            if self._stale_bar.get(symbol) != bar:
                self._stale_bar[symbol] = bar
                self._log("eski_mum", symbol=symbol, bar_close=bar.isoformat(), age_seconds=round(age))
            return None
        signal = STRATEGIES[self.config.strategy](bars)
        self._refresh(symbol)
        self._baseline(symbol)
        held = self.portfolio.holding_quantity(self.user_id, symbol)
        result = None
        stopped = self.portfolio.global_kill_switch()
        blocked = self._state().get(STOPPED_OUT, [])
        if symbol in blocked and signal != SIDE_BUY:
            self._save_state(**{STOPPED_OUT: [s for s in blocked if s != symbol]})
            blocked = []
        may_buy = symbol not in blocked and not self._loss_breached
        if not stopped and ((signal == SIDE_BUY and held == 0 and may_buy) or (signal == SIDE_SELL and held > 0)):
            result = self._order(symbol, signal, bar) if signal == SIDE_BUY else self._sell(symbol, bar)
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

    def _sell(self, symbol: str, bar=None, trigger: str = "sinyal") -> dict:
        """Pozisyonun tamamını satar. Tek emir üst tutarı satışa da uygulandığı için değeri sınırı aşan pozisyon
        parçalara bölünür; her parça risk motorundan ayrı geçer, biri gerçekleşmezse durulur."""
        value_per_unit = self._effective(self.quotes[symbol], SIDE_SELL) * self.quotes[FX_PAIR].mid
        # %0,1 pay: fiyat ve tutar yuvarlamaları parçayı sınırın üstüne taşımasın.
        part = (self.orders.limits.max_order_try * Decimal("0.999") / value_per_unit).quantize(
            Decimal("0.000001"), rounding=ROUND_DOWN)
        while True:
            held = self.portfolio.holding_quantity(self.user_id, symbol)
            # Sınır anlamsız küçükse bölünmez: tek emir gider ve risk motoru reddeder.
            split = 0 < part < held <= part * MAX_SELL_PARTS
            result = self._order(symbol, SIDE_SELL, bar, trigger, quantity=part if split else None)
            if not split or result["status"] != "GERCEKLESTI":
                return result

    def _order(self, symbol: str, side: str, bar=None, trigger: str = "sinyal", quantity: Decimal | None = None) -> dict:
        quote = self.quotes[symbol]
        self._pending = (symbol, side)
        start = time.monotonic()
        try:
            result = self.orders.ai_order(
                self.user_id, symbol, {"decision": side, "summary": self._reason(trigger)},
                quantity=quantity, amount=self.config.order_usd if side == SIDE_BUY else None,
            )
        finally:
            self._pending = None
        fill = result.get("fill") or {}
        quantity = Decimal(str(fill.get("quantity", 0)))
        raw = quote.ask * (1 + self.config.slippage_pct) if side == SIDE_BUY else quote.bid * (1 - self.config.slippage_pct)
        self._log(
            "emir", symbol=symbol, side=side, status=result["status"], message=result.get("message"),
            trigger=trigger, bar_close=bar.isoformat() if bar is not None else None,
            bid=float(quote.bid), ask=float(quote.ask), fill_price=fill.get("price"), quantity=float(quantity),
            fee_usd=round(float(quantity * raw * self.config.fee_pct), 4),
            slippage_usd=round(float(quantity * (quote.ask if side == SIDE_BUY else quote.bid) * self.config.slippage_pct), 4),
            quote_latency_ms=quote.latency_ms, order_processing_ms=round((time.monotonic() - start) * 1000, 1),
            seconds_after_bar_close=None if bar is None else round(quote.requested_at.timestamp() - bar.timestamp(), 1),
        )
        return result

    def _reason(self, trigger: str) -> str:
        if trigger == "zarar_kes":
            return "Sanal bot: pozisyon zarar-kes sınırına ulaştı."
        if trigger == "zarar_siniri":
            return "Sanal bot: toplam zarar sınırı aşıldı."
        return f"Sanal bot: {self.config.strategy}, {self.config.interval} mum."

    def run_once(self) -> None:
        error = None
        self.guard()  # koruma hata verirse bu turda yeni emir de verilmez
        for symbol in self.config.symbols:
            if time.time() < self._step_retry_at.get(symbol, 0):
                continue
            try:
                self.step(symbol)
                self._step_failures.pop(symbol, None)
            except Exception as exc:  # bir sembolün hatası diğerlerini bekletmez
                if not self._retry_symbol_later(symbol, exc):
                    error = exc
        if error:
            raise error

    def _retry_symbol_later(self, symbol: str, exc: Exception) -> bool:
        """Açık pozisyon varken yalnızca hatalı sembol bekletilir; böylece zarar-kes yoklaması seyrekleşmez.

        Pozisyon yoksa, acil durdurma açıksa veya borsa hız sınırı bildirdiyse False döner: bütün döngü bekler.
        """
        if isinstance(exc, HTTPError) and exc.code in RATE_LIMIT_CODES:
            return False
        if self.portfolio.global_kill_switch() or not self._held():
            return False
        failures = self._step_failures[symbol] = self._step_failures.get(symbol, 0) + 1
        self._step_retry_at[symbol] = time.time() + min(self.config.poll_seconds * 2 ** min(failures, 6),
                                                        MAX_BACKOFF_SECONDS)
        self._log("hata", symbol=symbol, error=f"{type(exc).__name__}: {exc}", consecutive=failures)
        return True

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
            sleep(min(self.config.poll_seconds * 2 ** min(failures, 6), MAX_BACKOFF_SECONDS))
