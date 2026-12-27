import { tr, bi, isMalay, setLocale } from "./lang";
import { Coach } from "./Coach";
import React, { useState as state, useEffect, useRef } from "react";
import { createRoot } from "react-dom/client";
import {
  PawPrint,
  ShieldCheck,
  ArrowUpRight,
  ArrowRight,
  Plus,
  Feather,
  HeartHandshake,
  X,
  Camera,
  Download,
  Check,
  PenLine,
  Leaf,
  ChevronRight,
  ChartNoAxesColumn,
  Heart,
  CalendarDays,
  ImagePlus,
  LockKeyhole,
} from "lucide-react";
import {
  emptyPet,
  calendar,
  downloadText,
  drivers as labels,
  balance,
  type Entry,
  wait,
  booster,
  photoFlags,
  photoScore,
  storyStats,
  sum,
  pct,
  screen,
  draw,
  pixels,
  dhash,
  upload,
  day,
  parse,
  categories,
  type Pet,
  type EventRow,
} from "./engine";
import "./style.css";
import { Campaign, CommunityFund } from "./Campaign";
import type { Card } from "./engine";

function local<T>(key: string, init: T): [T, (x: T) => boolean] {
  const original = useRef<string | null>(null);
  const [value, set] = state<T>(() => {
    try {
      original.current = localStorage.getItem("paw:" + key);
      const data = JSON.parse(original.current ?? "null");
      if (data === null) return init;
      if (Array.isArray(init) && !Array.isArray(data)) return init;
      if (key === "pets")
        return data.filter(
          (p: Pet) =>
            p &&
            !p.sample &&
            typeof p.image === "string" &&
            p.image.startsWith("data:image/jpeg;base64,") &&
            Array.isArray(p.gaps) &&
            p.gaps.length === 4 &&
            p.gaps.every(Number.isInteger) &&
            Number.isFinite(p.age) &&
            typeof p.story === "string",
        );
      if (key === "ledger")
        return data
          .filter(
            (r: Entry) =>
              r &&
              typeof r.id === "string" &&
              Number.isInteger(r.amount) &&
              r.amount > 0,
          )
          .map((r: Entry) => ({
            ...r,
            ref: r.ref || crypto.randomUUID(),
            origin: r.origin || "local",
          }));
      return data;
    } catch {
      return init;
    }
  });
  return [
    value,
    (x: T) => {
      try {
        if (localStorage.getItem("paw:" + key) !== original.current)
          throw Error();
        const serialized = JSON.stringify(x);
        localStorage.setItem("paw:" + key, serialized);
        original.current = serialized;
        set(x);
        return true;
      } catch {
        window.dispatchEvent(new Event("paw-storage-error"));
        return false;
      }
    },
  ];
}
function Branch() {
  return (
    <svg
      className="branch"
      viewBox="0 0 170 88"
      aria-hidden="true"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.2"
    >
      <path d="M2 84Q50 41 149 21M42 56Q47 31 71 9M73 44Q85 59 133 61M100 34Q118 29 125 4" />
      {[
        [35, 60, -96],
        [46, 44, -42],
        [61, 21, -26],
        [60, 48, 18],
        [85, 40, -57],
        [90, 54, 34],
        [105, 56, -13],
        [120, 60, 15],
        [111, 31, -35],
        [132, 25, 8],
        [128, 27, 41],
        [31, 62, 4],
      ].map(([x, y, r], i) => (
        <g
          key={i}
          transform={"translate(" + x + " " + y + ") rotate(" + r + ")"}
        >
          <path
            d="M0 0Q10 -11 29 -3Q14 6 0 0Z"
            fill={i % 3 ? "none" : "currentColor"}
          />
          <path d="M0 0L25 -3" />
        </g>
      ))}
    </svg>
  );
}
function Modal({
  close,
  children,
}: {
  close: () => void;
  children: React.ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  React.useLayoutEffect(() => {
    const previous = document.activeElement;
    const d = ref.current!;
    const title = d.querySelector("h2");
    if (title) {
      title.id = "modal-title";
      d.setAttribute("aria-labelledby", title.id);
    }
    d.showModal();
    return () => {
      d.close();
      if (previous instanceof HTMLElement)
        previous.focus({ preventScroll: true });
    };
  }, []);
  return (
    <dialog
      aria-label={tr("Campaign details")}
      ref={ref}
      onCancel={(e) => {
        e.preventDefault();
        close();
      }}
    >
      <button className="icon close" aria-label={tr("Close")} onClick={close}>
        <X />
      </button>
      {children}
    </dialog>
  );
}
function Picker({
  onPhoto,
  reading,
}: {
  onPhoto: (s: string) => void;
  reading: (x: boolean) => void;
}) {
  const [note, set] = state("");
  return (
    <label className="pick" aria-live="polite">
      <Camera size={17} /> {tr(note) || tr("Choose photo")}
      <input
        type="file"
        disabled={note === "Reading…"}
        aria-label={tr("Choose photo")}
        accept="image/jpeg,image/png,image/webp"
        onChange={async (e) => {
          const f = e.target.files?.[0];
          if (!f) return;
          e.target.value = "";
          reading(true);
          set("Reading…");
          try {
            onPhoto(await upload(f));
            set(tr("Photo ready"));
          } catch {
            set(tr("Try another JPG, PNG or WebP under 12 MB"));
          } finally {
            reading(false);
          }
        }}
      />
    </label>
  );
}
function Editor({ p, save }: { p: Pet; save: (x: Pet) => void }) {
  const [pet, set] = state(p);
  const [reading, setReading] = state(false);
  const change = (patch: Partial<Pet>) => set({ ...pet, ...patch });
  const [photo, setPhoto] = state(p.image);
  const n = (label: string, k: "age" | "fee" | "quantity", max: number) => (
    <label>
      {tr(label)}
      <input
        required
        type="number"
        min={k === "quantity" ? 1 : 0}
        inputMode="numeric"
        max={max}
        defaultValue={k === "age" && !p.name ? undefined : pet[k]}
        onChange={(e) => change({ [k]: +e.target.value })}
      />
    </label>
  );
  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        if (reading || !pet.name.trim() || !photo || !pet.place.trim()) return;
        save({ ...pet, name: pet.name.trim(), image: photo });
      }}
    >
      <small>{tr("Rescue record")}</small>
      <h2>{p.name ? tr("Edit profile") : tr("Add a pet")}</h2>
      <p>
        {tr(
          "One listing per record. Select a photo, enter name and area, then confirm the intake details.",
        )}
      </p>
      <div className="line">
        {photo ? (
          <img className="thumb" src={photo} alt={tr("Selected pet")} />
        ) : (
          <ImagePlus />
        )}
        <Picker onPhoto={setPhoto} reading={setReading} />
      </div>
      <div className="fields">
        <label>
          {tr("Name")}
          <input
            required
            maxLength={32}
            value={pet.name}
            onChange={(e) => change({ name: e.target.value })}
          />
        </label>
        <label>
          {tr("State / city")}
          <input
            required
            maxLength={40}
            value={pet.place}
            onChange={(e) => change({ place: e.target.value })}
          />
        </label>
        <label>
          {tr("Species")}
          <select
            value={pet.cat ? "Cat" : "Dog"}
            onChange={(e) =>
              change({
                cat: e.target.value === "Cat",
                broad: undefined,
                second: undefined,
                primary: undefined,
                other: undefined,
              })
            }
          >
            <option value="Cat">{tr("Cat")}</option>
            <option value="Dog">{tr("Dog")}</option>
          </select>
        </label>
        <label>
          {tr("Sex")}
          <select
            value={pet.sex}
            onChange={(e) => change({ sex: e.target.value })}
          >
            <option value="Male">{tr("Male")}</option>
            <option value="Female">{tr("Female")}</option>
            <option value="Mixed">{tr("Mixed")}</option>
          </select>
        </label>
        {n(tr("Age in months"), "age", 360)}
        {n(tr("Animals listed"), "quantity", 20)}
        {n(tr("Adoption fee · RM"), "fee", 10000)}
        <label>
          {tr("Health")}
          <select
            value={pet.health}
            onChange={(e) => change({ health: +e.target.value })}
          >
            {[
              tr("Healthy"),
              tr("Minor injury / illness"),
              tr("Serious condition"),
            ].map((s, i) => (
              <option key={s} value={i + 1}>
                {s}
              </option>
            ))}
          </select>
        </label>
        <label>
          {tr("Adult size")}
          <select
            value={pet.size}
            onChange={(e) => change({ size: +e.target.value })}
          >
            {[tr("Small"), tr("Medium"), tr("Large"), tr("Extra large")].map(
              (s, i) => (
                <option key={s} value={i + 1}>
                  {s}
                </option>
              ),
            )}
          </select>
        </label>

        <div>
          {(["vax", "worm", "intact"] as const).map((k, i) => (
            <label key={k}>
              <input
                type="checkbox"
                checked={k === "intact" ? !pet[k] : pet[k]}
                onChange={() => change({ [k]: !pet[k] })}
              />
              {[tr("Vaccinated"), tr("Dewormed"), tr("Sterilised")][i]}
            </label>
          ))}
        </div>
      </div>
      <fieldset className="traits">
        <legend>{tr("Optional intake details")}</legend>
        <p>
          {tr(
            "Use recorded facts only. Leave any field unknown to use the six-field estimate.",
          )}
        </p>
        <div className="fields">
          {(["fur", "broad", "second"] as const).map((key, i) => (
            <label key={key}>
              {
                [
                  tr("Fur length"),
                  tr("Primary breed group"),
                  tr("Second breed listed"),
                ][i]
              }
              <select
                value={pet[key] ?? ""}
                onChange={(e) =>
                  change({
                    ...(key === "broad"
                      ? { primary: undefined }
                      : key === "second"
                        ? { other: e.target.value === "0" ? 0 : undefined }
                        : {}),
                    [key]:
                      e.target.value === ""
                        ? undefined
                        : Number(e.target.value),
                  })
                }
              >
                <option value="">{tr("Unknown")}</option>
                {(key === "fur"
                  ? [tr("Short"), tr("Medium"), tr("Long")]
                  : key === "broad"
                    ? [
                        tr("Other named breed"),
                        pet.cat
                          ? tr("Domestic short / medium / long hair")
                          : tr("Mixed breed"),
                      ]
                    : [tr("No"), tr("Yes")]
                ).map((name, j) => (
                  <option key={j} value={key === "fur" ? j + 1 : j}>
                    {name}
                  </option>
                ))}
              </select>
            </label>
          ))}
        </div>
      </fieldset>
      <details className="more">
        <summary>
          {bi("Optional · local context", "Pilihan · konteks setempat")}
        </summary>
        <p>
          {bi(
            "Confirm intake facts only. Missing details keep the previous estimate. Region can reflect unequal access. Never limit care based on this score.",
            "Sahkan maklumat awal sahaja. Jika tidak lengkap, anggaran asal dikekalkan. Akses berbeza mengikut wilayah. Jangan hadkan penjagaan berdasarkan skor ini.",
          )}
        </p>
        <div className="fields">
          <label>
            {bi("Intake region", "Wilayah pendaftaran")}
            <select
              value={pet.area ?? ""}
              onChange={(e) => change({ area: +e.target.value || undefined })}
            >
              <option value="">{tr("Unknown")}</option>
              {[
                "Selangor",
                "Kuala Lumpur",
                "Pulau Pinang",
                "Johor",
                "Perak",
                "Negeri Sembilan / Melaka",
                "Kedah / Perlis",
                "Kelantan / Pahang / Terengganu",
                "Labuan / Sabah / Sarawak",
              ].map((v, i) => (
                <option value={i + 1} key={v}>
                  {v}
                </option>
              ))}
            </select>
          </label>
          <label>
            {bi("Primary listing category", "Kategori utama iklan")}
            <select
              disabled={pet.broad === undefined}
              value={pet.primary ?? ""}
              onChange={(e) =>
                change({
                  primary: e.target.value === "" ? undefined : +e.target.value,
                })
              }
            >
              <option value="">{tr("Unknown")}</option>
              {[
                bi("Other / mixed dog", "Lain-lain / anjing campuran"),
                "Tabby / Calico / Tuxedo / Tortoiseshell",
                bi("Domestic short hair", "Domestik bulu pendek"),
                bi("Domestic medium hair", "Domestik bulu sederhana"),
                bi("Domestic long hair", "Domestik bulu panjang"),
                "Labrador / Golden Retriever",
                "Shih Tzu / Poodle",
                "Terrier / Jack Russell",
                "German Shepherd / Rottweiler / Doberman",
                "Persian",
                "Siamese",
                "American Shorthair / Oriental Shorthair",
                "Bengal",
              ].map(
                (v, i) =>
                  (pet.broad
                    ? pet.cat
                      ? [2, 3, 4].includes(i)
                      : i === 0
                    : pet.cat
                      ? [0, 1, 9, 10, 11, 12].includes(i)
                      : [0, 5, 6, 7, 8].includes(i)) && (
                    <option value={i} key={i}>
                      {v}
                    </option>
                  ),
              )}
            </select>
          </label>
          {pet.second === 1 && (
            <label>
              {bi("Second category", "Kategori kedua")}
              <select
                value={pet.other ?? ""}
                onChange={(e) =>
                  change({
                    other: e.target.value === "" ? undefined : +e.target.value,
                  })
                }
              >
                <option value="">{tr("Unknown")}</option>
                <option value="0">{bi("Other", "Lain-lain")}</option>
                <option value="1">{tr("Mixed breed")}</option>
                <option value="2">
                  {bi("Domestic cat", "Kucing domestik")}
                </option>
              </select>
            </label>
          )}
        </div>
        <fieldset>
          <legend>
            {bi(
              "Coat colours · choose up to three",
              "Warna bulu · pilih sehingga tiga",
            )}
          </legend>
          <div className="marks">
            {[
              "Black",
              "Brown",
              "Golden",
              "Yellow",
              "Cream",
              "Gray",
              "White",
            ].map((c, i) => {
              const mask = pet.coat ?? 0,
                on = !!(mask & (1 << i));
              return (
                <label key={c}>
                  <input
                    type="checkbox"
                    checked={on}
                    disabled={!on && mask.toString(2).split("1").length > 3}
                    onChange={() => change({ coat: mask ^ (1 << i) })}
                  />
                  {bi(
                    c,
                    [
                      "Hitam",
                      "Coklat",
                      "Keemasan",
                      "Kuning",
                      "Krim",
                      "Kelabu",
                      "Putih",
                    ][i],
                  )}
                </label>
              );
            })}
          </div>
        </fieldset>
      </details>
      <label>
        {tr("Public story")}
        <textarea
          maxLength={700}
          rows={4}
          value={pet.story}
          onChange={(e) => change({ story: e.target.value })}
        />
      </label>
      <h3>{tr("Itemised needs · RM")}</h3>
      <div className="fields">
        {categories.map((s, i) => (
          <label key={s}>
            {tr(s)}
            <input
              type="number"
              required
              min={0}
              max={10000}
              inputMode="numeric"
              defaultValue={p.gaps[i]}
              onChange={(e) =>
                change({
                  gaps: pet.gaps.map((v, j) => (i === j ? +e.target.value : v)),
                })
              }
            />
          </label>
        ))}
      </div>
      <p>
        {tr(
          "Only include confirmed needs. Use zero for covered items. Changes stay on this device.",
        )}
      </p>
      <button
        className="primary"
        disabled={reading || !photo || !pet.name.trim() || !pet.place.trim()}
      >
        {tr("Save profile")} <Check size={17} />
      </button>
    </form>
  );
}
function Arena({ p, match }: { p: Pet; match: () => void }) {
  const [events, save] = local<EventRow[]>("wall-v2", []);
  const [times, stamp] = local<number[]>("attempts-v2", []);
  const [photo, setPhoto] = state(p.image),
    [msg, set] = state(""),
    [busy, flag] = state(false);
  const [reading, setReading] = state(false);
  const [amount, choose] = state(5);
  const today = day(),
    rows = events.filter((r) => r.day === today);
  async function enter() {
    flag(true);
    set(tr("Checking photo…"));
    try {
      const img = new Image();
      img.src = photo;
      await img.decode();
      const hash = dhash(draw(img, 9, 8).data()),
        now = Date.now();
      const r = screen(hash, events, times, now);
      if (!stamp([...times.filter((t) => now - t < 60000), now].slice(-20)))
        return set(tr("Storage unavailable."));
      const result = events.length
        ? " · " + r.dist + tr("/64 nearest bit distance")
        : " " + tr("· first photo");
      if (r.reason) {
        set(tr(r.reason) + result);
        return;
      }
      const item = {
        time: now,
        hash,
        day: day(),
        pet: p.name,
        amount,
        image: draw(img, 144, 144).c.toDataURL("image/jpeg", 0.75),
        vote: false,
      };
      if (save([item, ...events].slice(0, 100)))
        set(tr("Challenge entered locally") + result);
      else set(tr("Unable to record entry."));
    } catch {
      set(tr("Photo could not be read."));
    } finally {
      flag(false);
    }
  }
  return (
    <section className="grid">
      <div>
        <img className="hero" src={photo} alt={tr("Challenge entry")} />
        <Picker onPhoto={setPhoto} reading={setReading} />
      </div>
      <div>
        <small>
          {today} {tr("· Today's challenge")}
        </small>
        <h2>
          {
            [
              tr("A quiet Sunday"),
              tr("Monday whiskers"),
              tr("Paws in motion"),
              tr("Favourite corner"),
              tr("In the sunshine"),
              tr("Friday friends"),
              tr("Weekend nap"),
            ][new Date().getDay()]
          }
        </h2>
        <p>
          {tr("Share a pet moment in support of")} {p.name}
          {tr(
            ". Choose a micro-pledge and invite a friend to match it using the studio campaign link.",
          )}
        </p>
        <div className="line">
          {[5, 10, 20].map((a) => (
            <button
              aria-pressed={a === amount}
              className={a === amount ? "chosen" : ""}
              key={a}
              onClick={() => choose(a)}
            >
              RM {a}
            </button>
          ))}
        </div>
        <button className="primary" disabled={busy || reading} onClick={enter}>
          <ShieldCheck size={18} />
          {tr("Check & enter")}
        </button>
        <p role="status">{msg}</p>
        <button className="link" onClick={match}>
          {tr("Invite a matching pledge")} <ArrowUpRight size={16} />
        </button>
        <h3>
          {tr("Today's local wall · RM")} {sum(rows.map((r) => r.amount))}{" "}
          pledged
        </h3>
        {rows.map((r) => (
          <div key={r.time} className="line ruled">
            <img className="thumb" src={r.image} alt="" />
            <b>
              {r.pet} · RM {r.amount}
            </b>
            <button
              disabled={r.vote}
              onClick={() => {
                if (
                  save(events.map((v) => (v === r ? { ...r, vote: true } : v)))
                )
                  set(tr("Local vote recorded."));
              }}
            >
              <Heart size={16} />
              {r.vote ? tr("Voted") : tr("Vote")}
            </button>
          </div>
        ))}
        <p>
          {tr(
            "One vote per entry on this browser. The last 100 entries are checked for repeat photos. Rapid retries may be blocked. Pledges are separate from studio totals and never charged. Local filtering cannot verify people across devices.",
          )}
        </p>
      </div>
    </section>
  );
}
async function poster(p: Pet) {
  await document.fonts.ready;
  const c = document.createElement("canvas");
  c.width = 1600;
  c.height = 2000;
  const g = c.getContext("2d")!,
    img = new Image();
  img.src = p.image;
  await img.decode();
  g.fillStyle = "#FBF9F4";
  g.fillRect(0, 0, 1600, 2000);
  g.fillStyle = "#7E3B59";
  g.font = "bold 44px Sans";
  g.fillText(tr("PAWPULSE / ADOPTION"), 92, 110);
  const scale = Math.max(1416 / img.width, 1110 / img.height);
  g.save();
  g.beginPath();
  g.rect(92, 175, 1416, 1110);
  g.clip();
  g.drawImage(
    img,
    800 - (img.width * scale) / 2,
    730 - (img.height * scale) / 2,
    img.width * scale,
    img.height * scale,
  );
  g.restore();
  g.fillStyle = "#231F1E";
  g.font = "125px Print,serif";
  g.fillText(tr("Meet") + " " + p.name, 92, 1445, 1416);
  g.font = "48px Sans";
  g.fillText(
    p.place + "   /   " + tr(p.sex) + "   /   " + age(p),
    92,
    1542,
    1416,
  );
  g.font = "43px Sans";
  let line = "",
    y = 1650;
  for (const word of p.story.split(/\s+/)) {
    if (g.measureText(line + word).width > 1390 && line) {
      g.fillText(line, 92, y, 1416);
      line = "";
      y += 55;
      if (y > 1780) break;
    }
    line += word + " ";
  }
  if (y <= 1780) g.fillText(line, 92, y, 1416);
  g.fillStyle = "#7E3B59";
  g.fillRect(92, 1850, 1416, 3);
  g.font = "bold 48px Sans";
  g.fillText(
    tr("Interested in adoption? Message the person sharing this poster."),
    92,
    1935,
    1416,
  );
  const el = document.createElement("a");
  el.href = c.toDataURL();
  el.download = "PawPulse-" + p.name + ".png";
  el.click();
}
function Pass({ p }: { p: Pet }) {
  const [tasks, save] = local<{ date: string; kind: string; done: boolean }[]>(
    "care:" + p.id,
    [],
  );
  const [receipt, reserve] = local("pass-v2", false);
  const [msg, set] = state("");
  return (
    <section className="grid">
      <div>
        <small>{tr("Premium · $2.99 once")}</small>
        <h2>{tr("Care & Poster Pass")}</h2>
        <p>
          {tr("Keep")} {p.name}
          {tr(
            "’s care dates together and make a print-ready introduction. Try both tools free here.",
          )}
        </p>
        <div className="ruled between">
          <b>{tr("85% to shelter")}</b>
          <b>$2.54</b>
        </div>
        <div className="ruled between">
          {tr("15% for operations and fees")}
          <b>$0.45</b>
        </div>
        <button
          className="primary"
          disabled={receipt}
          onClick={() => reserve(true)}
        >
          {receipt ? tr("Pass reserved locally") : tr("Reserve pass · $2.99")}
        </button>
        <p>
          {tr(
            "Proposed allocation, rounded to cents. No checkout or transfer. This saves purchase intent only.",
          )}
        </p>
        <img className="mini" src={p.image} alt={p.name} />
        <button
          onClick={async () => {
            set(tr("Rendering…"));
            try {
              await poster(p);
              set(tr("PNG ready. Download requested."));
            } catch {
              set(tr("Could not export this photo."));
            }
          }}
        >
          <Download size={16} />
          {tr("Export poster · 1600 × 2000")}
        </button>
        <p role="status">{msg}</p>
      </div>
      <div>
        <small>{tr("Local calendar")}</small>
        <h2>
          {p.name}
          {tr("’s care")}
        </h2>
        <p>
          {tr(
            "Enter dates agreed with your vet. Dates stay local until you export them.",
          )}
        </p>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            const f = new FormData(e.currentTarget),
              kind = String(f.get("kind")),
              date = String(f.get("date"));
            if (!tasks.some((t) => t.date === date && t.kind === kind)) {
              if (
                save(
                  [...tasks, { date, kind, done: false }].sort((a, b) =>
                    a.date.localeCompare(b.date),
                  ),
                )
              )
                set(tr("Appointment saved locally."));
            } else set(tr("This date is already listed."));
          }}
        >
          <label>
            {tr("Visit")}
            <select name="kind">
              <option value="Vaccination">{tr("Vaccination")}</option>
              <option value="Deworming">{tr("Deworming")}</option>
              <option value="Clinic follow-up">{tr("Clinic follow-up")}</option>
            </select>
          </label>
          <label>
            {tr("Appointment")}
            <input name="date" type="date" max="9999-12-31" required />
          </label>
          <button className="primary">
            <CalendarDays size={16} />
            {tr("Add to calendar")}
          </button>
        </form>
        {tasks.map((t) => (
          <div className="between ruled" key={t.date + t.kind}>
            <label>
              <input
                type="checkbox"
                checked={t.done}
                onChange={() =>
                  save(
                    tasks.map((v) => (v === t ? { ...t, done: !v.done } : v)),
                  )
                }
              />
              {tr(t.kind)} · {t.date}{" "}
              {t.done ? "✓" : t.date < day() ? tr("Overdue") : ""}
            </label>
            <button
              aria-label={tr("Remove date")}
              className="icon"
              onClick={() => save(tasks.filter((v) => v !== t))}
            >
              <X size={16} />
            </button>
          </div>
        ))}
        {!!tasks.some((t) => !t.done) && (
          <button
            onClick={() => {
              try {
                downloadText(
                  "care.ics",
                  calendar(p.id, tasks),
                  "text/calendar;charset=utf-8",
                );
                set(
                  tr(
                    "Calendar download requested. Open the file in your calendar.",
                  ),
                );
              } catch {
                set(tr("Check appointment dates and try again."));
              }
            }}
          >
            <Download size={16} /> {tr("Export open dates")}
          </button>
        )}
        <Costs />
      </div>
    </section>
  );
}
function Costs() {
  const [visits, choose] = state(6);
  const total = [
    ...performance.getEntriesByType("navigation"),
    ...performance.getEntriesByType("resource"),
  ].reduce(
    (bytes, e) =>
      bytes +
      (e.name.startsWith(location.origin + "/")
        ? (e as PerformanceResourceTiming).encodedBodySize || 0
        : 0),
    0,
  );
  return (
    <div className="cost">
      <small>{tr("Monthly · 1,000 active users")}</small>
      <h3>{tr("$0.00 server inference")}</h3>
      <p>
        {tr("Scoring runs on this device. The demo uses free static hosting.")}
      </p>
      <label>
        {tr("Loads per person")}
        <select value={visits} onChange={(e) => choose(+e.target.value)}>
          {[1, 6, 12].map((n) => (
            <option key={n}>{n}</option>
          ))}
        </select>
      </label>
      <p aria-live="polite">
        {total ? (
          <>
            {tr("This page reports")} {total.toLocaleString("en-US")}{" "}
            {tr("encoded bytes. At the same size,")}{" "}
            {((total * visits) / 1e6).toFixed(3)} {tr("GB costs")}{" "}
            <b>${((total * visits * 0.03) / 1e6).toFixed(4)}</b>{" "}
            {tr("on pooled Bunny Asia traffic.")}
          </>
        ) : (
          tr("Page size unavailable.")
        )}
      </p>
      <p>
        {tr(
          "Estimate at $0.03/GB with a $1 monthly account minimum. Cached resources may be counted. Excludes fees, staff and network overhead.",
        )}
      </p>
    </div>
  );
}
const age = (p: Pet) =>
  p.age >= 12
    ? Math.floor(p.age / 12) +
      bi(" yr", " thn") +
      (p.age % 12 ? " " + (p.age % 12) + bi(" mo", " bln") : "")
    : p.age + bi(" mo", " bln");
function Studio({
  p,
  open,
  ledger,
}: {
  p: Pet;
  open: (s: string) => void;
  ledger: Entry[];
}) {
  const [photo, measure] = state<number[]>([]);
  const r = wait(p),
    risk = Math.round(r.p * 100);
  const group = (...indexes: number[]) =>
    indexes.reduce((v, i) => v + (r.terms[i] ?? 0), 0);
  const drivers = (
    r.local
      ? r.terms.map((v, i) => ({ label: contextLabels()[i], v }))
      : [
          { label: tr("Age"), v: group(0, 2, 3, 19, 20, 29) },
          { label: p.cat ? "Cat" : "Dog", v: r.terms[1] },
          { label: tr("Species × age"), v: group(4, 21, 22, 30) },
          { label: p.sex, v: r.terms[5] + r.terms[9] },
          { label: tr("Adult size"), v: r.terms[6] + r.terms[7] },
          { label: tr("Health"), v: r.terms[8] },
          { label: tr("Animals listed"), v: group(10, 28) },
          { label: tr("Breed group"), v: group(11, 12, 15, 16) },
          { label: tr("Fur length"), v: group(13, 14, 17, 18) },
          { label: tr("Breed × age"), v: group(23, 24, 25) },
          { label: tr("Breed × fur"), v: group(26, 27) },
          { label: tr("Calibration"), v: group(31) },
        ]
  ).sort((a, b) => Math.abs(b.v) - Math.abs(a.v));
  const s = photo.length ? booster(p.story, photo) : null;
  return (
    <>
      <section className="grid studio">
        <article className="profile">
          <div className="photo">
            <img
              className="hero"
              src={p.image}
              alt={p.name}
              onLoad={(e) =>
                measure(pixels(draw(e.currentTarget, 64, 64).data()))
              }
            />
            <small className="tag">{tr("Local profile")}</small>
            <button className="edit" onClick={() => open("edit")}>
              <PenLine size={15} /> {tr("Edit profile")}
            </button>
            <div className="caption">
              <h2>{p.name}</h2>
              {tr(p.cat ? "Cat" : "Dog")} &nbsp;·&nbsp; {tr(p.sex)}{" "}
              &nbsp;·&nbsp; {age(p)} &nbsp;·&nbsp; {p.place}
            </div>
          </div>
          <p>{p.story || tr("Add a story in Edit profile.")}</p>
        </article>
        <article className="insights">
          <div className="between">
            <small>
              <ChartNoAxesColumn size={16} /> {tr("Adoption outlook")}
            </small>
            <span className="label">
              {risk >= 40
                ? tr("Review first")
                : risk >= 25
                  ? tr("Watch list")
                  : tr("Routine review")}
            </span>
          </div>
          <div className="line dialrow">
            <div
              className="dial"
              style={{
                background:
                  "conic-gradient(var(--berry) " + risk + "%, #e9dedf 0)",
              }}
            >
              <div>
                {risk}
                <sup>%</sup>
              </div>
            </div>
            <div>
              <h2>{tr("Long-stay risk")}</h2>
              <p>
                {r.local
                  ? bi("Local estimate", "Anggaran setempat")
                  : r.full
                    ? tr("Extended estimate")
                    : tr("Six-field estimate")}{" "}
                {tr("of no adoption within 100 days. Outreach only.")}
              </p>
              <button className="link" onClick={() => open("risk")}>
                {tr("How it’s scored")} <ArrowUpRight size={15} />
              </button>
            </div>
          </div>
          {r.local && (
            <p className="area-note">
              {bi(
                "Region may reflect unequal access. Compare within one service area. Removing it restores the coat and breed estimate.",
                "Wilayah mungkin mencerminkan perbezaan akses. Bandingkan dalam kawasan perkhidmatan yang sama. Kosongkan wilayah untuk anggaran berdasarkan bulu dan baka.",
              )}
            </p>
          )}
          {(p.age >= 84 ||
            (r.local && (p.area ?? 0) >= 5) ||
            r.p >= 0.6 ||
            p.size === 4 ||
            p.quantity > 1 ||
            p.sex === "Mixed") && (
            <p className="notice">
              {tr(
                "Limited evidence for this record. Check manually before prioritising outreach.",
              )}
            </p>
          )}
          <div className="drivers">
            <small>{tr("Largest contributions · log odds")}</small>
            {drivers.slice(0, 3).map(({ label, v }) => (
              <div key={label}>
                <span>{tr(label)}</span>
                <div>
                  <i
                    style={{
                      width:
                        Math.min(
                          100,
                          (100 * Math.abs(v)) /
                            Math.max(
                              ...drivers.map((d) => Math.abs(d.v)),
                              0.01,
                            ),
                        ) + "%",
                    }}
                  />
                </div>
                <b>
                  {v > 0 ? "+" : ""}
                  {v.toFixed(2)}
                </b>
              </div>
            ))}
          </div>
          <div className="fund">
            <div className="between">
              <small>
                <HeartHandshake size={17} /> {tr("Care fund")}
              </small>
              <b>
                RM {sum(balance(p, ledger))} {tr("open")}
              </b>
            </div>
            <div className="needs">
              {balance(p, ledger).map(
                (v, i) =>
                  !!v && (
                    <div key={i}>
                      RM {v}
                      <span>{tr(categories[i])}</span>
                    </div>
                  ),
              )}
            </div>
            <button className="primary wide" onClick={() => open("fund")}>
              {tr("Create fundraising card")} <ArrowRight size={19} />
            </button>
          </div>
        </article>
      </section>
      <Coach key={p.id} image={p.image} />
      <section className="boost">
        <div>
          <small>
            <Feather size={16} /> {tr("Listing review")}
          </small>
          <h2>{tr("Story & photo")}</h2>
          <button className="link" onClick={() => open("edit")}>
            {tr("Improve listing")} <ArrowUpRight size={15} />
          </button>
        </div>
        {s ? (
          <>
            <div>
              <strong>
                {8 - s.tips.length} {tr("of 8 checks")}
              </strong>
              <p>
                {(p.story.match(/[a-zA-Z0-9]+/g) || []).length}{" "}
                {tr("word tokens. Historical median")} {storyStats.median}
                {tr(", middle half")} {storyStats.q25}–{storyStats.q75}{" "}
                {tr(
                  "(Latin letters and digits). Writing and photo cues only. Text checks recognise selected English and Malay words. Verify details before sharing.",
                )}
              </p>
            </div>
            <div>
              {s.tips.map((t) => (
                <div className="tip" key={t}>
                  <Leaf size={15} />
                  {tr(t)}
                </div>
              ))}
              {!s.tips.length && tr("All listing checks met.")}
              <p>
                {tr("Light · contrast · clarity · framing")}
                <br />
                {photo.map(pct).join(" / ")}
              </p>
            </div>
          </>
        ) : (
          tr("Reading image…")
        )}
      </section>
      <Composition />
    </>
  );
}
const kopi: Pet = {
  ...emptyPet,
  name: "Kopi",
  fur: 1,
  broad: 1,
  second: 0,
  image: import.meta.env.BASE_URL + "kopi.webp",
  cat: false,
  place: "Penang",
  age: 30,
  sex: "Male",
  gaps: [35, 0, 60, 0],
  sample: true,
  story:
    "Kopi loves the beach and quiet morning walks. His foster family can take him to a check-up on Saturday. We need RM 60 for the visit and RM 35 for vaccination.",
};

function Composition({ example = false }: { example?: boolean }) {
  const initial = example
    ? [1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0]
    : new Array<number>(12).fill(0);
  const [flags, setFlags] = state<number[]>(initial);
  const score = photoScore(flags);
  const suggestions = [
    { index: 11, value: 0, text: tr("Steady your camera in soft light.") },
    { index: 9, value: 0, text: tr("Move anything blocking the face.") },
    {
      index: 3,
      value: 1,
      text: tr("Try a closer crop with room around the ears."),
    },
    {
      index: 1,
      value: 1,
      text: tr("Choose a relaxed shot with visible eyes."),
    },
  ];
  return (
    <section className="composition">
      <div>
        <small>{tr("Photo lab · Pawpularity")}</small>
        <h2>{tr("Try a different frame")}</h2>
        <p>
          {tr(
            "Tick what you see. Unchecked means absent. These are manual labels for this preview only.",
          )}
        </p>
        <div className="marks" role="group" aria-label={tr("Photo traits")}>
          {photoFlags.map((name, i) => (
            <label key={name}>
              <input
                type="checkbox"
                checked={!!flags[i]}
                onChange={() =>
                  setFlags(flags.map((v, j) => (i === j ? 1 - v : v)))
                }
              />
              {tr(name)}
            </label>
          ))}
        </div>
        <button className="link" onClick={() => setFlags(initial)}>
          {tr("Reset traits")}
        </button>
      </div>
      <div className="estimate">
        <small>{tr("Exploratory score")}</small>
        <div role="status" aria-live="polite">
          <strong>{score.toFixed(2)} / 100</strong>
          {suggestions
            .filter((s) => flags[s.index] !== s.value)
            .map((s) => {
              const delta =
                photoScore(flags.map((v, i) => (s.index === i ? s.value : v))) -
                score;
              return (
                <p key={s.index}>
                  {tr(s.text)}{" "}
                  <b>
                    {delta > 0 ? "+" : ""}
                    {delta.toFixed(2)} pts
                  </b>
                </p>
              );
            })}
        </div>
        <p>
          {tr(
            "Each difference changes one trait. On 9,912 photos the model did no better than the mean by RMSE. Associations can reverse. Never hide eyes to chase points. No view or donation forecast.",
          )}
        </p>
      </div>
    </section>
  );
}
function Practice() {
  const [months, setMonths] = state(kopi.age);
  return (
    <details className="practice">
      <summary>{tr("Explore Kopi’s example plan")}</summary>
      <div className="case">
        <img src={kopi.image} alt={tr("Editorial dog photo for the example")} />
        <div>
          <small>{tr("Fictional case · No pledges")}</small>
          <h2>Kopi · {kopi.place}</h2>
          <p>{tr(kopi.story)}</p>
          <label>
            {tr("Kopi’s age · months ·")} {months}
            <input
              type="range"
              min="1"
              max="120"
              value={months}
              onChange={(e) => setMonths(+e.target.value)}
            />
          </label>
          <strong role="status">
            {tr("Long-stay risk ·")} {pct(wait({ ...kopi, age: months }).p)}
          </strong>
          <p>
            {tr(
              "Male dog · Medium · Healthy · Short fur · Mixed breed · Historical 100-day estimate for outreach review.",
            )}
          </p>
        </div>
      </div>
      <Composition example />
    </details>
  );
}
function contextLabels() {
  return isMalay()
    ? [
        "Butiran asas",
        "Bulu dan baka",
        "Lengkung umur",
        "Julat umur",
        "Julat mengikut spesies",
        "Ciri spesies",
        "Ciri umur",
        "Interaksi baka",
        "Wilayah",
        "Corak",
        "Kategori utama",
        "Baka kedua",
        "Bilangan",
        "Warna",
        "Penentukuran",
      ]
    : [
        "Intake",
        "Coat & breed",
        "Age curves",
        "Age bands",
        "Species bands",
        "Species traits",
        "Age traits",
        "Breed interactions",
        "Region",
        "Pattern",
        "Primary group",
        tr("Second breed"),
        "Quantity",
        "Colour",
        tr("Calibration"),
      ];
}
function App() {
  const [ms, lang] = state(isMalay());
  const [ready, offline] = state(false);
  useEffect(() => {
    if (import.meta.env.PROD && "serviceWorker" in navigator) {
      (navigator.serviceWorker.controller
        ? navigator.serviceWorker.ready
        : navigator.serviceWorker
            .register("./sw.js")
            .then(() => navigator.serviceWorker.ready)
      )
        .then(() => offline(true))
        .catch(() => offline(false));
    }
  }, []);
  const [pets, save] = local<Pet[]>("pets", []),
    [id, select] = state(pets[0]?.id);
  const p = pets.find((x) => x.id === id) ?? emptyPet;
  const [ledger, record] = local<Entry[]>("ledger", []);
  const [error, showError] = state("");
  useEffect(() => {
    if (error) document.querySelector<HTMLElement>('[role="alert"]')?.focus();
  }, [error]);
  useEffect(() => {
    const fail = () =>
      showError(
        tr(
          "Save failed. Reload if another tab changed this record or check browser storage.",
        ),
      );
    window.addEventListener("paw-storage-error", fail);
    return () => window.removeEventListener("paw-storage-error", fail);
  }, []);
  const [tab, go] = state(0),
    [modal, open] = state(""),
    [shared, view] = state<Card | null>(null);
  useEffect(() => {
    function handle() {
      if (location.hash)
        try {
          view(parse(location.hash));
          open("shared");
        } catch {
          open("invalid");
        }
      else open("");
    }
    handle();
    window.addEventListener("hashchange", handle);
    return () => window.removeEventListener("hashchange", handle);
  }, []);
  const close = () => {
    open("");
    showError("");
    if (location.hash) history.replaceState(null, "", location.pathname);
  };
  const tabs = [tr("Shelter Studio"), tr("Paw Challenge"), tr("Care Pass")];
  const r = wait(p);
  async function readCard(file: File) {
    if (file.size > 48500) return open("invalid");
    try {
      const hash = (await file.text()).trim();
      const data = parse(hash);
      view(data);
      open("shared");
    } catch {
      open("invalid");
    }
  }
  return (
    <>
      <button
        className="skip"
        onClick={() => document.querySelector("main")?.focus()}
      >
        {tr("Skip to workspace")}
      </button>
      <header>
        <div className="between wrap">
          <div className="logo">
            <PawPrint size={33} fill="currentColor" />
            PawPulse <small>EDGE</small>
          </div>
          <nav>
            {tabs.map((x, i) => (
              <button
                key={i}
                aria-current={tab === i ? "page" : undefined}
                onClick={() => go(i)}
              >
                {x}
              </button>
            ))}
          </nav>
          <div className="utilities">
            <button
              className="locale"
              lang={ms ? "en" : "ms"}
              aria-label={ms ? "English" : "Bahasa Melayu"}
              onClick={() => {
                setLocale(!ms);
                lang(!ms);
              }}
            >
              {ms ? "English" : "Bahasa Melayu"}
            </button>
            <button className="status" onClick={() => open("cost")}>
              <LockKeyhole size={14} />
              {ready
                ? bi("Offline ready", "Sedia luar talian")
                : tr("On device")}
              <ChevronRight size={14} />
            </button>
          </div>
        </div>
      </header>
      <main className="wrap" tabIndex={-1}>
        {error && !modal && (
          <p role="alert" tabIndex={-1}>
            {error}
          </p>
        )}
        <div className="heading between">
          <div>
            <small>{tr("Malaysia / Rescue workspace")}</small>
            <h1>
              {
                [tr("Shelter studio"), tr("Paw challenge"), tr("Care pass")][
                  tab
                ]
              }
              <em>.</em>
            </h1>
          </div>
          <Branch />
          <button onClick={() => open("new")}>
            <Plus size={18} />
            {tr("Add pet")}
          </button>
        </div>
        {!pets.length ? (
          <>
            <section className="grid welcome">
              <div>
                <small>
                  {
                    [
                      tr("Start a care plan"),
                      tr("Bring your community together"),
                      tr("Plan the next visit"),
                    ][tab]
                  }
                </small>
                <h2>
                  {
                    [
                      tr("One photo. A clear way to help."),
                      tr("Invite a matching pledge."),
                      tr("Keep care dates close."),
                    ][tab]
                  }
                </h2>
                <p>
                  {
                    [
                      tr(
                        "Add a rescue record to see the long-stay estimate, itemise care costs and share a pledge card.",
                      ),
                      tr(
                        "Add a pet to enter the daily photo challenge. Duplicate checks and votes stay on this device.",
                      ),
                      tr(
                        "Add a pet to organise appointments and export a printable adoption poster.",
                      ),
                    ][tab]
                  }
                </p>
                <button className="primary" onClick={() => open("new")}>
                  {tr("Start with a photo")} <Camera size={18} />
                </button>
                <p>{tr("Private by default. No account or card required.")}</p>
                <CommunityFund />
              </div>
              <img
                src={kopi.image}
                className="hero"
                alt={tr("A dog at the beach, editorial photograph")}
              />
            </section>
            {tab === 0 && <Practice />}
          </>
        ) : (
          <>
            <div
              className="pets"
              role="group"
              aria-label={tr("Rescue records")}
            >
              {[...pets]
                .sort(
                  (a, b) =>
                    Number(sum(balance(b, ledger)) > 0) -
                      Number(sum(balance(a, ledger)) > 0) ||
                    wait(b).p - wait(a).p,
                )
                .map((x) => (
                  <button
                    key={x.id}
                    aria-pressed={x.id === id}
                    className={x.id === id ? "active" : ""}
                    onClick={() => select(x.id)}
                  >
                    <img src={x.image} alt="" />
                    {x.name}
                  </button>
                ))}
              <span>{tr("Open needs first · by risk")}</span>
            </div>
            {tab === 0 ? (
              <Studio
                key={p.id + p.image.slice(-64) + p.image.length}
                p={p}
                open={open}
                ledger={ledger}
              />
            ) : tab === 1 ? (
              <Arena key={p.id} p={p} match={() => open("fund")} />
            ) : (
              <Pass key={p.id} p={p} />
            )}
          </>
        )}
        <label className="pick">
          {tr("Open campaign file")}
          <input
            aria-label={tr("Open campaign file")}
            type="file"
            accept=".pawpulse,text/plain"
            onChange={(e) => {
              const f = e.target.files?.[0];
              e.target.value = "";
              if (f) void readCard(f);
            }}
          />
        </label>
        <footer className="between">
          <span>
            {tr("Local workspace ·")} {r.source}{" "}
            {tr("· On-device scoring · No live payments")}
          </span>
          <button className="link" onClick={() => open("cost")}>
            {tr("Costs & privacy")} <ArrowUpRight size={14} />
          </button>
        </footer>
      </main>
      {modal && (
        <Modal key={modal + (shared?.id ?? "")} close={close}>
          {error && (
            <p role="alert" tabIndex={-1}>
              {error}
            </p>
          )}
          {modal === "cost" && (
            <>
              <h2>{tr("On your device")}</h2>
              <Costs />
              <p>
                {tr(
                  "No tracking or remote inference. Records stay in browser storage until site data is cleared. Campaign links include public fields in the URL fragment. Recipients can read and modify them. Always verify needs independently.",
                )}
              </p>
            </>
          )}
          {modal === "risk" && (
            <>
              <small>{r.source} · AdoptionSpeed 4</small>
              <h2>{tr("Behind the score")}</h2>
              <p>
                {r.local
                  ? bi(
                      "Context model. Regional and breed differences can reflect unequal exposure. Compare within your service area.",
                      "Model konteks. Perbezaan wilayah dan baka boleh mencerminkan pendedahan yang tidak sama. Bandingkan dalam kawasan perkhidmatan anda.",
                    )
                  : r.full
                    ? tr(
                        "Extended model with coat and breed details. The final term calibrates the total using held-out training predictions.",
                      )
                    : tr(
                        "Six-field model. Add all three optional details to use the extended model.",
                      )}{" "}
                {tr(
                  "Contributions in log-odds relative to the training mean. Positive terms increase estimated long-stay risk. Use this for outreach review only, never to deny care. 14,993 listings across five folds with disjoint rescuers. Matching descriptions removed from training within each fold. Ranking can reflect bias. Review bands at 25% and 40% are editorial choices.",
                )}
              </p>
              <div className="between">
                {tr("Baseline")}
                <b>{r.base.toFixed(3)}</b>
              </div>
              {r.terms.map((v, i) => (
                <div className="between ruled" key={i}>
                  {r.local ? contextLabels()[i] : tr(labels[i])}
                  <b>{v.toFixed(3)}</b>
                </div>
              ))}
              <p>
                {tr("Logistic transform of")}{" "}
                {(sum(r.terms) + r.base).toFixed(3)} = {pct(r.p)}
              </p>
            </>
          )}
          {(modal === "edit" || modal === "new") && (
            <Editor
              p={
                modal === "edit" ? p : { ...emptyPet, id: crypto.randomUUID() }
              }
              save={(x) => {
                if (
                  ledger.some(
                    (l) =>
                      l.id === x.id &&
                      sum(
                        ledger
                          .filter(
                            (v) =>
                              v.id === x.id &&
                              v.i === l.i &&
                              v.statement !== "refunded",
                          )
                          .map((v) => v.amount),
                      ) > x.gaps[l.i],
                  )
                )
                  return showError(
                    tr(
                      "Keep the budget at or above allocated amounts. Only pending pledges can be undone.",
                    ),
                  );
                if (
                  save(
                    modal === "new"
                      ? [...pets, x]
                      : pets.map((v) => (v.id === x.id ? x : v)),
                  )
                ) {
                  select(x.id);
                  close();
                }
              }}
            />
          )}
          {(modal === "fund" || (modal === "shared" && shared)) && (
            <Campaign
              p={modal === "fund" ? p : shared!}
              ledger={ledger}
              record={record}
            />
          )}
          {modal === "invalid" && (
            <>
              <h2>{tr("Check the link")}</h2>
              <p>{tr("This campaign link is incomplete or invalid.")}</p>
            </>
          )}
        </Modal>
      )}
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
