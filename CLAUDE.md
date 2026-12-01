# Proje Anayasası — FinansCore (çalışma adı)

Bu belge, bu depoda çalışan tüm yapay zekâ ajanları (Claude Code) ve geliştiriciler için bağlayıcıdır.
Aynı kurallar `GEMINI.md` içinde de yer alır; iki dosya birbiriyle **tutarlı** tutulmalıdır.

## 1. Ürün
- Gerçek bir FinTech SaaS ürünü: yıl sonu bitirme projesi + `.com.tr` alan adında canlı yayın hedefi.
- Kurumsal mimari: katmanlı yapı, test edilebilir servisler, ortam değişkeniyle yapılandırma.

## 2. Marka adı — TEK KAYNAK KURALI
- Marka adı **yalnızca** `backend/core/config.py` içindeki `APP_NAME` değişkeninden okunur
  (varsayılan `"FinansCore"`, `APP_NAME` ortam değişkeniyle ezilebilir).
- Kodda, testlerde, arayüzde veya API metinlerinde marka adı **asla** sabit yazılmaz.
- Ön yüz marka adını `GET /api/v1/config` uç noktasından alır.
- Alan adı alındığında yalnızca `APP_NAME` / `APP_DOMAIN` değiştirilir.

## 3. Dil kuralı — %100 Türkçe
- Kullanıcıya görünen **her metin** (arayüz, hata mesajları, API `message`/`detail` alanları,
  XAI açıklamaları, anomali nedenleri, kategori ve varlık adları) kusursuz Türkçe olmalıdır
  (ç, ğ, ı, İ, ö, ş, ü karakterleri doğru kullanılır; "İ"/"ı" ayrımına dikkat).
- JSON **anahtarları** makine sözleşmesidir ve İngilizce `snake_case` kalır
  (TradingView Lightweight Charts uyumu: `time`, `open`, `high`, `low`, `close`, `volume`).
- Karar değerleri Türkçedir: `AL`, `SAT`, `TUT`. Risk profilleri: `dusuk`, `orta`, `yuksek`
  (görünen etiketleri: Düşük, Orta, Yüksek).
- FastAPI doğrulama hataları (422) özel işleyiciyle Türkçeleştirilir.

## 4. Mimari
```
backend/
  core/config.py          # Merkezî ayarlar (APP_NAME, DATABASE_URL, SECRET_KEY, önbellek, başlangıç bakiyeleri)
  core/security.py        # PIN özeti (PBKDF2-SHA256) + HMAC imzalı oturum belirteci
  core/rate_limit.py      # IP bazlı kayan pencere hız sınırlayıcı + güvenlik başlıkları (ASGI)
  main.py                 # FastAPI uygulaması, CORS, Türkçe hata işleyicileri, uç noktalar
  services/market_data.py # Piyasa verisi (yfinance) + TTL önbellek + göstergeler (EMA9/EMA21/Bollinger)
  services/ai_engine.py   # Tahmin, Monte Carlo/VaR, Isolation Forest, XAI (+ Haber Duygusu etkeni), Markowitz
  services/sentiment_engine.py # Haber/KAP duygu analizi (yfinance haberleri + RSS yedeği, TR/EN sözlük)
  services/portfolio_db.py# SQLAlchemy (SQLite/PostgreSQL havuzlu), isteğe bağlı PIN, cüzdan, FX swap, alım-satım, lig, kopyalama
  tests/                  # pytest — ağ erişimi OLMADAN sentetik veriyle çalışır
frontend/                 # Next.js (App Router, TS) + Tailwind v4 + lightweight-charts + lucide-react
  lib/api.ts              # API istemcisi + sözleşme tipleri (NEXT_PUBLIC_API_URL, varsayılan http://localhost:8000)
  components/AppContext.tsx # Marka (GET /api/v1/config), oturum, portföy, seçili varlık, bildirimler
  components/modules/     # 5 terminal modülü
```
- Ön yüzde marka adı yalnızca `useApp().appName` üzerinden kullanılır; yedek değer `lib/api.ts` → `FALLBACK_APP_NAME`.
- Servisler birbirinden bağımsızdır; `portfolio_db` fiyatları bir **fiyat sağlayıcı** fonksiyonu
  üzerinden alır (bağımlılık enjeksiyonu) — testlerde sahte sağlayıcı kullanılır.
- Piyasa verisi dış çağrıları **yalnızca** `market_data._download`, haber çağrıları **yalnızca**
  `sentiment_engine._fetch_news` üzerinden yapılır; önbellek bu katmanlardadır, testlerde ikisi de sahtelenir.
- Yeni hesapta 4–6 haneli PIN **zorunludur**. Alım-satım, FX swap ve kopyalama PIN'li hesap + `Authorization: Bearer <token>` ister; PIN'siz eski hesaplar önce PIN belirler (403).
- IP bazlı hız sınırı `core/rate_limit.py` (kayıt 3, giriş 10, işlem 30, AI 40 istek/dk → 429 Türkçe uyarı); CORS yalnızca `ALLOWED_ORIGINS` (tanımsızsa localhost:3000); tüm yanıtlarda güvenlik başlıkları.
- Para hareketleri (bakiye düşme, alım-satım, FX swap, kopyalama) yalnızca `PortfolioService._write_tx()` içinde yapılır: PostgreSQL'de `SELECT ... FOR UPDATE`, SQLite'ta süreç içi yazma kilidi; bakiye kontrolü kilidin içinde. Yeni kurulumlarda bakiye/lot için `CHECK >= 0` kısıtı vardır.
- Girdi kalkanı: istek gövdesi en fazla 64 KB (413), kullanıcı adı `^[a-zA-Z0-9_-]{3,24}$`, görünen adda HTML/JS karakteri yok, zayıf PIN (`security.is_weak_pin`) reddedilir, kayıtta bal küpü (`website`) + tek kullanımlık doğrulama sorusu (`GET /api/v1/auth/challenge`).
- `security_logs` tablosu: hatalı PIN, kilitleme, hız sınırı aşımı, bot girişimi ve yüksek tutarlı işlem; IP yalnızca HMAC özetiyle saklanır. `ENV=production` → `/docs`, `/redoc`, `/openapi.json` kapalı, health yalnızca `{"status": "ok"}`.
- Şema değişikliğinde yeni sütun `portfolio_db._ADDED_COLUMNS` listesine eklenir (eski veritabanlarına otomatik eklenir).
- Canlı yayın: `render.yaml` / `Dockerfile` + `railway.json` (arka uç), `frontend/vercel.json` (ön yüz),
  adımlar `CANLI_YAYIN_REHBERI.md` içindedir.
- Para hesapları `Decimal` ile yapılır; TRY 2, USD 2, lot miktarı 6 ondalık hassasiyettedir.
- Veritabanı `DATABASE_URL` ile seçilir (varsayılan SQLite; PostgreSQL için `postgresql+psycopg://...`).

## 5. Komutlar
```bash
# Proje kökünden
.venv/Scripts/python -m pip install -r backend/requirements.txt
.venv/Scripts/python -m pytest backend/tests -q
.venv/Scripts/python -m uvicorn backend.main:app --port 8000
npm --prefix frontend install
npm --prefix frontend run build
npm --prefix frontend run dev        # http://localhost:3000
```

## 6. Kalite kuralları
- Her yeni servis fonksiyonu için pytest testi zorunludur; testler ağa çıkmaz.
- Yatırım tavsiyesi niteliği taşımadığına dair uyarı (`disclaimer`) AI yanıtlarında yer alır.
- Gizli bilgiler (.env, anahtarlar) depoya eklenmez.
- Gereksiz açıklama yok; kod okunur, isimler açıklayıcıdır.
