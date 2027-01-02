# Sanal kripto botu

Web uygulamasından ayrı bir süreçtir. Gerçek para ve borsa hesabı yoktur: yalnızca `PaperBroker`,
kendi veritabanı ve herkese açık Binance piyasa verisi (API anahtarı gerekmez).

## Ne yapar
- Kapanan her mumda sabit bir strateji (`strategies.STRATEGIES`) AL/SAT/TUT üretir. Parametre ayarlanmaz.
- Emirler `OrderService` → risk motoru → `order_audit` → `PaperBroker` yolundan geçer (`RISK_*` sınırları geçerli).
- Alış en iyi satış, satış en iyi alış fiyatından; üstüne kayma %0,05 ve komisyon %0,1 (tek yön, varsayım).
- Sembol başına en fazla bir pozisyon; açığa satış yok. Mum başına en fazla 3 emir denemesi.
- **Büyük pozisyon satışı:** tek emir üst tutarı (`RISK_MAX_ORDER_TRY`) yalnızca alışlarda uygulanır; bot
  pozisyonu değeri ne olursa olsun tek emirde satar.
- **Zarar-kes:** her yoklamada (mum beklenmez) pozisyonun satış değeri maliyetin %5 altına inerse satılır.
  Strateji sinyali AL dışına dönene kadar o sembol yeniden alınmaz.
- **Toplam zarar sınırı:** gerçekleşen + açık zarar 200 USDT'ye ulaşırsa pozisyonlar satılır ve acil durdurma
  açılır. `devam` sınırı o andaki K/Z'den yeniden başlatır. Satış başarısızsa 60 sn sonra yeniden denenir;
  o sırada yeni alış yapılmaz.

**Kâr beklemeyin.** Bu stratejilerin al-ve-tut'u geçtiği gösterilmedi. Fiyat sabitken bir al-sat turu
maliyetler yüzünden yaklaşık %0,3 kaybettirir. Bot, bunu canlı veriyle ölçmek içindir.

## Komutlar
```bash
python -m backend.bot              # çalıştır
python -m backend.bot durum        # K/Z, al-ve-tut karşılaştırması, acil durdurma
python -m backend.bot durdur       # acil durdurma: yeni emir yok; açık pozisyonlar KAPATILMAZ, zarar-kes çalışmaz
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
| `BOT_STOP_LOSS_PCT` | `0.05` (oran; `0` kapatır) |
| `BOT_MAX_LOSS_USD` | `200` (`0` kapatır) |
| `BOT_POLL_SECONDS` | `5` |
| `BOT_DATABASE_URL` | `sqlite:///sanal_bot.db` (`DATABASE_URL` bilerek okunmaz) |
| `BOT_LOG`, `BOT_STATE` | `sanal_bot.jsonl`, `sanal_bot_durum.json` |
| `BOT_FEED_URL` | `https://data-api.binance.vision` |

## Kayıtlar
`sanal_bot.jsonl`, satır başına bir olay:
- `emir`: alış/satış fiyatı, gerçekleşme fiyatı, komisyon, kayma, `quote_latency_ms`, `order_processing_ms`,
  `seconds_after_bar_close`.
- `zarar_siniri`: sınır aşıldı, acil durdurma açıldı.
- `mum`: sinyal, gerçekleşen ve açık K/Z (maliyet düşülmüş, USDT), al-ve-tut K/Z (aynı emir tutarı, aynı maliyet).
- `eski_mum`: son kapanan mum iki mum aralığından eski (veri akışı geride). Sinyal üretilmez, mum verisi 60 sn sonra
  yeniden istenir; zarar-kes güncel alış/satış fiyatıyla çalışmaya devam eder.
- `hata`: ağ/veri hatası (bot en çok 5 dakikaya çıkan aralıklarla yeniden dener).

Özet rapor (yalnızca kaydı okur): `python scripts/bot_rapor.py [kayıt dosyası]`; sunucuda `.venv/bin/python` ile.
Kâr/zarar ve al-ve-tut farkını, kapanan işlemleri, komisyon/kayma/makas maliyetini ve gecikmenin ortanca, %95 ve
en yüksek değerini yazar. 30'dan az kapanan işlemde sonuç çıkarılmaması için uyarır.

`quote_latency_ms` yalnızca sunucunuzdan yapılan HTTP isteğinin gidiş-dönüş süresidir. Veri saniyede değil,
yoklama aralığında (5 sn) sorulur; milisaniye hızında işlem yapan bir sistem değildir.

## Geçmiş veride karşılaştırma
`python scripts/bot_gecmis_test.py` (sunucuda `.venv/bin/python` ile) son 730 günün Binance mumlarında 3 stratejiyi
4 aralıkta, komisyon, kayma ve zarar-kes ile dener; emir vermez, dosya yazmaz. Ayar ilk %70'lik dönemde seçilir,
son %30'da sınanır. Alış-satış makası ve toplam zarar sınırı modellenmez; zarar-kes mumun en düşük fiyatıyla
yaklaşık hesaplanır.

## Sınırlar
- Zarar-kes ve toplam sınır borsada bekleyen emir değildir: bot 5 saniyede bir bakar. Ani düşüşte, bot kapalıyken
  veya veri alınamazken zarar eşiği aşabilir. Bu eşiklerin getiriyi artırdığı ölçülmedi.
- Risk motorunun günlük zarar sınırı (`RISK_MAX_DAILY_LOSS_TRY`) yine yalnızca gerçekleşen zararı sayar.
- `BOT_SYMBOLS`'tan çıkarılan sembol K/Z ve al-ve-tut toplamında kalır (açık pozisyonu varsa zarar-kes de sürer);
  strateji sinyaliyle artık alınıp satılmaz.
- USDT, USD sayılır; TL karşılığı `USDTTRY` kurundan hesaplanır.
- Açık pozisyon varken bir sembolün verisi alınamazsa yalnızca o sembol artan aralıkla (en çok 5 dk) bekletilir; zarar-kes
  yoklaması sürer.
- Borsa hız sınırı (429/418) bildirirse (zarar-kes yoklaması dahil) bot o turda başka istek göndermez ve artan
  aralıkla, yanıtta daha uzun bir `Retry-After` varsa o kadar bekler. Bu sürede zarar-kes de çalışmaz.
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
