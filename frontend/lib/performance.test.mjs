import { test } from "node:test";
import assert from "node:assert/strict";
import { hasDrawableLine, returnSegments } from "./performance.ts";

const points = (values) => values.map((v, i) => ({ time: `2026-03-0${i + 1}`, portfolio_return_pct: v, benchmark_return_pct: null }));

test("boş günler çizgiyi böler, doldurulmaz", () => {
  const segments = returnSegments(points([null, 0, 1, null, null, 3, null]), "portfolio_return_pct");
  assert.deepEqual(segments.map((s) => s.map((p) => p.value)), [[0, 1], [3]]);
  assert.equal(segments[1][0].time, "2026-03-06");
  assert.deepEqual(returnSegments(points([1, 2]), "benchmark_return_pct"), []);
});

test("sıfır getiri boşluk sayılmaz", () => {
  assert.equal(returnSegments(points([0, 0, 0]), "portfolio_return_pct").length, 1);
});

test("tek günlük veriyle çizgi çizilmez", () => {
  assert.equal(hasDrawableLine([]), false);
  assert.equal(hasDrawableLine(points([0])), false);
  assert.equal(hasDrawableLine(points([0, null, 1])), true);
});
