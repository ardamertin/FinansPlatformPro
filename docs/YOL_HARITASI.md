# Yol Haritası

Durumlar: **bekliyor** · **devam** · **PR açık** · **bitti**
Her görev sonunda ilgili satırın durumu ve "Not" sütunu güncellenir (bkz. `CLAUDE.md` → Devir düzeni).

| # | Aşama | Durum | Not |
|---|-------|-------|-----|
| 1 | Broker altyapısı: broker arayüzü, PaperBroker, risk motoru, otomasyon seviyeleri, emir denetim kaydı | bitti | [#2](https://github.com/ardamertin/FinansPlatformPro/pull/2) 2026-12-09'da merge edildi; canlıda `TRADING_MODE=demo` |
| 2 | İşlem Merkezi arayüzü: emir verme, otomasyon seviyesi, acil durdurma, emir geçmişi ve onay bekleyen emirler | bitti | [#5](https://github.com/ardamertin/FinansPlatformPro/pull/5) ve [#6](https://github.com/ardamertin/FinansPlatformPro/pull/6) merge edildi |
| 3 | Strateji motoru ve geriye dönük test (backtest) | bitti | Çekirdek motor [#9](https://github.com/ardamertin/FinansPlatformPro/pull/9) ve düzeltmeler [#10](https://github.com/ardamertin/FinansPlatformPro/pull/10) merge edildi; `GET /api/v1/backtest` uç noktası [#11](https://github.com/ardamertin/FinansPlatformPro/pull/11) ve arayüz hazırlığı [#12](https://github.com/ardamertin/FinansPlatformPro/pull/12) merge edildi; "Strateji Testi" arayüzü (`BacktestPanel`) [#13](https://github.com/ardamertin/FinansPlatformPro/pull/13) merge edildi, iyileştirmeler [#14](https://github.com/ardamertin/FinansPlatformPro/pull/14) merge edildi; toplu test araştırması (`backend/services/strategies.py` + `scripts/toplu_backtest.py`, 19 sabit varlık × 3 strateji, yarı dönem kırılımı; rapor `reports/` altında, depoya girmez) [#15](https://github.com/ardamertin/FinansPlatformPro/pull/15) merge edildi; ölçüm doğruluğu araştırması (ısınmalı `eval_start`, nakit getirisi varsayımı, ek 10 ABD hissesiyle yanlılık azaltma, varlık + zaman bloğu bootstrap'ı) ve AI tahmin doğruluk karnesi (`scripts/ai_dogruluk.py`, walk-forward) [#17](https://github.com/ardamertin/FinansPlatformPro/pull/17) merge edildi |
| 4 | Sanal parayla otomatik işlem ve izleme | bekliyor | 1 ve 3'e dayanır; yalnızca PaperBroker |
| 5 | Gerçek para öncesi zorunlular (aşağıda) | devam | Her madde insan onayı ister; ilk madde bitti, diğerleri bekliyor |
| 6 | `npm audit` açıkları ve Next.js sürüm yükseltmesi | bekliyor | Önerilen düzeltme `next@16` (kırıcı ana sürüm) |

## 5. aşama — gerçek para öncesi zorunlular
- [x] Risk kontrolünü bakiye kilidinin (`_write_tx`) içine almak; eşzamanlı emirlerin limitleri birlikte aşmasını önlemek. [#45](https://github.com/ardamertin/FinansPlatformPro/pull/45) merge edildi (`d22e227`); dal `claude/nifty-edison-u52o00`.
- [ ] Günlük zarar sınırına gerçekleşmemiş (açık pozisyon) zararı katmak.
- [ ] Gerçek broker adaptörü (`brokers.LIVE_BROKERS`); anahtarlar yalnızca ortam değişkeninde, depoda asla.

## Yol haritası dışındaki açık işler
| İş | Durum | Not |
|----|-------|-----|
| Denetim düzeltmesi: X-Forwarded-For sahteciliğiyle IP hız sınırını atlatma | bitti | [#27](https://github.com/ardamertin/FinansPlatformPro/pull/27) merge edildi (`3afbd36`); `ClientIPMiddleware`, `TRUSTED_PROXY_HOPS=1`; iki cihazlı IP testi Arda tarafından yapıldı, ayar doğru |
| Dayanıklı oturum doğrulaması, Euro dönüşümü, avatar kategori adları | bitti | [#1](https://github.com/ardamertin/FinansPlatformPro/pull/1) 2026-12-09'da merge edildi |
| Devir düzeni (yol haritası, yerel görev/rapor dosyaları, ajan kuralları) | bitti | [#3](https://github.com/ardamertin/FinansPlatformPro/pull/3) 2026-12-09'da merge edildi |
| Devir şablonları (`docs/sablonlar/`) | bitti | [#4](https://github.com/ardamertin/FinansPlatformPro/pull/4) 2026-12-09'da merge edildi |
| CI iskeleti: arka uç + ön yüz testleri, derleme, engellemeyen pip-audit | bitti | [#28](https://github.com/ardamertin/FinansPlatformPro/pull/28) merge edildi (`1bc2416`); `.github/workflows/ci.yml`; dal koruması Arda'da |
| Denetim düzeltmesi: şifre değiştirme hız sınırı, özetleme maliyeti, şifre değişince eski oturumların kapanması | bitti | [#26](https://github.com/ardamertin/FinansPlatformPro/pull/26) merge edildi (`ce7569d`); belirteç sürümü (`users.token_version`) |
| Dürüst metinler: sinyal gücü, simüle senaryo payı, sunucu bağlantısı/veri gecikmesi, TradingView atfı, ortak yüzde biçimi | bitti | [#29](https://github.com/ardamertin/FinansPlatformPro/pull/29) merge edildi (`3b9ed85`); yalnızca görünen metinler, JSON sözleşmesi aynı |
| Veri dayanıklılığı 1: hata türü ayrımı (404/503 + Retry-After), sembol bazında hata önbelleği ve 429 geri çekilmesi, portföy/lig bayat fiyat işareti | bitti | [#31](https://github.com/ardamertin/FinansPlatformPro/pull/31) merge edildi (`254c20f`); denetim bulgu 4, 5, 9. Kalıcı son fiyat ve emirde fiyat yaşı PR 5'te |
| Mobil ve durum: mobil/tablet modül sekmeleri, "Son alınan veri gösteriliyor" etiketi, sunucuya ulaşılamazken emir kilidi, erişilebilirlik (etiketler, 40 px dokunma hedefi, odak halkası) | bitti | [#32](https://github.com/ardamertin/FinansPlatformPro/pull/32) merge edildi (`c0a2d55`); denetim bulgu 15, 16, 20, 21 |
| Veri dayanıklılığı 2: kalıcı son fiyat (`last_prices`, yalnızca gösterim), emirde fiyat yaşı (`MAX_ORDER_PRICE_AGE`, 503 + Retry-After), ligde bayat sembolün kullanıcı başına kendi maliyetiyle değerlenmesi, lig önbelleği, tek USD/TRY anahtarı ve paralel kur, gereksiz ön yüz isteklerinin azaltılması | bitti | [#33](https://github.com/ardamertin/FinansPlatformPro/pull/33) merge edildi (`f6cc4be`); denetim bulgu 5, 6, 13, 14 + lig maliyet hatası |
| Gizlilik ve kurallar: başkasının portföyünde kamusal görünüm, `GET /users` bakiyeleri yalnızca sahibine, BIST tam lot, "Lig Lideri" yalnızca pozitif getiride, avatar denetim kaydı ve yönetici kaldırma ucu, pip-audit birleştirme kuralı | bitti | [#37](https://github.com/ardamertin/FinansPlatformPro/pull/37) merge edildi (`7b6d851`); denetim bulgu 10, 11, 22, 23; dal `gizlilik-ve-kurallar` |
| Sertleştirme 1: piyasa/okuma hız kovaları, "her uç noktanın kovası var" testi, ön yüz CSP (yalnızca rapor modu), npm audit (postcss/minimatch overrides) | bitti | [#34](https://github.com/ardamertin/FinansPlatformPro/pull/34) merge edildi (`1ccca7a`); denetim bulgu 8, 12, 18, 28; dal `sertlestirme-1` |
| Aralıklı CI hatası: bellek içi SQLite'ta arka plan son fiyat yazımının istek oturumlarıyla iç içe geçip geri alınması (`test_fallback_price_order_rejected_via_api`, `KeyError: 'price_stale'`) | bitti | [#35](https://github.com/ardamertin/FinansPlatformPro/pull/35) merge edildi (`ed6f71b`); dal `claude/nifty-edison-u52o00`; `SerializedSession` + belirlenimci yarış testi |
| pip-audit incelemesi: `pillow 13.0.0` için CVE-2026-137940 / GHSA-rr9w-vmjp-9cg9 (ImageMath, düzeltilmiş sürüm yok); avatar kod yolu etkilenmiyor | bitti | [#36](https://github.com/ardamertin/FinansPlatformPro/pull/36) merge edildi (`1212ab0`); dal `pip-audit-inceleme`; düzeltilmiş Pillow sürümü çıkınca `requirements.txt` yükseltilecek |
| Sunucu sonradan düşünce kartlarda "Son alınan veri gösteriliyor" etiketi; çift import temizliği | bitti | [#38](https://github.com/ardamertin/FinansPlatformPro/pull/38) merge edildi (`892495d`); denetim bulgu 16 (kalan); dal `etiket-sunucu-dusunce` |
| CI'da PostgreSQL servisi ve para hareketlerinde `FOR UPDATE` eşzamanlılık testleri | bitti | [#39](https://github.com/ardamertin/FinansPlatformPro/pull/39) merge edildi (`b46fb68`); denetim bulgu 27; dal `ci-postgresql`; uygulama kodu değişmedi |
| Playwright duman testi: sahte API ile giriş ve 8 modül, CI'da ayrı iş | bitti | [#40](https://github.com/ardamertin/FinansPlatformPro/pull/40) merge edildi (`fd3c486`); denetim bulgu 29; dal `duman-testi` |
| Terminal modüllerinin `dynamic()` ile bölünmesi | bitti | [#41](https://github.com/ardamertin/FinansPlatformPro/pull/41) merge edildi (`c18eb4d`); denetim bulgu 26; dal `modulleri-bol`; ilk yük 227 → 141 kB |
| `GET /users` başkalarının şifre durumu alanlarını döndürmez | bitti | [#42](https://github.com/ardamertin/FinansPlatformPro/pull/42) merge edildi (`0a06a36`); dal `uye-listesi-gizlilik` |
| Belgeler: #38–#42 notları (`CLAUDE.md`, `GEMINI.md`, yol haritası) | bitti | [#43](https://github.com/ardamertin/FinansPlatformPro/pull/43) merge edildi (`dc08179`); dal `belgeler-gece-calismasi` |
| Onay bekleyen emir yalnızca bir kez işlenir: eşzamanlı onay/onay ve onay/iptal çakışmaları (`claim_order`) | bitti | [#46](https://github.com/ardamertin/FinansPlatformPro/pull/46) merge edildi (`0064547`); dal `claude/nifty-edison-u52o00`; SQLite ve PostgreSQL yarış testleri |
| "Portföyüm ve BIST 100" grafiği: işlem kayıtları ve günlük kapanışlardan başlangıçtan bu yana getiri, veri boşlukları açıkça yazılı, yalnızca hesap sahibine | bitti | [#47](https://github.com/ardamertin/FinansPlatformPro/pull/47) merge edildi (`5746dbc`); dal `claude/nifty-edison-u52o00`; `GET /users/{id}/performance` |
| Monte Carlo VaR iyileştirmesi: filtrelenmiş tarihsel simülasyon, geliştirme/kilitli test ayrımı, yenilenen Model Karnesi | PR açık | PR_YERI; dal `var-iyilestirme`; kriptoda düzelme yok, bkz. `docs/VAR_IYILESTIRME.md` |
