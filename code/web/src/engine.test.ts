import { test, expect } from "vitest";
import parity from "./parity.json";
import {
  wait,
  photoScore,
  offers,
  balance,
  emptyPet,
  booster,
  dhash,
  pixels,
  parse,
  screen,
  intentCode,
  reviewIntent,
  type EventRow,
  type Entry,
} from "./engine";
for (const { row, p, flags, score } of parity) {
  test("INT8 parity " + row.Age + "/" + row.Type, () => {
    const s = wait({
      age: row.Age,
      fur: row.FurLength,
      broad: +[264, 265, 266, 307].includes(row.Breed1 ?? 0),
      second: +((row.Breed2 ?? 0) > 0),
      cat: row.Type === 2,
      sex: ["", "Male", "Female", "Mixed"][row.Gender],
      quantity: row.Quantity,
      size: row.MaturitySize,
      health: row.Health,
    });
    expect(s.p).toBeCloseTo(p, 12);
    expect(photoScore(flags)).toBeCloseTo(score, 12);
    expect(s.p).toBeCloseTo(
      1 / (1 + Math.exp(-s.terms.reduce((x, y) => x + y, s.base))),
      12,
    );
  });
}
const id = crypto.randomUUID(),
  ref = crypto.randomUUID(),
  card = { ...emptyPet, id, name: "猫", place: "KL", gaps: [10, 1, 0, 10000] };
const entry: Entry = {
  id: "shared-" + id,
  i: 0,
  amount: 6,
  ref,
  origin: "local",
  at: new Date().toISOString(),
};
test("cap and deduplicate even small asks", () => {
  for (const gap of [0, 1, 4, 5, 6, 15, 35, 40, 10000]) {
    const out = offers([gap]);
    if (!gap) expect(out).toHaveLength(0);
    else
      expect(out[0].choices).toEqual([
        ...new Set([5, 15, 35, gap].filter((n) => n <= gap)),
      ]);
  }
});
test("intent only, deduplicated and campaign-specific", () => {
  const code = intentCode(entry),
    returned = reviewIntent(code, card, []);
  expect(balance(card, [returned])).toEqual([4, 1, 0, 10000]);
  expect(() => reviewIntent(code, card, [returned])).toThrow(/Already/);
  expect(() => reviewIntent(code, { ...card, id: ref }, [])).toThrow();
  expect(() =>
    reviewIntent(code.replace(ref, crypto.randomUUID()), card, [returned]),
  ).toThrow(/exceeds/);
  for (const x of ["-1", "0", "11", "1.5", "NaN", "1.0", "3e1", "2 " + "a"])
    expect(() => reviewIntent(code.slice(0, -1) + x, card, [])).toThrow();
});
test("No budget or copy leakage", () => {
  const other = {
    ...card,
    story: "adopted",
    gaps: [1, 1, 1, 1],
    fee: 9999,
    vax: true,
  };
  expect(wait(card)).toEqual(wait(other));
});
test("image and text", () => {
  const black = new Uint8ClampedArray(4096 * 4);
  expect(pixels(black)).toEqual([0, 0, 0, 0]);
  expect(dhash(black)).toBe("0".repeat(64));
  expect(
    booster("Gentle, vet in 2 weeks", [0.5, 0.6, 0.7, 0.8]).x.slice(0, 3),
  ).toEqual([1, 1, 1]);
});
test("duplicate and burst rules", () => {
  const h = "0".repeat(64);
  expect(screen(h, [], [], 100).reason).toBe("");
  expect(
    screen(h, [{ hash: "1111" + h.slice(4) } as EventRow], [], 100).reason,
  ).toMatch(/Duplicate/);
  expect(screen(h, [], [1, 2, 3, 4, 5], 100).reason).toMatch(/Too many/);
  expect(screen(h, [], [1, 2, 3, 4, 5], 61000).reason).toBe("");
});
test("invalid card rejected", () => {
  for (const image of [
    "https://example.org/photo",
    "/arbitrary",
    "data:text/plain,hello",
  ]) {
    expect(() =>
      parse("#card=" + btoa(JSON.stringify({ ...card, name: "Pet", image }))),
    ).toThrow();
  }
  expect(() => parse("#card=" + "x".repeat(48000))).toThrow();
});

import { reconcile, registerCSV } from "./engine";
test("statement integrity, repeat, and terminal refund", () => {
  const r = reviewIntent(intentCode(entry), card, []);
  const csv = registerCSV([r]).replace("pending", "settled");
  const next = reconcile(csv, id, [r]).next;
  expect(reconcile(csv, id, next).changes).toBe(0);
  expect(balance(card, next)[0]).toBe(4);
  const refund = csv.replace("settled", "refunded");
  const final = reconcile(refund, id, next).next;
  expect(balance(card, final)[0]).toBe(10);
  expect(() => reconcile(csv, id, final)).toThrow();
  expect(() => reconcile(refund, id, [r])).toThrow();
  expect(() => reviewIntent(intentCode(entry), card, final)).toThrow();
  for (const input of [
    csv.replace("MYR", "USD"),
    csv.replace(",6,", ",60,"),
    csv + csv.split("\r\n")[1],
    csv.replace(ref, id),
    csv.replace("settled", "pending"),
  ])
    expect(() => reconcile(input, id, [r])).toThrow();
  expect(r.statement).toBeUndefined();
  expect(() => reconcile(csv, crypto.randomUUID(), [r])).toThrow();
});

import { calendar } from "./engine";
test("all-day dates omit completed items and private notes", () => {
  const out = calendar(id, [
    { date: "2027-01-10", kind: "Vaccination", done: true },
    { date: "2027-01-11", kind: "Deworming", done: false },
  ]);
  expect(out).toContain("DTSTART;VALUE=DATE:20270111");
  expect(out).not.toContain("Vaccination");
  expect(out.split("\r\n").every((s) => s.length <= 75)).toBe(true);
});
test("photo labels require twelve explicit binary flags", () => {
  for (const bad of [
    [],
    Array(12),
    new Array(12).fill(2),
    new Array(13).fill(0),
  ])
    expect(() => photoScore(bad)).toThrow();
  const x = new Array(12).fill(0);
  const clear = photoScore(x);
  x[11] = 1;
  expect(clear - photoScore(x)).toBeCloseTo(3.63, 2);
});
test("all 4096 manual combinations are bounded and additive", () => {
  const empty = photoScore(Array(12).fill(0));
  const delta = Array.from(
    { length: 12 },
    (_, i) =>
      photoScore(Array.from({ length: 12 }, (_, j) => Number(i === j))) - empty,
  );
  let maxError = 0,
    low = 100,
    high = 1;
  for (let mask = 0; mask < 4096; mask++) {
    const x = Array.from({ length: 12 }, (_, j) => (mask >> j) & 1);
    const score = photoScore(x);
    low = Math.min(low, score);
    high = Math.max(high, score);
    maxError = Math.max(
      maxError,
      Math.abs(score - x.reduce((s, v, j) => s + v * delta[j], empty)),
    );
  }
  expect(maxError).toBeLessThan(1e-12);
  expect(low).toBeGreaterThanOrEqual(1);
  expect(high).toBeLessThanOrEqual(100);
});

test("Partial records retain the six-field score, including legacy records", () => {
  const details = { ...card, age: 30, broad: 0, second: 0, fur: 1 };
  const basic = wait({ ...card, age: 30 });
  expect(wait(details).full).toBe(true);
  for (const field of ["fur", "broad", "second"]) {
    expect(wait({ ...details, [field]: undefined })).toEqual(basic);
    expect(wait({ ...details, [field]: -1 })).toEqual(basic);
  }
  expect(wait({ ...details, broad: 1 }).p).not.toEqual(wait(details).p);
  expect(
    wait({
      ...details,
      story: "adopted",
      fee: 5000,
      gaps: [999],
    } as typeof details),
  ).toEqual(wait(details));
});
import { visual, photoGuide } from "./vision";
test("Context falls back on missing fields and ignores images and treatment", () => {
  const base = { ...emptyPet, age: 30, fur: 1, broad: 1, second: 1 };
  const full = { ...base, area: 3, primary: 2, other: 0, coat: 5 };
  const s = wait(full);
  expect(s.local).toBe(true);
  expect(s.p).toBeCloseTo(
    1 / (1 + Math.exp(-s.terms.reduce((a, b) => a + b, s.base))),
    13,
  );
  for (const key of ["area", "primary", "other", "coat"])
    expect(wait({ ...full, [key]: undefined })).toEqual(wait(base));
  const changed = {
    ...full,
    story: "adopted",
    fee: 500,
    vax: true,
    worm: true,
    image: "different",
  };
  expect(wait(changed)).toEqual(s);
});
test("Coach measures pixels independent of triage", () => {
  for (const value of [0, 127, 255]) {
    const x = visual(new Uint8ClampedArray(64 * 64 * 4).fill(value), 1);
    expect(x.length).toBe(42);
    expect(x[0]).toBeCloseTo(value / 255);
    expect(x[2]).toBeCloseTo(0);
    expect(Number.isFinite(photoGuide(x).score)).toBe(true);
  }
  expect(() => visual(new Uint8ClampedArray(1), 1)).toThrow();
});
