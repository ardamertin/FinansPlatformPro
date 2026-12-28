# Monte Carlo VaR iyileştirmesi — 28.12.2026

Araştırma çıktısıdır; yatırım tavsiyesi değildir. Sayılar `scripts/var_iyilestirme.py` çıktısından alınmıştır.
Protokol (ayrım, adaylar, ölçütler) hiçbir aday ölçülmeden `801d98f` commit'inde sabitlendi.

## Yöntem
- 28 varlık (WBA verisi alınamadı), 10 yıllık günlük kapanış, son gün 27.12.2026; 30 günlük, çakışmayan pencereler.
- **Kilitli test:** son 2 yıl (480 gözlem). **Geliştirme:** öncesi, 28.12.2018 – 16.12.2024 (1.428 gözlem).
- Seçim: %95 kantil kaybı mevcut modelden kötü olan elenir; Kupiec LR(%95) + LR(%99) toplamı ("skor") en küçük olan seçilir,
  fark 1'den azsa kantil kaybı küçük olan yeğlenir.
- İyileşme koşulu (üçü birden): %95 ihlal sapması en az 1 puan küçülür, %99 sapması büyümez, %95 kantil kaybı büyümez.
- Adlar: `urun` / `sifir` = ürünün sürüklenmesi / sıfır sürüklenme; `94` / `97` = EWMA λ. `ewma94_*` ve `ewma97_*` ürünün t(5)
  şoklarını kullanır; `ewma` ve `tarihsel`, `var_dogruluk.py` tabanlarıdır.

## Geliştirme (beklenen ihlal: %5 ve %1)
| Yöntem | İhlal %95 | Kupiec p | İhlal %99 | Kupiec p | Ort. VaR %95 | Kantil kaybı %95 | Skor |
|---|---|---|---|---|---|---|---|
| `model` (eski ürün) | %7,70 | <0,0001 | %3,99 | <0,0001 | %17,82 | 0,11957 | 92,65 |
| `tarihsel` | %8,19 | <0,0001 | %4,90 | <0,0001 | %17,45 | 0,11886 | 139,25 |
| `ewma` | %5,46 | 0,4295 | %2,10 | 0,0003 | %19,24 | 0,10784 | 13,90 |
| `ewma94_urun` | %9,31 | <0,0001 | %4,76 | <0,0001 | %16,96 | 0,12426 | 151,98 |
| `ewma94_sifir` | %5,46 | 0,4295 | %2,38 | <0,0001 | %19,10 | 0,10779 | 20,45 |
| `ewma97_urun` | %8,12 | <0,0001 | %4,48 | <0,0001 | %17,43 | 0,12196 | 119,20 |
| `ewma97_sifir` | %4,97 | 0,9612 | %2,10 | 0,0003 | %19,52 | 0,10655 | 13,28 |
| `fhs94_urun` | %7,21 | 0,0003 | %1,47 | 0,0949 | %19,34 | 0,12151 | 15,82 |
| `fhs94_sifir` | %4,34 | 0,2434 | %0,84 | 0,5329 | %21,42 | 0,11121 | 1,75 |
| **`fhs97_sifir`** (seçilen) | %4,76 | 0,6774 | %1,33 | 0,2321 | %20,99 | 0,11042 | 1,60 |
| `student_t_urun` | %7,14 | 0,0005 | %2,24 | 0,0001 | %18,64 | 0,11506 | 28,68 |
| `student_t_sifir` | %3,15 | 0,0006 | %1,12 | 0,6536 | %20,65 | 0,10383 | 11,96 |

## Kilitli test (tek sefer)
| Yöntem | İhlal %95 | Kupiec p | İhlal %99 | Kupiec p | Ort. VaR %95 | Kantil kaybı %95 |
|---|---|---|---|---|---|---|
| `model` (eski ürün) | %8,54 | 0,0012 | %3,33 | 0,0001 | %17,51 | 0,11022 |
| `tarihsel` | %8,33 | 0,0021 | %5,21 | <0,0001 | %16,20 | 0,10720 |
| `ewma` | %6,88 | 0,0738 | %2,71 | 0,0019 | %18,25 | 0,10419 |
| **`fhs97_sifir`** | %5,42 | 0,6792 | %1,46 | 0,3448 | %19,78 | 0,10437 |

Üç koşul da sağlandı. Aylık blok bootstrap ile fark (yeni − eski, %95 aralık): ihlal −3,13 puan [−5,03; −1,10];
kantil kaybı −0,00585 [−0,0183; +0,0058]. İhlal oranındaki düzelme belirgin, kantil kaybındaki kesin değil.

| Grup | Gözlem | Eski: ihlal %95 / %99 | Yeni: ihlal %95 / %99 |
|---|---|---|---|
| ABD | 304 | 24 / 10 | 11 / 2 |
| BIST | 80 | 6 / 3 | 2 / 1 |
| Kripto | 96 | 11 / 3 | 13 / 4 |

## Sınırlar
- **Kriptoda düzelme yok:** kilitli dönemde ihlal 11'den 13'e çıktı (%13,5; Kupiec p = 0,0014); risk hâlâ az gösteriliyor.
  Geliştirmede kriptoda ihlal 19'dan 8'e inmişti (228 gözlem). Sonuca bakıp yeniden ayar yapılmadı.
- %99'da yeni yöntemin ihlalleri kümeleniyor olabilir (Christoffersen p = 0,0438; toplam 7 ihlal).
- Ölçüm pencere başlangıcına duyarlı: aynı eski model 14.12.2026 ölçümünde %10,83, bu ölçümde %8,54 ihlal verdi.
- Kilitli dönem bütünüyle görülmemiş sayılmaz: eski modelin ve iki tabanın bu döneme ait toplu sonuçları 14.12.2026
  karnesinde zaten vardı. Adayların kilitli sonucu görülmedi; seçim, önceden yazılmış kuralla otomatik yapıldı.
- Varlıklar ortak şoklarla ilişkilidir; Kupiec p-değerleri olduğundan kesin görünebilir.

## Üründe değişen
`ai_engine.risk_terminal_returns`: VaR ve CVaR artık filtrelenmiş tarihsel simülasyondan (EWMA λ=0,97, sıfır sürüklenme) gelir.
Risk konisi, beklenen getiri ve yükseliş payı değişmedi; bu yüzden VaR, koninin alt bandından farklı olabilir.
Yalnızca VaR'ın isabeti ölçüldü; CVaR'ınki ölçülmedi.
