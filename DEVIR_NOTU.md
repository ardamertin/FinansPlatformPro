# Devir Notu (29.12.2026)

Yeni oturum buradan başlasın. Bağlayıcı kurallar `CLAUDE.md`, işlerin tam listesi `docs/YOL_HARITASI.md` içindedir.
`docs/DEVIR.md` 23.12.2026 tarihli önceki nottur; durum bilgisinde bu dosya geçerlidir.

## Projenin durumu
- `main`: `1649ba9` (#53 haftalık yön tahmini ve #54 sanal bot birleşti). Açık iş: bot zarar-kes ve toplam zarar sınırı, dal `bot-zarar-kes` ([#55](https://github.com/ardamertin/FinansPlatformPro/pull/55)).
- `main` üzerindeki son CI: arka uç testleri, ön yüz testleri ve derleme, Playwright duman testi yeşil. Üçü de birleştirme için zorunludur.
- Engellemeyen `pip-audit` işi kırmızı; tek pakette tek açık bildiriyor: `pillow 13.0.0` (CVE-2026-137940), düzeltilmiş sürüm bildirmiyor. #36'daki incelemeye göre avatar kodu etkilenmiyor.
- Ürün demo modunda (`TRADING_MODE=demo`): yalnızca `PaperBroker` var, gerçek para yok.

## Yapılanlar
- Broker arayüzü, risk motoru, otomasyon seviyeleri, emir denetim kaydı ve İşlem Merkezi (aşama 1–2).
- Strateji motoru, backtest, Model Karnesi ve VaR doğruluk ölçümü (aşama 3).
- Bot veri hatası (01.01.2027, dal `bot-hata-bekleme`, [#63](https://github.com/ardamertin/FinansPlatformPro/pull/63)): bir sembolün verisi alınamayınca zarar-kes yoklaması 5 dakikaya seyrekleşiyordu; düzeltildi. Kalan: koruma yoklamasında alınan 429 bekletilmiyor.
- VaR iyileştirmesi (#52, birleşti): filtrelenmiş tarihsel simülasyon; kilitli son 2 yılda %95 ihlal %8,54 → %5,42, %99 ihlal %3,33 → %1,46. Kriptoda düzelme yok (96 gözlemde 11 → 13 ihlal). Ayrıntı: `docs/VAR_IYILESTIRME.md`.
- Risk kontrolü bakiye kilidinin içinde (#45); onay bekleyen emir yalnızca bir kez işlenir (#46).
- "Portföyüm ve BIST 100" getiri grafiği (#47).
- Güvenlik ve dayanıklılık: IP hız sınırı, şifre değişince eski oturumların kapanması, veri hatalarında geri çekilme, kalıcı son fiyat, portföy gizliliği.
- Temalar, avatarlar, profil sayfası, mobil sekmeler; CI'da PostgreSQL kilit testleri ve duman testi.

- Haftalık yön tahmini (`yon-tahmini-haftalik`): 4 aday, kilitli test başarısız (dengeli isabet %50,4; al-tut'un gerisinde). Ayrıntı: `docs/YON_TAHMINI.md`.
- Haber duygusu (01.01.2027, dal `duygu-olumsuz-fiil`): "yükselemedi", "onaylamadı" gibi olumsuz fiiller olumlu, "bulut tabanlı" olumsuz sayılıyordu; düzeltildi. Yalnızca örnek cümlelerle test edildi; tahmin isabetine etkisi ölçülmedi.

- Kuruş yuvarlama açığı (31.12.2026, dal `yuvarlama-acigi`): küçük alış bedelsiz kalıyor, parçalı satış ve takas para üretiyordu; alış yukarı, satış ve takas aşağı yuvarlanıyor. Geçmiş kayıtlar değiştirilmedi.

## Kalanlar
Sırayı Arda belirler:
- Botu gerçek veriyle denemek için bulut çalışma ortamında `data-api.binance.vision` izinli olmalı (29.12.2026'da engelli).
- Aşama 4: sanal parayla otomatik işlem ve izleme (yalnızca `PaperBroker`).
- Aşama 5: günlük zarar sınırına açık pozisyon zararını katmak; gerçek broker adaptörü. Her madde Arda'nın onayını ister.
- Aşama 6: `next@16` yükseltmesi (kırıcı ana sürüm).

Küçük işler:
- `ISLENIYOR` durumunda kalan emir toparlaması: dal `emir-toparlama` (30.12.2026), PR açık. #55'ten bağımsız.
- Düzeltilmiş Pillow çıkınca `backend/requirements.txt` yükseltilecek.
- Ön yüz CSP'si yalnızca rapor modunda; zorlamaya geçiş Arda'nın onayını ister.
- Backtest komisyon/kayma artık API yanıtından (`costs_pct`) okunuyor (dal `backtest-maliyet`, 30.12.2026).
- Kripto VaR'ı hâlâ riski az gösteriyor. Son 2 yıl artık kullanıldı: yeni bir yöntem denenirse kanıt için yeni dönem verisi gerekir.
- Onay anında fiyat/kur alınamazsa (503) emir artık `HATA` olmuyor, onay bekliyor (01.01.2027, dal `emir-onay-gecici-hata`). Onay alındıktan sonra, gerçekleştirme sırasındaki hata hâlâ `HATA` yazar.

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
- Dal `bot-zarar-kes`: pozisyon başına %5 zarar-kes ve açık zarar dahil 200 USDT toplam sınır (aşılınca sat + acil durdurma). Yalnızca sahte veriyle test edildi.
- Kalan: WebSocket akışı (şu an 5 sn yoklama), web arayüzünde izleme.

## Bot: eski mum koruması (31.12.2026)
- Dal `bot-eski-mum` ([#60](https://github.com/ardamertin/FinansPlatformPro/pull/60)): mum akışı takılırsa bot eski sinyalle emir vermez (`eski_mum` kaydı). #59'dan bağımsız. Yalnızca sahte veriyle test edildi.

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

## Botta parçalı satış (31.12.2026)
- `main`: `083f3b2`; #55–#58 birleşti. Yukarıdaki "PR açık" notları eskidir.
- Dal `bot-parcali-satis` ([#59](https://github.com/ardamertin/FinansPlatformPro/pull/59)): tek emir üst tutarı satışa da uygulandığı için, TL değeri sınırı aşan bot pozisyonu satılamıyordu (sinyal, zarar-kes ve toplam sınır satışları `REDDEDILDI`). Bot artık en çok 20 parçada satar; her parça risk motorundan geçer; `bot_rapor.py` parçaları tek işlem sayar. 646 test geçti, 27 atlandı (yalnızca sahte veri).
- Arda'nın kararı: aynı sınır web uygulamasında da satışlara uygulanıyor (kullanıcı kendisi bölmek zorunda). Risk kuralı değiştirilmedi; satışlar sınırdan muaf tutulsun mu?
- Bu ortamda `data-api.binance.vision`, `api.exchange.coinbase.com`, `api.btcturk.com`, `stooq.com`, `fred.stlouisfed.org` engelli; Yahoo 429. Gerçek veriyle ölçüm yapılamadı.


## Satışlar tek emir sınırından muaf (01.01.2027)
- `main`: `944d32c`; #59–#64 birleşti.
- Dal `satis-limit-muafiyeti`: Arda'nın kararıyla `RISK_MAX_ORDER_TRY` yalnızca alışlarda uygulanır (web ve bot); #59'daki parçalı satış kaldırıldı. Acil durdurma satışları yine engeller.

## Botta hız sınırı beklemesi (02.01.2027)
- `main`: `7500652`; #65 birleşti. Açık PR yoktu.
- Dal `bot-koruma-429`: zarar-kes yoklamasında alınan 429/418 artık bütün botu bekletiyor (eskiden 5 sn'de bir
  yeniden soruyordu); `Retry-After` daha uzunsa ona uyuluyor. Bekleme sırasında zarar-kes çalışmaz.
  682 test geçti, 27 atlandı (yalnızca sahte veri).
- `data-api.binance.vision` bu ortamda hâlâ engelli; bot gerçek veriyle denenmedi.

## Botta çıkarılan sembol K/Z'den düşüyordu (02.01.2027)
- Dal `bot-kz-cikarilan-sembol`, [#66](https://github.com/ardamertin/FinansPlatformPro/pull/66) üzerine kuruldu: **önce #66 birleşmeli**.
- `BOT_SYMBOLS`'tan çıkarılan sembolün açık pozisyonu `durum` çıktısında (ve acil durdurma sonrası yeniden başlatmada)
  K/Z'ye uyarısız girmiyordu; al-ve-tut da o sembolü atıyordu. Artık ikisi de izlenmiş bütün sembolleri sayıyor.
- 685 test geçti, 27 atlandı (yalnızca sahte veri).
