import { SharePoster } from "./SharePoster";
import { tr, bi, isMalay, setLocale } from "./lang";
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
      <small>{tr("Independent giving")}</small>
      <h3>{tr("Support SPCA Selangor")}</h3>
      <p>
        {tr(
          "Give directly to the shelter’s general fund. This is separate from individual pet pledges. No affiliation, payment tracking or credit toward this card.",
        )}
      </p>
      <a
        href="https://www.spca.org.my/donation-form/"
        target="_blank"
        rel="noopener noreferrer"
      >
        {tr("Open official donation form (new tab)")} <ArrowUpRight size={16} />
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
        tr(
          "Could not save. Check storage or reload if another tab made changes.",
        ),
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
    if (file.size > 100000)
      return setMsg(tr("Choose a statement under 100 KB."));
    setBusy(true);
    setMsg(tr("Checking references…"));
    try {
      const { next, changes } = reconcile(await file.text(), p.id, ledger);
      if (changes)
        commit(next, changes + " " + tr("statement updates saved locally."));
      else setMsg(tr("No changes. Statement already applied."));
    } catch (e) {
      setMsg(tr((e as Error).message));
    } finally {
      setBusy(false);
    }
  }
  async function copy() {
    setBusy(true);
    setMsg(tr("Preparing photo…"));
    try {
      const fragment = await share(p, gaps);
      parse(fragment);
      const link = location.origin + location.pathname + fragment;
      setUrl(link);
      try {
        await navigator.clipboard.writeText(link);
        setMsg(tr("Link copied."));
      } catch {
        setMsg(tr("Select the link to copy manually."));
      }
    } catch {
      setMsg(tr("Could not create this link. Try a smaller photo."));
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
      problem = tr((e as Error).message);
    }
  return (
    <>
      <small>
        {tr("Care plan ·")}{" "}
        {shared ? tr("Shared snapshot") : tr("On this device")}
      </small>
      <h2>
        {tr("Care for")} {p.name}
      </h2>
      <div className="line">
        <img className="portrait" src={p.image} alt={p.name} />
        <div>
          <b>{p.place}</b>
          <p>{p.story}</p>
        </div>
      </div>
      <h3 aria-live="polite">
        RM {total} {tr("still open")}
      </h3>
      <progress
        aria-label={tr("Local pledges toward requested amount")}
        max={sum(p.gaps) || 1}
        value={sum(p.gaps) - total}
      />
      <p>
        {tr(
          "Unverified amounts. Pledges record intent only. No payment or automatic sync. Verify the rescuer independently.",
        )}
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
                "RM " +
                  v +
                  " " +
                  tr("pledged locally for") +
                  " " +
                  tr(categories[i]) +
                  ".",
              );
            }
          }}
        >
          <div className="between">
            <b>{tr(categories[i])}</b>
            <span>
              RM {gap} {tr("open")}
            </span>
          </div>
          <div className="choices">
            {choices.map((n) => (
              <button
                type="button"
                key={n}
                aria-label={
                  tr("Set") +
                  " " +
                  tr(categories[i]) +
                  " " +
                  tr("to RM") +
                  " " +
                  n
                }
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
              {tr("RM for")} {tr(categories[i])}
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
              {tr("Pledge")}
            </button>
          </div>
        </form>
      ))}
      {!total && (
        <p>
          {sum(p.gaps)
            ? tr("All items allocated. Verify settlement separately.")
            : tr("No budget entered. Edit the profile to add needs.")}
        </p>
      )}
      {!!rows.length && <h3>{tr("Intent register")}</h3>}
      {rows.map((e) => (
        <div key={e.ref} className="ruled">
          <div className="between">
            <b>
              {tr(categories[e.i])} · RM {e.amount}
            </b>
            <button
              className="link"
              disabled={busy || !!e.statement}
              onClick={() =>
                commit(
                  ledger.filter((r) => r !== e),
                  tr("Pledge removed locally."),
                )
              }
            >
              {tr("Undo pledge")}
            </button>
          </div>
          <span>
            {e.origin === "returned" ? tr("Returned code") : tr("Local")} ·{" "}
            {new Date(e.at).toLocaleDateString()} ·{" "}
            {tr(e.statement ?? "pending")}
          </span>
          {shared && (
            <label>
              {tr("Return code")}
              <input
                readOnly
                value={intentCode(e)}
                onFocus={(ev) => ev.currentTarget.select()}
              />
              {tr(
                "Send this code to the organiser. Undo here cannot recall a sent code.",
              )}
            </label>
          )}
        </div>
      ))}
      {!shared && !!rows.length && (
        <div className="ruled">
          <b>
            {tr("Statement total · RM")}{" "}
            {sum(
              rows
                .filter((e) => e.statement === "settled")
                .map((e) => e.amount),
            )}
          </b>
          <p>
            {tr("From local files only. No verification by PawPulse or SPCA.")}
          </p>
          <details>
            <summary>{tr("Reconcile with a shelter statement")}</summary>
            <p>
              {tr(
                "Export references for the shelter. Use only their independently checked records. Import matched rows only, without donor details. Refunds reopen the need.",
              )}
            </p>
            <button onClick={download}>{tr("Export register CSV")}</button>
            <p>
              {tr(
                "Columns in order — reference, currency, amount, status. Use MYR, exact whole ringgit and settled or refunded.",
              )}
            </p>
            <label className="pick">
              {tr("Import statement CSV")}
              <input
                type="file"
                aria-label={tr("Import statement CSV")}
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
            <Clipboard size={17} /> {tr("Copy campaign link")}
          </button>
          <p>
            {tr(
              "Shares the name, area, public story, thumbnail and open needs in an editable link. Get permission first. Long links may be truncated.",
            )}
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
                {tr("Download campaign file")}
              </button>
              <p>
                {tr(
                  "For long links, send the file instead. The recipient can choose Open campaign file in PawPulse.",
                )}
              </p>
              <input
                aria-label={tr("Campaign URL")}
                value={url}
                readOnly
                onFocus={(e) => e.target.select()}
              />
            </>
          )}
          <label>
            {tr("Review a return code")}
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
                ? tr(categories[candidate.i]) +
                  " · RM " +
                  candidate.amount +
                  " " +
                  tr("· unverified intent")
                : tr(
                    "Check the sender before accepting. A code is not a receipt.",
                  ))}
          </p>
          {candidate && (
            <button
              disabled={busy}
              onClick={() => {
                if (
                  candidate &&
                  commit([...ledger, candidate], tr("Intent recorded locally."))
                )
                  setRaw("");
              }}
            >
              {tr("Accept intent")}
            </button>
          )}
        </>
      )}
      {!shared && sum(p.gaps) > 0 && <SharePoster p={p} gaps={gaps} />}
      <CommunityFund />
    </>
  );
}
