# Proje Anayasası — FinansCore (çalışma adı)

Bu belge, bu depoda çalışan Gemini ajanları ve geliştiriciler için bağlayıcıdır.
`CLAUDE.md` ile birebir aynı kuralları içerir; birinde yapılan değişiklik diğerine de yansıtılmalıdır.

## 1. Ürün
- Gerçek bir FinTech SaaS ürünü: yıl sonu bitirme projesi + `.com.tr` alan adında canlı yayın hedefi.
- Kurumsal mimari: katmanlı yapı, test edilebilir servisler, ortam değişkeniyle yapılandırma.

## 2. Marka adı — TEK KAYNAK KURALI
- Marka adı **yalnızca** `backend/core/config.py` içindeki `APP_NAME` değişkeninden okunur
  (varsayılan `"FinansCore"`, `APP_NAME` ortam değişkeniyle ezilebilir).
- Kodda, testlerde, arayüzde veya API metinlerinde marka adı **asla** sabit yazılmaz.
- Ön yüz marka adını `GET /api/v1/config` uç noktasından alır.

## 3. Dil kuralı — %100 Türkçe
- Kullanıcıya görünen her metin kusursuz Türkçedir (ç, ğ, ı, İ, ö, ş, ü).
- JSON anahtarları İngilizce `snake_case` makine sözleşmesidir
  (Lightweight Charts: `time`, `open`, `high`, `low`, `close`, `volume`).
- Kararlar: `AL` / `SAT` / `TUT`. Risk profilleri: `dusuk` / `orta` / `yuksek`.
- 422 doğrulama hataları Türkçeleştirilir.

## 4. Mimari
- `backend/core/config.py` — merkezî ayarlar
- `backend/core/security.py` — PIN özeti (PBKDF2-SHA256) + HMAC imzalı oturum belirteci
- `backend/core/rate_limit.py` — IP bazlı hız sınırlayıcı + güvenlik başlıkları
- `backend/main.py` — FastAPI, CORS, Türkçe hata işleyicileri
- `backend/services/market_data.py` — yfinance + TTL önbellek + EMA9/EMA21/Bollinger
- `backend/services/ai_engine.py` — tahmin, Monte Carlo/VaR, Isolation Forest, XAI, Markowitz
- `backend/services/sentiment_engine.py` — haber/KAP duygu analizi (yfinance + RSS yedeği, TR/EN sözlük); XAI'de "Haber Duygusu" etkeni
- `backend/services/portfolio_db.py` — SQLAlchemy (SQLite/PostgreSQL havuzlu), isteğe bağlı PIN, FX swap, alım-satım, lig, kopyalama
- `backend/tests/` — ağ erişimi olmadan pytest
- `frontend/` — Next.js (App Router, TS) + Tailwind v4 + lightweight-charts; marka yalnızca `useApp().appName`, yedek değer `lib/api.ts` → `FALLBACK_APP_NAME`
- Dış çağrılar yalnızca `market_data._download` (piyasa) ve `sentiment_engine._fetch_news` (haber) üzerinden; para hesapları `Decimal` ile.
- Yeni hesapta 4–6 haneli PIN **zorunludur**. Alım-satım, FX swap ve kopyalama PIN'li hesap + `Authorization: Bearer <token>` ister; PIN'siz eski hesaplar önce PIN belirler (403).
- IP bazlı hız sınırı `core/rate_limit.py` (kayıt 3, giriş 10, işlem 30, AI 40 istek/dk → 429 Türkçe uyarı); CORS yalnızca `ALLOWED_ORIGINS` (tanımsızsa localhost:3000); tüm yanıtlarda güvenlik başlıkları.
- Para hareketleri (bakiye düşme, alım-satım, FX swap, kopyalama) yalnızca `PortfolioService._write_tx()` içinde yapılır: PostgreSQL'de `SELECT ... FOR UPDATE`, SQLite'ta süreç içi yazma kilidi; bakiye kontrolü kilidin içinde. Yeni kurulumlarda bakiye/lot için `CHECK >= 0` kısıtı vardır.
- Girdi kalkanı: istek gövdesi en fazla 64 KB (413), kullanıcı adı `^[a-zA-Z0-9_-]{3,24}$`, görünen adda HTML/JS karakteri yok, zayıf PIN (`security.is_weak_pin`) reddedilir, kayıtta bal küpü (`website`) + tek kullanımlık doğrulama sorusu (`GET /api/v1/auth/challenge`).
- `security_logs` tablosu: hatalı PIN, kilitleme, hız sınırı aşımı, bot girişimi ve yüksek tutarlı işlem; IP yalnızca HMAC özetiyle saklanır. `ENV=production` → `/docs`, `/redoc`, `/openapi.json` kapalı, health yalnızca `{"status": "ok"}`.
- Yeni sütunlar `portfolio_db._ADDED_COLUMNS` ile eski veritabanlarına otomatik eklenir.
- Canlı yayın: `render.yaml` / `Dockerfile` + `railway.json`, `frontend/vercel.json`; adımlar `CANLI_YAYIN_REHBERI.md`.

## 5. Komutlar
```bash
.venv/Scripts/python -m pip install -r backend/requirements.txt
.venv/Scripts/python -m pytest backend/tests -q
.venv/Scripts/python -m uvicorn backend.main:app --port 8000
npm --prefix frontend install
npm --prefix frontend run build
npm --prefix frontend run dev        # http://localhost:3000
```

## 6. Kalite kuralları
- Her servis fonksiyonu test edilir; testler ağa çıkmaz.
- AI yanıtlarında yatırım tavsiyesi olmadığına dair `disclaimer` bulunur.
- Gizli bilgiler depoya eklenmez.
