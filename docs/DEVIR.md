# Devir notu (23.12.2026)

Yeni oturum için kısa özet. Bağlayıcı kurallar `CLAUDE.md`, işlerin tam listesi `docs/YOL_HARITASI.md` içindedir; çelişki olursa onlar geçerlidir.

## Güncel durum
- `main`: `dc08179`. #38–#43 birleşti; her birleştirmeden sonra zorunlu CI işleri yeşildi.
- Ürün demo modunda (`TRADING_MODE=demo`); yalnızca `PaperBroker` var, gerçek para yok.
- CI: arka uç (PostgreSQL 16 kilit testleri dahil), ön yüz testleri ve derleme, Playwright duman testi. Engellemeyen iş: `pip-audit`.
- `pip-audit` kırmızı: `pillow 13.0.0`, CVE-2026-137940. İnceleme #36'da: düzeltilmiş sürüm yoktu, avatar kodu etkilenmiyor.
- Son eklenenler: modüller ayrı parçalarda (ilk yük 227 → 141 kB), sunucu düşünce "Son alınan veri gösteriliyor" etiketi, `GET /users` izin listesi.
- Karar (Arda): Yatırımcı Ligi'nde net varlık (`equity_try`) görünmeye devam eder.

## Kalan işler
Yol haritasından (sırayı Arda belirler):
- Aşama 4: sanal parayla otomatik işlem ve izleme (yalnızca `PaperBroker`).
- Aşama 5: risk kontrolünü `_write_tx` kilidinin içine almak; günlük zarar sınırına açık pozisyon zararını katmak; gerçek broker adaptörü. Her madde Arda'nın onayını ister.
- Aşama 6: `next@16` yükseltmesi (kırıcı ana sürüm).

Küçük işler:
- Düzeltilmiş Pillow çıkınca `backend/requirements.txt` yükseltilecek.
- Ön yüz CSP'si yalnızca rapor modunda; zorlamaya geçiş nonce ve Arda'nın onayını ister.
- Backtest komisyon/kayma değerleri ön yüzde elle yansıtılıyor (`frontend/lib/backtest.ts` içindeki TODO).
- Yol haritası aşama 3 notu eski: "PR'da" denen ölçüm araştırması #17 ile birleşti; aşamanın bitip bitmediğine Arda karar verir.
- Etiketin çıkıp kaybolması ve modül parçası indirme hatası tarayıcıda elle denendi; kalıcı e2e testi yok.

Arda'dan beklenen: duman testi zorunlu olacaksa GitHub dal korumasına eklemek.

## Çalışma kuralları
- Önce `docs/SIRADAKI_GOREV.md` okunur ve değiştirilmez; iş bitince `docs/RAPOR.md` yazılır. İkisi de yereldir, yeni kopyada bulunmayabilir.
- Her iş güncel `main`'den ayrı dalda ve ayrı PR'da yapılır. `main`'e push, force push ve `git add -A` yok.
- PR yalnızca Arda sohbette `merge <numara>` yazınca, zorunlu CI yeşilken ve merge commit ile birleştirilir; dal silinmez.
- Canlı ortam değişkenlerine, anahtarlara ve gerçek broker'a dokunulmaz. CI'ı yeşile çevirmek için test atlanmaz.
- Görünen metinler Türkçedir; marka adı koda yazılmaz (`APP_NAME`). `CLAUDE.md` ile `GEMINI.md` tutarlı tutulur.
- Bulut oturumunda testler `.venv/bin/python -m pytest backend/tests -q` ile çalışır; `gh pr` çalışmazsa `gh api` (REST) kullanılır.
