import { useState } from "react";
import { Download } from "lucide-react";
import { bi, tr } from "./lang";
import { type Card, categories, sum } from "./engine";

export async function renderPoster(
  p: Card,
  gaps: number[],
  format: number,
  office: string,
) {
  const c = document.createElement("canvas"),
    g = c.getContext("2d")!;
  const W = 1080,
    H = [1350, 1920, 1528][format],
    scale = format === 2 ? 2 : 1;
  c.width = W * scale;
  c.height = H * scale;
  g.scale(scale, scale);
  const im = new Image();
  im.src = p.image;
  await Promise.all([
    im.decode(),
    document.fonts.load("600 72px Print"),
    document.fonts.load("600 36px Sans"),
  ]);
  const wine = "#70324e",
    paper = "#fff9f0",
    ink = "#29201f",
    mint = "#b8dec9",
    white = "#fff";
  function rect(
    x: number,
    y: number,
    w: number,
    h: number,
    color: string,
    r = 0,
  ) {
    g.fillStyle = color;
    g.beginPath();
    g.roundRect(x, y, w, h, r);
    g.fill();
  }
  function text(
    value: string,
    x: number,
    y: number,
    size: number,
    color = ink,
    max = 936,
    style = "Sans",
    align: CanvasTextAlign = "left",
  ) {
    g.fillStyle = color;
    g.textAlign = align;
    g.font = "600 " + size + "px " + style;
    let line = value.replace(/[\r\n\t]/g, " ").trim();
    while (g.measureText(line).width > max && size > 26)
      g.font = "600 " + --size + "px " + style;
    if (g.measureText(line).width > max) {
      while (line && g.measureText(line + "…").width > max)
        line = Array.from(line).slice(0, -1).join("");
      line += "…";
    }
    g.fillText(line, x, y);
  }
  const margin = format === 1 ? 260 : 0;
  rect(0, 0, W, H, paper);
  rect(0, 0, W, margin + 455, wine);
  text(
    "PAWPULSE   /   " + bi("CARE FUND", "DANA PENJAGAAN"),
    72,
    margin + 76,
    32,
    white,
    620,
  );
  text(
    new Date().toISOString().slice(0, 10) + " UTC",
    1008,
    margin + 76,
    27,
    paper,
    300,
    "Sans",
    "right",
  );
  const height = H - margin * 2 - 907;
  g.save();
  rect(68, margin + 116, 944, height, "#e6d4ce", 44);
  g.clip();
  const fit = Math.min(944 / im.width, height / im.height);
  const fill = Math.max(944 / im.width, height / im.height);
  g.filter = "blur(26px)";
  g.drawImage(
    im,
    68 + (944 - im.width * fill) / 2,
    margin + 116 + (height - im.height * fill) / 2,
    im.width * fill,
    im.height * fill,
  );
  g.filter = "none";
  g.drawImage(
    im,
    68 + (944 - im.width * fit) / 2,
    margin + 116 + (height - im.height * fit) / 2,
    im.width * fit,
    im.height * fit,
  );
  g.restore();
  let y = margin + height + 200;
  text(p.name, 72, y, 76, wine, 620, "Print");
  text(p.place, 1008, y, 34, ink, 285, "Sans", "right");
  const need = sum(gaps),
    total = sum(p.gaps),
    allocated = total - need;
  text(
    "RM " + need + " " + bi("still open", "masih diperlukan"),
    72,
    y + 72,
    48,
    ink,
    600,
  );
  text(
    bi("Goal", "Sasaran") + " RM " + total,
    1008,
    y + 72,
    32,
    wine,
    320,
    "Sans",
    "right",
  );
  rect(72, y + 100, 936, 22, "#eadfe0", 11);
  if (allocated) rect(72, y + 100, (936 * allocated) / total, 22, wine, 11);
  text(bi("Pledges", "Ikrar") + "  RM " + allocated, 72, y + 168, 30, wine);
  text(
    bi("Open / Goal", "Baki / Sasaran"),
    1008,
    y + 168,
    30,
    wine,
    440,
    "Sans",
    "right",
  );
  for (let i = 0; i < 4; i++) {
    const h = y + 224 + 47 * i;
    text(tr(categories[i]), 72, h, 32);
    text(
      "RM " + gaps[i] + "  /  " + p.gaps[i],
      1008,
      h,
      32,
      ink,
      410,
      "Sans",
      "right",
    );
  }
  const amounts = need
    ? [...new Set([5, 15, 35].map((n) => Math.min(n, Math.max(...gaps))))]
    : [];

  if (need) {
    text(bi("Offer", "Ikrar"), 72, y + 464, 35);
    amounts.forEach((v, i) => {
      rect(312 + i * 236, y + 412, 210, 72, mint, 36);
      text("RM " + v, 417 + i * 236, y + 460, 35, ink, 198, "Sans", "center");
    });
  } else
    text(
      bi(
        "All needs allocated · check receipts",
        "Semua keperluan diikrarkan · semak resit",
      ),
      72,
      y + 463,
      38,
    );
  rect(0, y + 518, W, H - y - 518, wine);
  text(
    office ||
      bi(
        "Contact the shelter through the organiser",
        "Hubungi pusat perlindungan melalui penganjur",
      ),
    72,
    y + 583,
    37,
    white,
  );
  text(
    bi(
      "Verify the shelter’s official payment channel directly.",
      "Sahkan saluran bayaran rasmi terus dengan pusat.",
    ),
    72,
    y + 632,
    32,
    paper,
  );
  text(
    bi(
      "Request a receipt. PawPulse collects no money.",
      "Minta resit. PawPulse tidak mengutip wang.",
    ),
    72,
    y + 677,
    31,
    paper,
  );
  return new Promise<Blob>((ok, no) =>
    c.toBlob((b) => (b ? ok(b) : no(Error("PNG"))), "image/png"),
  );
}
export function SharePoster({ p, gaps }: { p: Card; gaps: number[] }) {
  const [office, set] = useState(""),
    [busy, working] = useState(false),
    [msg, note] = useState("");
  async function save(format: number) {
    working(true);
    note("");
    try {
      const blob = await renderPoster(p, gaps, format, office.trim());
      const url = URL.createObjectURL(blob),
        a = document.createElement("a");
      a.href = url;
      a.download =
        "PawPulse-" + ["WhatsApp", "Story", "Print"][format] + ".png";
      a.click();
      setTimeout(() => URL.revokeObjectURL(url), 60000);
      note(tr("PNG ready. Download requested."));
    } catch {
      note(tr("Could not export this photo."));
    } finally {
      working(false);
    }
  }
  return (
    <div className="sharebox">
      <small>{bi("Fundraising poster", "Poster kutipan dana")}</small>
      <p>
        {bi(
          "Get consent to share the photo, name, area and costs. Add only the public shelter name. Check the balance before posting.",
          "Dapatkan izin untuk berkongsi foto, nama, kawasan dan kos. Masukkan nama awam pusat sahaja. Semak baki sebelum berkongsi.",
        )}
      </p>
      <label>
        {bi("Shelter name (optional)", "Nama pusat (pilihan)")}
        <input
          maxLength={40}
          value={office}
          onChange={(e) => set(e.target.value)}
        />
      </label>
      <div>
        {["WhatsApp", "Instagram Story", bi("Print · A4", "Cetak · A4")].map(
          (s, i) => (
            <button key={i} disabled={busy} onClick={() => save(i)}>
              <Download size={16} />
              {s}
            </button>
          ),
        )}
      </div>
      <span role="status">{busy ? tr("Rendering…") : msg}</span>
    </div>
  );
}
