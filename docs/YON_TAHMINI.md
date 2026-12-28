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

## Sonuç (29.12.2026): **başarısız**
Üç koşulun hiçbiri sağlanmadı. Üründe hiçbir şey değişmedi. Protokol `8087a07` commit'inde sabitlendi.
28 varlık ölçüldü (WBA verisi alınamadı). Köşeli parantez %95 güven aralığıdır.

### Geliştirme (seçilen: `momentum12ay`)
| Aday | Gözlem | Dengeli isabet % | "Hep yukarı"ya fark (puan) | Al-tut'a net fark, medyan (puan) | Medyan getiri: strateji / al-tut % |
|---|---|---|---|---|---|
| `lojistik` | 8782 | 49,44 [47,05; 51,77] | −1,31 [−2,62; +0,22] | −14,02 [−125,46; +9,08] | 204,66 / 303,69 |
| `agac` | 8782 | 49,49 [47,57; 51,54] | −2,08 [−3,69; −0,32] | −65,94 [−354,34; +0,77] | 170,06 / 303,69 |
| `momentum12ay` | 8782 | 51,02 [49,22; 53,07] | −2,71 [−5,54; +0,45] | −86,61 [−408,91; +27,73] | 179,41 / 303,69 |
| `donus` | 8782 | 50,05 [47,94; 52,06] | −5,49 [−9,03; −1,99] | −221,96 [−844,92; −10,55] | 40,48 / 303,69 |

### Kilitli test (tek sefer)
| Aday | Gözlem | Dengeli isabet % | "Hep yukarı"ya fark (puan) | Al-tut'a net fark, medyan (puan) | Medyan getiri: strateji / al-tut % |
|---|---|---|---|---|---|
| `momentum12ay` | 2933 | 50,38 [47,09; 53,44] | −0,34 [−4,53; +4,31] | −7,80 [−32,64; +8,61] | −0,19 / 14,07 |

- İsabet 50,70; aynı dönemde yükselen hafta payı 51,04 ("hep yukarı" isabeti).
- Geliştirmede de hiçbir aday dengeli isabette %50'den ayırt edilemedi; hiçbiri "hep yukarı"yı geçmedi.
- Haftalık ufukta, yalnızca fiyat özellikleriyle, bu adaylarda yön bilgisi bulunamadı. Bu dönem artık bu soru için kullanıldı:
  yeni bir aday denenirse kanıt için yeni dönem verisi gerekir.
