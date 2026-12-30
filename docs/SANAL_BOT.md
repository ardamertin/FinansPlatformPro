# Sanal kripto botu

Web uygulamasından ayrı bir süreçtir. Gerçek para ve borsa hesabı yoktur: yalnızca `PaperBroker`,
kendi veritabanı ve herkese açık Binance piyasa verisi (API anahtarı gerekmez).

## Ne yapar
- Kapanan her mumda sabit bir strateji (`strategies.STRATEGIES`) AL/SAT/TUT üretir. Parametre ayarlanmaz.
- Emirler `OrderService` → risk motoru → `order_audit` → `PaperBroker` yolundan geçer (`RISK_*` sınırları geçerli).
- Alış en iyi satış, satış en iyi alış fiyatından; üstüne kayma %0,05 ve komisyon %0,1 (tek yön, varsayım).
- Sembol başına en fazla bir pozisyon; açığa satış yok. Mum başına en fazla 3 emir denemesi.

**Kâr beklemeyin.** Bu stratejilerin al-ve-tut'u geçtiği gösterilmedi. Fiyat sabitken bir al-sat turu
maliyetler yüzünden yaklaşık %0,3 kaybettirir. Bot, bunu canlı veriyle ölçmek içindir.

## Komutlar
```bash
python -m backend.bot              # çalıştır
python -m backend.bot durum        # K/Z, al-ve-tut karşılaştırması, acil durdurma
python -m backend.bot durdur       # acil durdurma: yeni emir yok; açık pozisyonlar KAPATILMAZ
python -m backend.bot devam
```
Komutlar, botla aynı klasörde ve aynı ortam değişkenleriyle çalıştırılmalıdır.

| Değişken | Varsayılan |
|---|---|
| `BOT_SYMBOLS` | `BTC-USD,ETH-USD` (ayrıca SOL-USD, BNB-USD) |
| `BOT_INTERVAL` | `1h` (1m, 5m, 15m, 1h, 4h, 1d) |
| `BOT_STRATEGY` | `ema_bollinger` (sma200_trend, rsi_reversion) |
| `BOT_ORDER_USD` | `1000` |
| `BOT_FEE_PCT` / `BOT_SLIPPAGE_PCT` | `0.001` / `0.0005` (oran; 0.001 = %0,1) |
| `BOT_POLL_SECONDS` | `5` |
| `BOT_DATABASE_URL` | `sqlite:///sanal_bot.db` (`DATABASE_URL` bilerek okunmaz) |
| `BOT_LOG`, `BOT_STATE` | `sanal_bot.jsonl`, `sanal_bot_durum.json` |
| `BOT_FEED_URL` | `https://data-api.binance.vision` |

## Kayıtlar
`sanal_bot.jsonl`, satır başına bir olay:
- `emir`: alış/satış fiyatı, gerçekleşme fiyatı, komisyon, kayma, `quote_latency_ms`, `order_processing_ms`,
  `seconds_after_bar_close`.
- `mum`: sinyal, gerçekleşen ve açık K/Z (maliyet düşülmüş, USDT), al-ve-tut K/Z (aynı emir tutarı, aynı maliyet).
- `hata`: ağ/veri hatası (bot en çok 5 dakikaya çıkan aralıklarla yeniden dener).

Özet rapor (yalnızca kaydı okur): `python scripts/bot_rapor.py [kayıt dosyası]`; sunucuda `.venv/bin/python` ile.
Kâr/zarar ve al-ve-tut farkını, kapanan işlemleri, komisyon/kayma/makas maliyetini ve gecikmenin ortanca, %95 ve
en yüksek değerini yazar. 30'dan az kapanan işlemde sonuç çıkarılmaması için uyarır.

`quote_latency_ms` yalnızca sunucunuzdan yapılan HTTP isteğinin gidiş-dönüş süresidir. Veri saniyede değil,
yoklama aralığında (5 sn) sorulur; milisaniye hızında işlem yapan bir sistem değildir.

## Sınırlar
- Günlük zarar sınırı yalnızca **gerçekleşen** zararı sayar; açık pozisyon zararı botu durdurmaz. Zarar-kes yok.
- USDT, USD sayılır; TL karşılığı `USDTTRY` kurundan hesaplanır.
- Komisyon ve kayma fiyata gömülüdür; emir defteri derinliği modellenmez.
- Gerçek Binance verisiyle henüz denenmedi (geliştirme ortamında adres engelliydi); testler sahte veriyle.

## Oracle sunucusunda kurulum (Ubuntu)
Python 3.12 veya üstü gerekir (Ubuntu 24.04). Adımlar PR `main`e birleştirildikten sonra geçerlidir; sunucuda henüz denenmedi.

```bash
# 1) Veri adresine erişimi denetle; 200 beklenir. 451 alırsanız bu bölgeden Binance kullanılamaz: atlatmaya çalışmayın.
curl -s -o /dev/null -w '%{http_code}\n' 'https://data-api.binance.vision/api/v3/ticker/bookTicker?symbol=BTCUSDT'

# 2) Kurulum
sudo apt update && sudo apt install -y python3-venv git
sudo useradd --system --create-home --home-dir /opt/sanalbot sanalbot
sudo -u sanalbot -H git clone https://github.com/ardamertin/FinansPlatformPro.git /opt/sanalbot/app
sudo chmod 755 /opt/sanalbot
cd /opt/sanalbot/app
sudo -u sanalbot -H python3 -m venv .venv
sudo -u sanalbot -H .venv/bin/pip install -r backend/requirements.txt

# 3) Servis
sudo tee /etc/systemd/system/sanalbot.service >/dev/null <<'UNIT'
[Unit]
Description=Sanal kripto botu (PaperBroker)
Wants=network-online.target
After=network-online.target

[Service]
User=sanalbot
WorkingDirectory=/opt/sanalbot/app
Environment=PYTHONUNBUFFERED=1
# Ayarlar: Environment=BOT_INTERVAL=1h
ExecStart=/opt/sanalbot/app/.venv/bin/python -m backend.bot
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
UNIT
sudo systemctl daemon-reload
sudo systemctl enable --now sanalbot

# Günlük kullanım
journalctl -u sanalbot -f
cd /opt/sanalbot/app && sudo -u sanalbot .venv/bin/python -m backend.bot durum
cd /opt/sanalbot/app && sudo -u sanalbot .venv/bin/python -m backend.bot durdur
```
Depo özelse `git clone` kimlik ister; salt okunur bir deploy anahtarı kullanın. Bot port açmaz.
`sanal_bot.jsonl` sürekli büyür; saatlik mumda yavaştır, kısa aralıkta ara sıra arşivleyin.
