import pack from "./weights.json";
const mean = (a: number[]) => a.reduce((s, x) => s + x, 0) / a.length;
const sd = (a: number[]) => {
  const m = mean(a);
  return Math.sqrt(mean(a.map((x) => (x - m) ** 2)));
};
const fraction = (a: number[], f: (x: number) => boolean) =>
  a.filter(f).length / a.length;
export function visual(rgb: Uint8ClampedArray, aspect: number) {
  if (rgb.length !== 16384 || !(aspect > 0 && Number.isFinite(aspect)))
    throw Error("Invalid frame");
  const l: number[] = [],
    sat: number[] = [],
    warm: number[] = [],
    green: number[] = [],
    center: number[] = [],
    cs: number[] = [];
  const tiles: number[][] = Array.from({ length: 64 }, () => []);
  const dx: number[] = [],
    dy: number[] = [],
    lap: number[] = [],
    mid: number[] = [];
  for (let i = 0; i < 4096; i++) {
    const r = rgb[i * 4] / 255,
      g = rgb[i * 4 + 1] / 255,
      b = rgb[i * 4 + 2] / 255,
      x = i % 64,
      y = i >> 6;
    l.push(0.299 * r + 0.587 * g + 0.114 * b);
    sat.push(Math.max(r, g, b) - Math.min(r, g, b));
    warm.push(r - b);
    green.push(g - (r + b) / 2);
    tiles[(y >> 3) * 8 + (x >> 3)].push(l[i]);
    if (x >= 16 && x < 48 && y >= 16 && y < 48) {
      center.push(l[i]);
      cs.push(sat[i]);
    }
  }
  for (let y = 1; y < 63; y++)
    for (let x = 1; x < 63; x++) {
      const i = y * 64 + x,
        a = l[i],
        v = Math.abs(l[i - 1] + l[i + 1] + l[i - 64] + l[i + 64] - 4 * a);
      dx.push(Math.abs(l[i + 1] - a));
      dy.push(Math.abs(l[i + 64] - a));
      lap.push(v);
      if (x >= 16 && x < 48 && y >= 16 && y < 48) mid.push(v);
    }
  const local = tiles.map(sd),
    m = mean(l),
    delta = mean(center) - m;
  return [
    m,
    sd(l),
    mean(lap),
    mean(mid) / (0.001 + mean(lap)),
    mean(warm),
    Math.log(aspect),
    mean(sat),
    sd(sat),
    sd(warm),
    mean(green),
    sd(green),
    ...[0.1, 0.9, 0.035, 0.965].map((t, i) =>
      fraction(l, (x) => (i % 2 ? x > t : x < t)),
    ),
    mean(dx),
    mean(dy),
    sd(lap),
    fraction(lap, (x) => x > 0.2),
    fraction(lap, (x) => x < 0.01),
    delta,
    sd(center),
    Math.abs(delta),
    mean(local),
    sd(local),
    fraction(local, (x) => x < 0.025),
    sd(tiles.map(mean)),
    Math.abs(Math.log(aspect)),
    Math.abs(m - 0.5),
    +(Math.abs(Math.log(aspect)) < 0.02),
    Math.abs(mean(l.slice(0, 2048)) - mean(l.slice(2048))),
    Math.abs(
      mean(l.filter((_, i) => i % 64 < 32)) -
        mean(l.filter((_, i) => i % 64 >= 32)),
    ),
    mean(l.map((x, i) => Math.abs(x - l[i ^ 63]))),
    mean(l.map((x, i) => Math.abs(x - l[i ^ 4032]))),
    mean(cs) - mean(sat),
    fraction(sat, (x) => x < 0.05),
    fraction(lap, (x) => x > 0.4),
    sd(mid),
    Math.sqrt(mean(lap.map((x) => x * x))),
    fraction(l, (x) => x > 0.65),
    fraction(l, (x) => x < 0.35),
    Math.abs(aspect - 0.8) / (1 + aspect),
  ];
}
export function photoGuide(x: number[]) {
  const { mu, sd, bias, q, scale } = pack.coach;
  if (x.length !== mu.length || !x.every(Number.isFinite))
    throw Error("Invalid image measurements");
  const z = x.map((v, i) => Math.max(-4, Math.min(4, (v - mu[i]) / sd[i])));
  const terms = z.map((v, i) => scale * (v * q[i] + v * v * q[i + z.length]));
  return {
    score: Math.max(1, Math.min(100, bias + terms.reduce((a, b) => a + b, 0))),
    terms,
  };
}
