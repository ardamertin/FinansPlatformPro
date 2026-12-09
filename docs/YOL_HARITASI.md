# Yol Haritası

Durumlar: **bekliyor** · **devam** · **PR açık** · **bitti**
Her görev sonunda ilgili satırın durumu ve "Not" sütunu güncellenir (bkz. `CLAUDE.md` → Devir düzeni).

| # | Aşama | Durum | Not |
|---|-------|-------|-----|
| 1 | Broker altyapısı: broker arayüzü, PaperBroker, risk motoru, otomasyon seviyeleri, emir denetim kaydı | PR açık | [#2](https://github.com/ardamertin/FinansPlatformPro/pull/2) |
| 2 | İşlem Merkezi arayüzü: emir verme, otomasyon seviyesi, acil durdurma, emir geçmişi ve onay bekleyen emirler | bekliyor | 1. aşamanın API'sine dayanır |
| 3 | Strateji motoru ve geriye dönük test (backtest) | bekliyor | |
| 4 | Sanal parayla otomatik işlem ve izleme | bekliyor | 1 ve 3'e dayanır; yalnızca PaperBroker |
| 5 | Gerçek para öncesi zorunlular (aşağıda) | bekliyor | Her madde insan onayı ister |
| 6 | `npm audit` açıkları ve Next.js sürüm yükseltmesi | bekliyor | Önerilen düzeltme `next@16` (kırıcı ana sürüm) |

## 5. aşama — gerçek para öncesi zorunlular
- [ ] Risk kontrolünü bakiye kilidinin (`_write_tx`) içine almak; eşzamanlı emirlerin limitleri birlikte aşmasını önlemek.
- [ ] Günlük zarar sınırına gerçekleşmemiş (açık pozisyon) zararı katmak.
- [ ] Gerçek broker adaptörü (`brokers.LIVE_BROKERS`); anahtarlar yalnızca ortam değişkeninde, depoda asla.

## Yol haritası dışındaki açık işler
| İş | Durum | Not |
|----|-------|-----|
| Dayanıklı oturum doğrulaması, Euro dönüşümü, avatar kategori adları | PR açık | [#1](https://github.com/ardamertin/FinansPlatformPro/pull/1) |
