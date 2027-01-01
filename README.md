# FinansPlatformPro

Türkçe arayüzlü, web tabanlı piyasa takip, analiz ve **sanal parayla** alım-satım platformu. BIST ve ABD hisseleri, endeksler, emtia, döviz ve kripto varlıkları tek ekranda izlenir; model sinyalleri gerekçeleriyle birlikte gösterilir. Bitirme projesi olarak geliştirilmektedir.

**Canlı adres:** <https://finans-platform-pro.vercel.app> (içerik üyelik gerektirir)

> [!WARNING]
> **Yatırım tavsiyesi değildir.** Buradaki sinyal, tahmin, geriye dönük test ve portföy önerileri yalnızca eğitim ve araştırma amaçlıdır. Gerçek para ve gerçek aracı kurum bağlantısı yoktur; bütün emirler sanal bakiyeyle simüle edilir. Veriler gecikmeli veya hatalı olabilir; geçmiş sonuçlar geleceği göstermez.

## Özellikler

| Modül | Ne yapar |
|---|---|
| **Canlı Piyasa** | Mum grafiği (EMA9, EMA21, Bollinger bantları), anomali tespiti, etkenlerine ayrılmış AL/SAT/TUT sinyali, Monte Carlo risk konisi ve VaR, haber duygu analizi |
| **Isı Haritası** | Varlıkların günlük değişimi ve deneysel sinyal radarı |
| **Alım-Satım** | TL ve dolar kasasıyla sanal alım-satım, döviz takası, açık pozisyonlar ve işlem geçmişi |
| **İşlem Merkezi** | Otomasyon seviyesi (öneri, onaylı, otomatik), onay bekleyen emirler, acil durdurma ve emir denetim kaydı |
| **Strateji Testi** | EMA + Bollinger stratejisinin komisyon ve fiyat kayması dahil geriye dönük testi, al-tut ile karşılaştırma |
| **Model Karnesi** | Yön sinyallerinin, stratejilerin ve VaR tahmininin geçmiş veride ölçülmüş isabeti |
| **Markowitz** | Seçilen varlıklar, bütçe ve risk profiline göre portföy dağılımı |
| **Yatırımcı Ligi** | Üyelerin getiri sıralaması ve portföy kopyalama |

Ayrıca:

- **Portföyüm ve BIST 100:** hesap açılışından bu yana getiri karşılaştırması; eksik veri doldurulmaz, nedeni yazılır.
- **Risk kuralları:** alışlarda tek emir tutarı ile tek sembol payı ve günlük gerçekleşen zarar sınırı.
- **Güvenlik:** üyelik duvarı, güçlü şifre kuralı, PBKDF2 şifre özeti, IP bazlı hız sınırı, isteğe bağlı Google reCAPTCHA v2.
- **Dayanıklılık:** sağlayıcı yanıt vermezse son alınan fiyat "eski" olarak işaretlenip gösterilir; emirlerde kullanılmaz.
- **Kişiselleştirme:** Altın ve Neon temaları, avatar galerisi, fotoğraf yükleme, mobil görünüm.

## Kullanılan teknolojiler

- **Arka uç:** Python 3.12, FastAPI, Pydantic, SQLAlchemy, pandas, NumPy, SciPy, scikit-learn
- **Ön yüz:** Next.js 15 (App Router), React 19, TypeScript, Tailwind CSS 4, Lightweight Charts, Lucide, DiceBear
- **Veritabanı:** yerelde SQLite, canlıda PostgreSQL
- **Veri kaynakları:** Yahoo Finance (`yfinance`), Binance herkese açık API'si, haberler için RSS yedeği
- **Test ve CI:** pytest, Node.js test çalıştırıcısı, Playwright, GitHub Actions
- **Yayın:** ön yüz Vercel; arka uç için Render ve Railway yapılandırmaları

## Klasör yapısı

```
backend/
  main.py            FastAPI uygulaması ve uç noktalar
  core/              Ayarlar, güvenlik, önbellek, hız sınırı
  services/          Piyasa verisi, model motoru, duygu analizi, portföy, risk, emir, backtest
    brokers/         Broker arayüzü ve sanal broker (PaperBroker)
  data/              Model Karnesi verisi
  tests/             pytest testleri (ağa çıkmaz)
frontend/
  app/               Sayfa, yerleşim ve temalar
  components/        Arayüz bileşenleri, grafikler ve terminal modülleri
  lib/               API istemcisi, yardımcılar ve birim testleri
  e2e/               Playwright duman testi
  public/            Avatar görselleri
scripts/             Toplu backtest ve model doğruluğu araştırma betikleri
docs/                Yol haritası ve devir belgeleri
.github/workflows/   CI
```

## Yerelde çalıştırma

Gerekenler: Python 3.12, Node.js 22 ve Git. Komutlar Windows (PowerShell) içindir; macOS/Linux'ta `.venv/Scripts/python` yerine `.venv/bin/python` yazın.

```powershell
git clone https://github.com/ardamertin/FinansPlatformPro.git
cd FinansPlatformPro
python -m venv .venv
.venv/Scripts/python -m pip install -r backend/requirements-dev.txt
npm --prefix frontend install
```

Arka uç (<http://localhost:8000>, API belgeleri `/docs`):

```powershell
.venv/Scripts/python -m uvicorn backend.main:app --port 8000
```

Ön yüz, ayrı bir terminalde (<http://localhost:3000>):

```powershell
npm --prefix frontend run dev
```

Yerelde ek ayar gerekmez: veritabanı olarak `backend/finans.db` (SQLite) kendiliğinden oluşturulur. `SECRET_KEY` tanımlı değilse her açılışta yenisi üretilir, bu yüzden arka uç yeniden başlayınca oturumlar kapanır. Başlıca ortam değişkenleri [`.env.example`](.env.example) ve [`frontend/.env.example`](frontend/.env.example) içinde açıklanır; gerçek anahtarları depoya eklemeyin.

## Testler

```powershell
.venv/Scripts/python -m pytest backend/tests -q    # arka uç
npm --prefix frontend test                         # ön yüz birim testleri
npm --prefix frontend run build                    # derleme
npm --prefix frontend run test:e2e                 # duman testi (önce derleme gerekir)
```

Duman testinden önce bir kez `frontend` klasöründe `npx playwright install chromium` çalıştırın. PostgreSQL kilit testleri `TEST_POSTGRES_URL` tanımlı değilse atlanır; CI'da çalışır.

## Belgeler

- [Canlı yayın rehberi](CANLI_YAYIN_REHBERI.md)
- [Yol haritası](docs/YOL_HARITASI.md)
- [Devir notu](DEVIR_NOTU.md)
- [Geliştirme kuralları](CLAUDE.md)
