# Devir Notu (29.12.2026)

Yeni oturum buradan başlasın. Bağlayıcı kurallar `CLAUDE.md`, işlerin tam listesi `docs/YOL_HARITASI.md` içindedir.
`docs/DEVIR.md` 23.12.2026 tarihli önceki nottur; durum bilgisinde bu dosya geçerlidir.

## Projenin durumu
- `main`: `fe48eb0` (#52 VaR iyileştirmesi birleşti). Açık iş: haftalık yön tahmini araştırması, dal `yon-tahmini-haftalik` ([#53](https://github.com/ardamertin/FinansPlatformPro/pull/53)).
- `main` üzerindeki son CI: arka uç testleri, ön yüz testleri ve derleme, Playwright duman testi yeşil. Üçü de birleştirme için zorunludur.
- Engellemeyen `pip-audit` işi kırmızı; tek pakette tek açık bildiriyor: `pillow 13.0.0` (CVE-2026-137940), düzeltilmiş sürüm bildirmiyor. #36'daki incelemeye göre avatar kodu etkilenmiyor.
- Ürün demo modunda (`TRADING_MODE=demo`): yalnızca `PaperBroker` var, gerçek para yok.

## Yapılanlar
- Broker arayüzü, risk motoru, otomasyon seviyeleri, emir denetim kaydı ve İşlem Merkezi (aşama 1–2).
- Strateji motoru, backtest, Model Karnesi ve VaR doğruluk ölçümü (aşama 3).
- VaR iyileştirmesi (#52, birleşti): filtrelenmiş tarihsel simülasyon; kilitli son 2 yılda %95 ihlal %8,54 → %5,42, %99 ihlal %3,33 → %1,46. Kriptoda düzelme yok (96 gözlemde 11 → 13 ihlal). Ayrıntı: `docs/VAR_IYILESTIRME.md`.
- Risk kontrolü bakiye kilidinin içinde (#45); onay bekleyen emir yalnızca bir kez işlenir (#46).
- "Portföyüm ve BIST 100" getiri grafiği (#47).
- Güvenlik ve dayanıklılık: IP hız sınırı, şifre değişince eski oturumların kapanması, veri hatalarında geri çekilme, kalıcı son fiyat, portföy gizliliği.
- Temalar, avatarlar, profil sayfası, mobil sekmeler; CI'da PostgreSQL kilit testleri ve duman testi.

- Haftalık yön tahmini (`yon-tahmini-haftalik`): 4 aday, kilitli test başarısız (dengeli isabet %50,4; al-tut'un gerisinde). Ayrıntı: `docs/YON_TAHMINI.md`.

## Kalanlar
Sırayı Arda belirler:
- Sanal al-sat botu için canlı kripto akışı: bulut çalışma ortamında `api.exchange.coinbase.com`, `ws-feed.exchange.coinbase.com`, `api.btcturk.com`, `ws-feed-pro.btcturk.com` izinli olmalı (şu an engelli; `api.binance.com` 451 döndürüyor). Günlük veri (yfinance) 29.12.2026'da erişilebiliyordu.
- Aşama 4: sanal parayla otomatik işlem ve izleme (yalnızca `PaperBroker`).
- Aşama 5: günlük zarar sınırına açık pozisyon zararını katmak; gerçek broker adaptörü. Her madde Arda'nın onayını ister.
- Aşama 6: `next@16` yükseltmesi (kırıcı ana sürüm).

Küçük işler:
- Emir `ISLENIYOR` durumundayken sunucu kapanırsa kayıt o durumda kalır; toparlama yok.
- Düzeltilmiş Pillow çıkınca `backend/requirements.txt` yükseltilecek.
- Ön yüz CSP'si yalnızca rapor modunda; zorlamaya geçiş Arda'nın onayını ister.
- Backtest komisyon/kayma değerleri ön yüzde elle yansıtılıyor (`frontend/lib/backtest.ts` içindeki TODO).
- Kripto VaR'ı hâlâ riski az gösteriyor. Son 2 yıl artık kullanıldı: yeni bir yöntem denenirse kanıt için yeni dönem verisi gerekir.

## `main` dışında duran yerel işler
İlk iki satır 24.12.2026'da GitHub'a yedeklendi, diğerleri yalnızca yerelde; Arda karar verene kadar hiçbiri silinmemeli.

| Kopya | Ne var | Not |
|---|---|---|
| `C:/Dev/FinansPlatformPro` | `mobil-ve-durum` dalında commit edilmemiş 3 değişik + 2 yeni dosya (`AppContext.tsx`, `api.ts`, `hooks.ts`, `dataStatus.ts`, `dataStatus.test.mjs`) | Aynı konu #32 ile farklı bir uygulamayla birleşti; buradaki sürüm `main`'dekinden farklı. Yedeği: `yedek-mobil-ve-durum` dalı (`e07ec3d`) |
| `C:/Dev/FinansPlatformPro` | `yedek-2c259ac` dalında `main`'e girmemiş 1 commit | 09.12 tarihli eski arayüz (Obsidian & Gold tema); birebir hâli `main`'de yok. Aynı adlı dal GitHub'a push edildi |
| `C:/Dev/FinansPlatformPro` | Yerel `backend/finans.db`, `reports/`, `docs/RAPOR.md` | `.gitignore` kapsamında |
| Masaüstü (yerel) `FinansPlatformPro` | 1 stash: `.claude/launch.json` | Yalnızca yerel başlatma ayarı |
| Masaüstü (yerel) `FinansPlatformPro` | İzlenmeyen `FinansAIProjesi/` klasörü | Kendi deposu (`FinansAI`) olan eski proje; içinde commit edilmemiş 4 değişik dosya ve izlenmeyen dosyalar var |
| Masaüstü (OneDrive) `FinansPlatformPro` | İzlenmeyen `AGENTS.md`; yerel `reports/` | `AGENTS.md`, `CLAUDE.md`'nin eski sürümünün Codex uyarlaması |

Yerel `main` dalları geridedir; işe başlamadan önce `git pull --ff-only` yapın.

## Sanal kripto botu (29.12.2026)
- Dal `sanal-kripto-botu`: `backend/bot/`, anlık Binance alış/satış fiyatı, maliyetli K/Z ve al-ve-tut kaydı, acil durdurma. Kurulum ve sınırlar: `docs/SANAL_BOT.md`.
- Gerçek veriyle denenmedi: bulut ortamında `data-api.binance.vision` engelli. İzin verilmeli ya da bot sunucuda denenmeli.
- Kalan: WebSocket akışı (şu an 5 sn yoklama), açık pozisyon zararında durma/zarar-kes, web arayüzünde izleme.

## Çalıştırma adımları
Proje kökünden, Windows (CI: Python 3.12, Node 22):

```bash
git checkout main && git pull --ff-only
python -m venv .venv                       # yalnızca ilk kurulumda
.venv/Scripts/python -m pip install -r backend/requirements-dev.txt
npm --prefix frontend install

.venv/Scripts/python -m uvicorn backend.main:app --port 8000
npm --prefix frontend run dev              # ayrı terminalde; http://localhost:3000
```

Testler:

```bash
.venv/Scripts/python -m pytest backend/tests -q
npm --prefix frontend test
npm --prefix frontend run build
npm --prefix frontend run test:e2e         # önce build; ilk sefer frontend içinde: npx playwright install chromium
```

- Ayar örnekleri `.env.example` ve `frontend/.env.example` içindedir. `DATABASE_URL` tanımlı değilse yerel SQLite kullanılır.
- Gerçek anahtar ve şifreler depoya veya bu nota yazılmaz.
- Canlı yayın: `CANLI_YAYIN_REHBERI.md`.

## Bot raporu (30.12.2026)
- Dal `bot-rapor` ([#57](https://github.com/ardamertin/FinansPlatformPro/pull/57)): `scripts/bot_rapor.py`, `sanal_bot.jsonl` kaydından maliyetli K/Z, al-ve-tut farkı ve gecikme özeti. Sunucuda birkaç hafta çalıştırınca bunu kullanın. #55 ve #56'dan bağımsız.
- Bu ortamda `data-api.binance.vision`, `api.exchange.coinbase.com`, `api.btcturk.com` hâlâ engelli; yfinance adresi 429 döndürdü.

## Çalışma kuralları
- Her iş güncel `main`'den ayrı dalda ve PR ile yapılır; `main`'e doğrudan push, force push ve `git add -A` yok.
- PR yalnızca Arda sohbette `merge <numara>` yazınca birleştirilir; dal silinmez.
- Canlı ortam değişkenlerine, anahtarlara ve gerçek broker'a dokunulmaz.
