import pack from "./weights.json";
export const categories = [
  "Vaccination",
  "Sterilisation",
  "Medical care",
  "Food",
];
export type Pet = {
  id: string;
  name: string;
  image: string;
  place: string;
  cat: boolean;
  age: number;
  sex: string;
  health: number;
  intact: boolean;
  vax: boolean;
  worm: boolean;
  fee: number;
  size: number;
  quantity: number;
  area?: number;
  primary?: number;
  other?: number;
  coat?: number;
  fur?: number;
  broad?: number;
  second?: number;
  story: string;
  gaps: number[];
  sample: boolean;
};
export const emptyPet: Pet = {
  id: "",
  name: "",
  image: "",
  place: "",
  cat: true,
  age: 0,
  sex: "Female",
  health: 1,
  intact: true,
  vax: false,
  worm: false,
  fee: 0,
  size: 2,
  quantity: 1,
  story: "",
  gaps: [0, 0, 0, 0],
  sample: false,
};
export const drivers = [...pack.features, "Calibration"];
const basicQ = Int8Array.from(pack.basic.q);
const coefficients = Int8Array.from(pack.q);
export const pct = (x: number) => (100 * x).toFixed(1) + "%";
export const sum = (a: number[]) => a.reduce((s, x) => s + x, 0);
export const photoFlags = pack.photo.flags;
export const storyStats = pack.story;
const photoQ = Int8Array.from(pack.photo.q);
export function photoScore(flags: number[]) {
  if (
    flags.length !== photoQ.length ||
    !Array.from(flags).every((x) => x === 0 || x === 1)
  )
    throw Error("Invalid photo flags");
  const dot = flags.reduce((s, x, i) => s + x * photoQ[i], 0);
  return Math.min(100, Math.max(1, pack.photo.bias + dot * pack.photo.scale));
}
export function wait(
  p: Pick<Pet, "age" | "cat" | "sex" | "health" | "size"> &
    Partial<
      Pick<
        Pet,
        | "quantity"
        | "fur"
        | "broad"
        | "second"
        | "area"
        | "primary"
        | "other"
        | "coat"
      >
    >,
) {
  const age = Math.log1p(p.age),
    dog = +!p.cat;
  const x = [
    age,
    dog,
    +(p.age < 3),
    +(p.age >= 12),
    dog * age,
    +(p.sex === "Female"),
    +(p.size === 1),
    +(p.size >= 3),
    +(p.health > 1),
    +(p.sex === "Mixed"),
    Math.log(p.quantity ?? 1),
  ];
  const full =
    (p.broad === 0 || p.broad === 1) &&
    (p.second === 0 || p.second === 1) &&
    (p.fur === 1 || p.fur === 2 || p.fur === 3);
  if (full) {
    const b = p.broad!,
      s = p.second!,
      short = +(p.fur === 1),
      long = +(p.fur === 3);
    const u = Math.max(age - Math.log1p(2), 0),
      v = Math.max(age - Math.log1p(12), 0),
      k = Math.max(age - Math.log1p(6), 0);
    x.push(
      b,
      s,
      short,
      long,
      dog * b,
      dog * s,
      dog * short,
      dog * long,
      u,
      v,
      dog * u,
      dog * v,
      b * v,
      b * age,
      dog * b * age,
      b * short,
      dog * b * short,
      +((p.quantity ?? 1) > 1),
      k,
      dog * k,
    );
  }
  const local =
    full &&
    Number.isInteger(p.area) &&
    p.area! >= 1 &&
    p.area! <= 9 &&
    Number.isInteger(p.primary) &&
    p.primary! >= 0 &&
    p.primary! <= 12 &&
    (p.second === 0 ||
      (Number.isInteger(p.other) && p.other! >= 0 && p.other! <= 2)) &&
    Number.isInteger(p.coat) &&
    p.coat! >= 1 &&
    p.coat! <= 127;
  if (local) {
    const a = p.age,
      u = [0, 1, 2, 3, 4, 5, 6]
        .map((i) => +(a === i))
        .concat([24, 36, 60, 84].map((i) => +(a >= i)));
    const traits = x.slice(5, 10);
    x.push(
      ...u,
      ...u.map((t) => t * dog),
      ...traits.map((t) => t * dog),
      ...traits.map((t) => (t * age) / 3),
      ...traits.map((t) => t * x[11]),
      +(a === 0) * x[11],
      +(a === 1) * x[11],
      ...Array.from({ length: 9 }, (_, i) => +(p.area === i + 1)),
      +(p.primary === 1),
      ...Array.from({ length: 11 }, (_, i) => 0.6 * +(p.primary === i + 2)),
      0.7 * +(p.second === 1 && p.other === 1),
      0.7 * +(p.second === 1 && p.other === 2),
      ...[2, 3, 4].map((n) => 0.65 * +(p.quantity === n)),
      ...Array.from({ length: 7 }, (_, i) => 0.65 * ((p.coat! >> i) & 1)),
    );
    const m = pack.local;
    if (x.length !== m.q.length) throw Error("Invalid local schema");
    const contributions = m.blocks.slice(1).map((end, k) => {
      let v = 0;
      for (let j = m.blocks[k]; j < end; j++)
        v += (x[j] - m.center[j]) * m.q[j] * m.scales[k];
      return v;
    });
    let z = m.bias + sum(contributions);
    const c = m.cal[0] + m.cal[1] * z + m.cal[2] * Math.max(0, z);
    contributions.push(c);
    z += c;
    if (!Number.isFinite(z)) throw Error("Invalid features");
    return {
      p: 1 / (1 + Math.exp(-z)),
      base: m.bias,
      terms: contributions,
      local: true,
      full,
      source: pack.source,
    };
  }
  const model = full ? pack : pack.basic;
  const q = full ? coefficients : basicQ;
  if (x.length !== q.length) throw Error("Invalid schema");
  let z = model.bias;
  for (let i = 0; i < x.length; i++) {
    x[i] = (x[i] - model.center[i]) * q[i] * model.scale;
    z += x[i];
  }
  if (full) {
    const c = pack.cal[0] + pack.cal[1] * z + pack.cal[2] * Math.max(0, z);
    x.push(c);
    z += c;
  }
  if (!Number.isFinite(z)) throw Error("Invalid features");
  return {
    p: 1 / (1 + Math.exp(-z)),
    terms: x,
    base: model.bias,
    source: pack.source,
    local: false,
    full,
  };
}
export function booster(text: string, photo: number[]) {
  const w: string[] = text.toLowerCase().match(/[a-z0-9]+/g) || [];
  const any = (list: string) => +list.split(" ").some((t) => w.includes(t));
  const x = [
    +/\b[0-9]+\b/.test(text),
    any("vaccine vaccinated clinic vet treatment neutered ubat vaksin surgery"),
    any("love gentle enjoys play loves kind friendly manja suka"),
    Math.min(w.length / 26, 1, 100 / Math.max(1, w.length)),
    1 - 2 * Math.abs(photo[0] - 0.5),
    ...photo.slice(1),
  ];
  const notes = [
    "Add a documented amount or follow-up interval.",
    "Describe the clinic plan using verified facts.",
    "Mention one activity your pet enjoys.",
    w.length > 100
      ? "Trim to 100 words or fewer."
      : "Aim for 26–100 words with a clear next step.",
    "Try even light near a window.",
    "Choose a contrasting background.",
    "Refocus on the eyes in steady light.",
    "Frame the face near the centre.",
  ];
  const goal = x.map((v, i) =>
    Math.max(v, i < 4 ? 1 : [0.85, 0.8, 0.65, 0.8][i - 4]),
  );
  return { tips: notes.filter((_, i) => goal[i] > x[i]), x };
}
export function offers(gaps: number[]) {
  return gaps
    .flatMap((gap, i) =>
      gap > 0
        ? [
            {
              i,
              gap,
              amount: Math.min(5, gap),
              choices: [
                ...new Set([5, 15, 35, gap].map((n) => Math.min(n, gap))),
              ],
            },
          ]
        : [],
    )
    .sort((a, b) => a.gap - b.gap);
}
export type Entry = {
  id: string;
  i: number;
  amount: number;
  at: string;
  ref: string;
  origin: "local" | "returned";
  statement?: "settled" | "refunded";
};
export function balance(p: Card, ledger: Entry[]) {
  return p.gaps.map((goal, i) =>
    Math.max(
      0,
      goal -
        sum(
          ledger
            .filter(
              (r) => r.id === p.id && r.i === i && r.statement !== "refunded",
            )
            .map((r) => r.amount),
        ),
    ),
  );
}
const validId = (id: unknown) =>
  typeof id === "string" &&
  /^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/.test(
    id,
  );
export function intentCode(e: Entry) {
  return [
    "PP1",
    e.id.replace(/^shared-/, "").split("~")[0],
    e.ref,
    e.i,
    e.amount,
  ].join(".");
}
export function reviewIntent(raw: string, p: Card, ledger: Entry[]): Entry {
  const [version, id, ref, item, value, ...extra] = raw.trim().split(".");
  if (
    version !== "PP1" ||
    extra.length ||
    !validId(id) ||
    id !== p.id ||
    !validId(ref) ||
    !/^[0-3]$/.test(item) ||
    !/^[1-9]\d{0,4}$/.test(value)
  )
    throw Error("Invalid code or another campaign.");
  if (ledger.some((e) => e.ref === ref)) throw Error("Already recorded.");
  if (+value > balance(p, ledger)[+item])
    throw Error("Amount exceeds the open need.");
  return {
    id,
    ref,
    i: +item,
    amount: +value,
    at: new Date().toISOString(),
    origin: "returned",
  };
}
export function pixels(rgb: Uint8ClampedArray) {
  let mean = 0,
    squares = 0,
    edge = 0,
    centre = 0,
    last = 0;
  for (let i = 0; i < 4096; i++) {
    const v =
        (0.299 * rgb[4 * i] + 0.587 * rgb[4 * i + 1] + 0.114 * rgb[4 * i + 2]) /
        255,
      x = i % 64,
      y = i >> 6;
    mean += v / 4096;
    squares += (v * v) / 4096;
    if (x) {
      const diff = Math.abs(last - v);
      edge += diff;
      if (x >= 13 && x <= 52 && y >= 12 && y < 52) centre += diff;
    }
    last = v;
  }
  return [
    mean,
    Math.min(1, 4 * Math.sqrt(Math.max(0, squares - mean * mean))),
    Math.min(1, (edge * 14) / (63 * 64)),
    Math.min(1, (2 * centre) / (edge + 1e-8)),
  ];
}
export function dhash(data: Uint8ClampedArray) {
  const gray = (i: number) =>
    data[i * 4] * 299 + data[i * 4 + 1] * 587 + data[i * 4 + 2] * 114;
  return Array.from({ length: 64 }, (_, i) => {
    const j = i + (i >> 3);
    return +(gray(j) > gray(j + 1));
  }).join("");
}
export type EventRow = {
  time: number;
  hash: string;
  day: string;
  pet: string;
  amount: number;
  image: string;
  vote: boolean;
};
export function screen(
  hash: string,
  events: EventRow[],
  times: number[],
  now: number,
) {
  const dist = Math.min(
    64,
    ...events.map((r) => [...r.hash].filter((c, i) => hash[i] !== c).length),
  );
  const burst = times.filter((t) => now - t < 60000).length;
  const reason =
    dist <= 4
      ? "Duplicate or similar photo"
      : burst >= 5
        ? "Too many attempts this minute"
        : "";
  return { dist, reason };
}
export function draw(img: HTMLImageElement, w: number, h: number) {
  const c = document.createElement("canvas");
  c.width = w;
  c.height = h;
  const ctx = c.getContext("2d", { willReadFrequently: true })!;
  ctx.imageSmoothingQuality = "high";
  ctx.drawImage(img, 0, 0, w, h);
  return { c, data: () => ctx.getImageData(0, 0, w, h).data };
}
export async function upload(file: File) {
  if (!/^image\/(jpeg|png|webp)$/.test(file.type) || file.size > 12000000)
    throw Error("Choose a JPG, PNG or WebP under 12 MB.");
  const img = new Image();
  img.src = URL.createObjectURL(file);
  try {
    await img.decode();
    if (img.width * img.height > 36000000)
      throw Error("Choose a smaller image.");
    const r = Math.min(1, 1400 / Math.max(img.width, img.height));
    return draw(
      img,
      Math.max(1, Math.round(img.width * r)),
      Math.max(1, Math.round(img.height * r)),
    ).c.toDataURL("image/jpeg", 0.86);
  } finally {
    URL.revokeObjectURL(img.src);
  }
}
export const day = (date = new Date()) =>
  [
    date.getFullYear(),
    String(date.getMonth() + 1).padStart(2, "0"),
    String(date.getDate()).padStart(2, "0"),
  ].join("-");
export type Card = {
  name: string;
  place: string;
  story: string;
  gaps: number[];
  image: string;
  id: string;
};
export function share(p: Card, gaps: number[]) {
  const img = new Image();
  const card: Card = {
    name: p.name,
    place: p.place,
    story: p.story,
    gaps,

    image: p.image,

    id: p.id,
  };
  return (async () => {
    if (!p.image.startsWith("/")) {
      img.src = p.image;
      await img.decode();
      const scale = 160 / Math.max(img.width, img.height);
      card.image = draw(
        img,
        Math.max(1, Math.round(img.width * scale)),
        Math.max(1, Math.round(img.height * scale)),
      ).c.toDataURL("image/jpeg", 0.52);
    }
    return (
      "#card=" +
      btoa(
        Array.from(new TextEncoder().encode(JSON.stringify(card)), (n) =>
          String.fromCharCode(n),
        ).join(""),
      )
        .replaceAll("+", "-")
        .replaceAll("/", "_")
    );
  })();
}
export function parse(hash: string): Card {
  if (!hash.startsWith("#card=") || hash.length > 48000) throw Error();
  const x = JSON.parse(
    new TextDecoder().decode(
      Uint8Array.from(
        atob(hash.slice(6).replaceAll("-", "+").replaceAll("_", "/")),
        (c) => c.charCodeAt(0),
      ),
    ),
  );
  if (
    ![x.name, x.story, x.place, x.image, x.id].every(
      (t) => typeof t === "string",
    ) ||
    !x.name.trim() ||
    x.name.length > 32 ||
    x.story.length > 700 ||
    x.place.length > 40 ||
    !Array.isArray(x.gaps) ||
    x.gaps.length !== 4 ||
    !x.gaps.every((v: number) => Number.isInteger(v) && v >= 0 && v <= 10000) ||
    !validId(x.id) ||
    !x.place.trim() ||
    !/^data:image\/jpeg;base64,\/9j\/[a-zA-Z0-9+/]+=*$/.test(x.image)
  )
    throw Error();
  return {
    name: x.name,
    story: x.story,
    gaps: x.gaps,
    place: x.place,
    image: x.image,
    id: "shared-" + x.id + "~" + x.gaps.join("-"),
  };
}

// Minimal interchange with a shelter's reconciled statement. No payer data.
export function reconcile(text: string, id: string, ledger: Entry[]) {
  const [header, ...lines] = text.trim().split(/\r?\n/);
  if (
    header !== "reference,currency,amount,status" ||
    !lines.length ||
    id.startsWith("shared-")
  )
    throw Error("Use the four-column MYR statement for this campaign.");
  const seen = new Set<string>(),
    next = ledger.slice();
  const indices = new Map(ledger.map((e, i) => [e.ref, i]));
  let changes = 0;
  for (const line of lines) {
    const [ref, currency, amount, status, ...extra] = line.split(",");
    const i = indices.get(ref);
    if (
      extra.length ||
      !validId(ref) ||
      seen.has(ref) ||
      currency !== "MYR" ||
      !/^[1-9]\d{0,4}(\.00)?$/.test(amount) ||
      i === undefined ||
      next[i].id !== id ||
      +amount !== next[i].amount ||
      (status !== "settled" && status !== "refunded")
    )
      throw Error(
        "Check reference, amount, currency, status and duplicates. No changes saved.",
      );
    seen.add(ref);
    const before = next[i].statement;
    if (before === status) continue;
    if (
      (status === "refunded" && before !== "settled") ||
      before === "refunded"
    )
      throw Error("Check settlement order. Refunds must follow settlement.");
    next[i] = { ...next[i], statement: status };
    changes++;
  }
  return { next, changes };
}
export function registerCSV(rows: Entry[]) {
  return (
    [
      "reference,currency,amount,status",
      ...rows.map((r) =>
        [r.ref, "MYR", r.amount, r.statement ?? "pending"].join(","),
      ),
    ].join("\r\n") + "\r\n"
  );
}

export function downloadText(name: string, text: string, mime: string) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([text], { type: mime }));
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 10000);
}
export function calendar(
  id: string,
  tasks: { date: string; kind: string; done: boolean }[],
  now = new Date(),
) {
  const stamp = now.toISOString().replace(/[-:]/g, "").split(".")[0] + "Z";
  const lines = [
    "BEGIN:VCALENDAR",
    "VERSION:2.0",
    "PRODID:-//PawPulse//Care calendar//EN",
  ];
  for (const task of tasks.filter((t) => !t.done)) {
    const date = task.date.replaceAll("-", "");
    if (
      !validId(id) ||
      !/^\d{8}$/.test(date) ||
      !["Vaccination", "Deworming", "Clinic follow-up"].includes(task.kind)
    )
      throw Error("Invalid appointment");
    lines.push(
      "BEGIN:VEVENT",
      "UID:" +
        id +
        "-" +
        date +
        "-" +
        task.kind[0] +
        "-" +
        task.kind.length +
        "-care",
      "DTSTAMP:" + stamp,
      "DTSTART;VALUE=DATE:" + date,
      "SUMMARY:PawPulse - " + task.kind,
      "END:VEVENT",
    );
  }
  return [...lines, "END:VCALENDAR", ""].join("\r\n");
}
