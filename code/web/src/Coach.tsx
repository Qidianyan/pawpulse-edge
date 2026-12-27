import { useState, useEffect } from "react";
import { bi } from "./lang";
import { draw } from "./engine";
import { visual, photoGuide } from "./vision";
import { ScanEye } from "lucide-react";
export function Coach({ image }: { image: string }) {
  const [x, set] = useState<number[] | null>(null);
  useEffect(() => {
    const im = new Image();
    let active = true;
    set(null);
    im.src = image;
    im.decode()
      .then(() => {
        if (active)
          set(
            visual(draw(im, 64, 64).data(), im.naturalWidth / im.naturalHeight),
          );
      })
      .catch(() => {
        if (active) set([]);
      });
    return () => {
      active = false;
    };
  }, [image]);
  if (!x || !x.length)
    return (
      <p role="status">
        {x
          ? bi("Could not read image.", "Foto gagal dibaca.")
          : bi("Measuring photo…", "Mengukur foto…")}
      </p>
    );
  const { score, terms } = photoGuide(x);
  const advice = [
    [
      bi("Light", "Cahaya"),
      x[0] * 100,
      "%",
      x[0] < 0.33 || x[0] > 0.73 || x[11] + x[12] > 0.32
        ? bi(
            "Try soft side light to preserve detail in the fur.",
            "Cuba cahaya lembut dari sisi untuk mengekalkan butiran bulu.",
          )
        : "",
    ],
    [
      bi("Contrast", "Kontras"),
      x[1] * 100,
      "%",
      x[1] < 0.16
        ? bi(
            "Choose a background that contrasts with the coat.",
            "Pilih latar yang berbeza dengan warna bulu.",
          )
        : "",
    ],
    [
      bi("Edge detail", "Perincian"),
      x[2] * 100,
      "",
      x[2] < 0.06
        ? bi(
            "Check eye focus and steady the camera.",
            "Semak fokus mata dan stabilkan kamera.",
          )
        : "",
    ],
    [
      bi("Centre detail", "Perincian tengah"),
      x[3],
      "×",
      x[3] < 0.95
        ? bi(
            "Try a tighter frame with space for ears and paws.",
            "Cuba bingkai lebih dekat dengan ruang untuk telinga dan kaki.",
          )
        : "",
    ],
    [
      bi("Warmth", "Kehangatan"),
      x[4] * 100,
      "",
      Math.abs(x[4]) > 0.16
        ? bi(
            "Try daylight for natural colours.",
            "Cuba cahaya siang untuk warna semula jadi.",
          )
        : "",
    ],
    [bi("Width / height", "Lebar / tinggi"), Math.exp(x[5]), "×", ""],
  ] as const;
  const tips = advice.map((r) => r[3]).filter(Boolean);
  return (
    <section className="coach">
      <small>
        <ScanEye size={18} />
        {bi("Photo coach · on device", "Panduan foto · pada peranti")}
      </small>
      <h2>{bi("Before you share", "Sebelum berkongsi")}</h2>
      <div className="metrics">
        {advice.map(([name, value, unit]) => (
          <div key={name}>
            {name}
            <strong>
              {value.toFixed(unit === "×" ? 2 : 1)}
              {unit}
            </strong>
          </div>
        ))}
      </div>
      <p>
        {tips.length
          ? tips.slice(0, 2).join(" ")
          : bi(
              "Check the eyes and remove distracting objects or personal details before sharing.",
              "Semak mata dan alihkan gangguan atau butiran peribadi sebelum berkongsi.",
            )}
      </p>
      <details>
        <summary>
          {bi("Historical photo estimate", "Anggaran sejarah foto")} ·{" "}
          <b data-photo-score>{score.toFixed(2)}</b> / 100
        </summary>
        <p>
          {bi(
            "A weak association with Pawpularity across 9,912 photos. Tips are photographic checks, not predicted gains. Edge detail can come from background clutter. This never changes care priorities.",
            "Hubungan lemah dengan Pawpularity bagi 9,912 foto. Petua ialah semakan foto dan tidak menjamin peningkatan. Latar yang sibuk juga menambah perincian. Keutamaan penjagaan tidak berubah.",
          )}
        </p>
        <p>
          {bi(
            "Estimated point contributions relative to average features",
            "Anggaran sumbangan mata berbanding ciri purata",
          )}
        </p>
        {advice.map(([name], i) => (
          <div className="between" key={name}>
            {name}
            <b>
              {terms[i] > 0 ? "+" : ""}
              {terms[i].toFixed(2)}
            </b>
          </div>
        ))}
      </details>
    </section>
  );
}
