import { useState } from "react";
import { Clipboard, ArrowUpRight } from "lucide-react";
import {
  balance,
  downloadText,
  reconcile,
  registerCSV,
  categories,
  offers,
  parse,
  share,
  sum,
  intentCode,
  reviewIntent,
  type Card,
  type Entry,
} from "./engine";

export function CommunityFund() {
  return (
    <aside className="cost">
      <small>Independent giving</small>
      <h3>Support SPCA Selangor</h3>
      <p>
        Give directly to the shelter’s general fund. This is separate from
        individual pet pledges. No affiliation, payment tracking or credit
        toward this card.
      </p>
      <a
        href="https://www.spca.org.my/donation-form/"
        target="_blank"
        rel="noopener noreferrer"
      >
        Open official donation form (new tab) <ArrowUpRight size={16} />
      </a>
    </aside>
  );
}

export function Campaign({
  p,
  ledger,
  record,
}: {
  p: Card;
  ledger: Entry[];
  record: (rows: Entry[]) => boolean;
}) {
  const [url, setUrl] = useState(""),
    [msg, setMsg] = useState(""),
    [raw, setRaw] = useState(""),
    [busy, setBusy] = useState(false);
  const shared = p.id.startsWith("shared-");
  const rows = ledger.filter((e) => e.id === p.id),
    gaps = balance(p, ledger),
    total = sum(gaps);
  function commit(next: Entry[], message: string) {
    if (!record(next)) {
      setMsg(
        "Could not save. Check storage or reload if another tab made changes.",
      );
      return false;
    }
    setUrl("");
    setMsg(message);
    return true;
  }
  function download() {
    downloadText(
      "pawpulse-register.csv",
      registerCSV(rows),
      "text/csv;charset=utf-8",
    );
  }
  async function importStatement(file: File) {
    if (file.size > 100000) return setMsg("Choose a statement under 100 KB.");
    setBusy(true);
    setMsg("Checking references…");
    try {
      const { next, changes } = reconcile(await file.text(), p.id, ledger);
      if (changes) commit(next, changes + " statement updates saved locally.");
      else setMsg("No changes. Statement already applied.");
    } catch (e) {
      setMsg((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  async function copy() {
    setBusy(true);
    setMsg("Preparing photo…");
    try {
      const fragment = await share(p, gaps);
      parse(fragment);
      const link = location.origin + location.pathname + fragment;
      setUrl(link);
      try {
        await navigator.clipboard.writeText(link);
        setMsg("Link copied.");
      } catch {
        setMsg("Select the link to copy manually.");
      }
    } catch {
      setMsg("Could not create this link. Try a smaller photo.");
    } finally {
      setBusy(false);
    }
  }
  let candidate: Entry | undefined,
    problem = "";
  if (raw.trim())
    try {
      candidate = reviewIntent(raw, p, ledger);
    } catch (e) {
      problem = (e as Error).message;
    }
  return (
    <>
      <small>Care plan · {shared ? "Shared snapshot" : "On this device"}</small>
      <h2>Care for {p.name}</h2>
      <div className="line">
        <img className="portrait" src={p.image} alt={p.name} />
        <div>
          <b>{p.place}</b>
          <p>{p.story}</p>
        </div>
      </div>
      <h3 aria-live="polite">RM {total} still open</h3>
      <progress
        aria-label="Local pledges toward requested amount"
        max={sum(p.gaps) || 1}
        value={sum(p.gaps) - total}
      />
      <p>
        Unverified amounts. Pledges record intent only. No payment or automatic
        sync. Verify the rescuer independently.
      </p>
      <div className="notice" role="status">
        {msg}
      </div>
      {offers(gaps).map(({ i, gap, amount, choices }) => (
        <form
          key={i + "-" + gap}
          className="ask"
          onSubmit={(e) => {
            e.preventDefault();
            const v = Number(new FormData(e.currentTarget).get("amount"));
            if (Number.isInteger(v) && v >= 1 && v <= gap) {
              commit(
                [
                  ...ledger,
                  {
                    i,
                    id: p.id,
                    amount: v,
                    ref: crypto.randomUUID(),
                    at: new Date().toISOString(),
                    origin: "local",
                  },
                ],
                "RM " + v + " pledged locally for " + categories[i] + ".",
              );
            }
          }}
        >
          <div className="between">
            <b>{categories[i]}</b>
            <span>RM {gap} open</span>
          </div>
          <div className="choices">
            {choices.map((n) => (
              <button
                type="button"
                key={n}
                aria-label={"Set " + categories[i] + " to RM " + n}
                onClick={(e) => {
                  const input = e.currentTarget.form!.elements.namedItem(
                    "amount",
                  ) as HTMLInputElement;
                  input.value = String(n);
                  input.focus();
                }}
              >
                RM {n}
              </button>
            ))}
          </div>
          <div className="plan">
            <label>
              RM for {categories[i]}
              <input
                type="number"
                required
                name="amount"
                min={1}
                max={gap}
                defaultValue={amount}
                inputMode="numeric"
              />
            </label>
            <button className="primary" disabled={busy}>
              Pledge
            </button>
          </div>
        </form>
      ))}
      {!total && (
        <p>
          {sum(p.gaps)
            ? "All items allocated. Verify settlement separately."
            : "No budget entered. Edit the profile to add needs."}
        </p>
      )}
      {!!rows.length && <h3>Intent register</h3>}
      {rows.map((e) => (
        <div key={e.ref} className="ruled">
          <div className="between">
            <b>
              {categories[e.i]} · RM {e.amount}
            </b>
            <button
              className="link"
              disabled={busy || !!e.statement}
              onClick={() =>
                commit(
                  ledger.filter((r) => r !== e),
                  "Pledge removed locally.",
                )
              }
            >
              Undo pledge
            </button>
          </div>
          <span>
            {e.origin === "returned" ? "Returned code" : "Local"} ·{" "}
            {new Date(e.at).toLocaleDateString()} · {e.statement ?? "pending"}
          </span>
          {shared && (
            <label>
              Return code
              <input
                readOnly
                value={intentCode(e)}
                onFocus={(ev) => ev.currentTarget.select()}
              />
              Send this code to the organiser. Undo here cannot recall a sent
              code.
            </label>
          )}
        </div>
      ))}
      {!shared && !!rows.length && (
        <div className="ruled">
          <b>
            Statement total · RM{" "}
            {sum(
              rows
                .filter((e) => e.statement === "settled")
                .map((e) => e.amount),
            )}
          </b>
          <p>From local files only. No verification by PawPulse or SPCA.</p>
          <details>
            <summary>Reconcile with a shelter statement</summary>
            <p>
              Export references for the shelter. Use only their independently
              checked records. Import matched rows only, without donor details.
              Refunds reopen the need.
            </p>
            <button onClick={download}>Export register CSV</button>
            <p>
              Columns in order — reference, currency, amount, status. Use MYR,
              exact whole ringgit and settled or refunded.
            </p>
            <label className="pick">
              Import statement CSV
              <input
                type="file"
                aria-label="Import statement CSV"
                accept=".csv"
                disabled={busy}
                onChange={(e) => {
                  const f = e.target.files?.[0];
                  e.target.value = "";
                  if (f) void importStatement(f);
                }}
              />
            </label>
          </details>
        </div>
      )}
      {!shared && (
        <>
          <button
            className="primary wide"
            disabled={busy || total === 0}
            onClick={copy}
          >
            <Clipboard size={17} /> Copy campaign link
          </button>
          <p>
            Shares the name, area, public story, thumbnail and open needs in an
            editable link. Get permission first. Long links may be truncated.
          </p>
          {url && (
            <>
              <button
                onClick={() =>
                  downloadText(
                    "campaign.pawpulse",
                    new URL(url).hash,
                    "text/plain",
                  )
                }
              >
                Download campaign file
              </button>
              <p>
                For long links, send the file instead. The recipient can choose
                Open campaign file in PawPulse.
              </p>
              <input
                aria-label="Campaign URL"
                value={url}
                readOnly
                onFocus={(e) => e.target.select()}
              />
            </>
          )}
          <label>
            Review a return code
            <input
              value={raw}
              maxLength={110}
              onChange={(e) => setRaw(e.target.value)}
              autoComplete="off"
            />
          </label>
          <p aria-live="polite">
            {problem ||
              (candidate
                ? categories[candidate.i] +
                  " · RM " +
                  candidate.amount +
                  " · unverified intent"
                : "Check the sender before accepting. A code is not a receipt.")}
          </p>
          {candidate && (
            <button
              disabled={busy}
              onClick={() => {
                if (
                  candidate &&
                  commit([...ledger, candidate], "Intent recorded locally.")
                )
                  setRaw("");
              }}
            >
              Accept intent
            </button>
          )}
        </>
      )}
      <CommunityFund />
    </>
  );
}
