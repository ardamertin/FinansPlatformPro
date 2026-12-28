# Haftalık yön tahmini araştırması

Araştırma çıktısıdır; yatırım tavsiyesi değildir. Betik: `scripts/yon_tahmini.py`.

## Protokol (hiçbir aday gerçek veride ölçülmeden commit edildi)
- **Varlıklar:** `toplu_backtest.ASSET_GROUPS` (29; verisi alınamayan yazılır). 10 yıllık günlük veri, son gün en geç 27.12.2026.
- **Hedef:** karar günü kapanışından 5 mum sonraki kapanış daha yüksek mi? Karar günleri 5 mumda bir (çakışmasız).
- **Ayrım:** geliştirme 01.01.2019 – 27.12.2024 (etiketi de bu tarihten önce biten kararlar); **kilitli test** 28.12.2024 sonrası.
- **Adaylar (sabit, ayar yapılmaz):**
  - `lojistik`: havuzlanmış lojistik regresyon (C=0,1).
  - `agac`: gradyan artırmalı ağaç (derinlik 3, 100 tur, öğrenme 0,05, yaprakta en az 200 gözlem).
  - `momentum12ay`: son 1 yılın getirisi pozitifse yukarı.
  - `donus`: son 5 mum düştüyse yukarı.
  - Öğrenen adaylar her takvim yılı başında, yalnızca o tarihten önce etiketi tamamlanmış gözlemlerle yeniden eğitilir.
  - Özellikler: 1/5/21/63 mum ve 1 yıllık getiri (oynaklığa bölünmüş), oynaklık oranı (21 mum / 1 yıl), RSI14, 200 mumluk ortalamaya uzaklık.
- **İşlem kuralı:** "yukarı" → ertesi açılışta varlıkta ol, "aşağı" → nakitte ol (nakit getirisi 0). Her alım/satımda komisyon %0,10 + kayma %0,05.
  Al-ve-tut aynı açılışlar arasında, bir giriş ve bir çıkış maliyetiyle.
- **Seçim (yalnızca geliştirme):** en yüksek dengeli isabet; fark 0,2 puandan azsa al-tut'a göre medyan net farkı büyük olan.
- **Başarı (kilitli testte, seçilen aday için üçü birden, %95 güven aralığının alt sınırıyla):**
  1. dengeli isabet > %50, 2. isabet "hep yukarı"dan yüksek, 3. net getiri al-ve-tut'tan yüksek (varlık medyanı).
  Biri sağlanmazsa sonuç "başarısız"dır ve üründe hiçbir şey değişmez.
- Kilitli test tek kez koşulur; betik sonuç dosyası varsa ikinci koşuyu reddeder.
- **Bilinen sınırlar:** kilitli dönemde ürünün eski modelleri ve VaR daha önce ölçüldü (bu adaylar ölçülmedi); varlık listesi elle
  seçildi (hayatta kalma yanlılığı); dengeli isabet aralığında sınıf ağırlıkları nokta örnekten sabit alınır.
