import { test } from "node:test";
import assert from "node:assert/strict";
import { CACHED_DATA_LABEL, ORDERS_OFFLINE_NOTE, cachedDataLabel, cachedDataTitle, ordersBlocked } from "./dataStatus.ts";

test("veri yoksa etiket yok", () => {
  assert.equal(cachedDataLabel({ hasData: false, fromCache: true, error: "x", online: false }), null);
});

test("güncel yanıt ve bağlantı varsa etiket yok", () => {
  assert.equal(cachedDataLabel({ hasData: true, fromCache: false, error: null, online: true }), null);
});

test("önbellekten gelen, hatalı ya da bağlantısız veri etiketlenir", () => {
  assert.equal(cachedDataLabel({ hasData: true, fromCache: true, online: true }), CACHED_DATA_LABEL);
  assert.equal(cachedDataLabel({ hasData: true, fromCache: false, error: "Sunucuya bağlanılamadı.", online: true }), CACHED_DATA_LABEL);
  assert.equal(cachedDataLabel({ hasData: true, fromCache: false, online: false }), CACHED_DATA_LABEL);
  assert.equal(CACHED_DATA_LABEL, "Son alınan veri gösteriliyor");
});

test("ipucu alınma saatini verir", () => {
  const t = new Date(2026, 11, 21, 9, 5).getTime();
  assert.equal(cachedDataTitle(t), "Son alınan veri gösteriliyor; alınma saati 09:05.");
  assert.match(cachedDataTitle(null), /bekleniyor/);
});

test("bağlantı yokken emirler kapalı", () => {
  assert.equal(ordersBlocked(false), true);
  assert.equal(ordersBlocked(true), false);
  assert.equal(ORDERS_OFFLINE_NOTE, "Sunucuya ulaşılamıyor; emir verilemez.");
});
