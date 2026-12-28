// The accuracy graphics. Plain HTML and CSS (no chart library), rendered on the server; every value is printed
// next to its mark and repeated in a table.
import { METRICS as M } from "../lib/metrics";
import { Reveal } from "./Reveal";

function Bar({ mode, value, max, label }: { mode: "Fast" | "Standard"; value: number; max: number; label: string }) {
  return (
    <div className="bar-row" title={`${mode}: ${label}`}>
      <span className="bar-name">{mode}</span>
      <span className="bar-track"><span className={`bar-fill ${mode === "Fast" ? "s-fast" : "s-std"}`} style={{ width: `${Math.max(1.5, (value / max) * 100)}%` }} /></span>
      <span className="bar-value">{label}</span>
    </div>
  );
}

export function Charts() {
  const pct = (v: number) => `${v}%`;
  return (
    <div className="mt-8 grid gap-4 lg:grid-cols-2">
      <Reveal className="card p-5 sm:p-6">
        <h3 className="font-semibold">Identifiers found</h3>
        <p className="text-sm muted">Share with at least 90% of its characters covered</p>
        {([["Direct: names, IDs, account numbers", "direct"], ["Indirect: dates, employers, job titles", "indirect"]] as const).map(([name, k]) => (
          <div key={k} className="mt-5 space-y-1.5">
            <p className="text-sm font-medium">{name}</p>
            <Bar mode="Fast" value={M.fast[k]} max={100} label={pct(M.fast[k])} />
            <Bar mode="Standard" value={M.standard[k]} max={100} label={pct(M.standard[k])} />
          </div>
        ))}
      </Reveal>
      <div className="grid gap-4">
        <Reveal className="card p-5 sm:p-6">
          <h3 className="font-semibold">Direct identifiers still readable afterwards</h3>
          <p className="text-sm muted">Total across all {M.docs} documents. Fewer is better.</p>
          <div className="mt-4 space-y-1.5">
            <Bar mode="Fast" value={M.fast.leftReadable} max={M.fast.leftReadable} label={String(M.fast.leftReadable)} />
            <Bar mode="Standard" value={M.standard.leftReadable} max={M.fast.leftReadable} label={String(M.standard.leftReadable)} />
          </div>
        </Reveal>
        <Reveal className="card p-5 sm:p-6">
          <h3 className="font-semibold">It over-redacts, so you check</h3>
          <p className="mt-1 flex items-baseline gap-3"><span className="display text-4xl">{Math.round(M.standard.precision)}%</span>
            <span className="text-sm muted">of the characters Standard highlights were labelled personal data in the test. It is tuned to catch more, and you can keep anything.</span></p>
        </Reveal>
      </div>
      <p className="text-xs muted lg:col-span-2">
        Standard and Fast modes on {M.docs} synthetic English finance documents that were never used for tuning. Your documents will differ, so review before you send.
      </p>
      <details className="text-sm lg:col-span-2">
        <summary className="link cursor-pointer">Show as a table</summary>
        <table className="metrics mt-3">
          <thead><tr><th scope="col">Measure</th><th scope="col">Fast</th><th scope="col">Standard</th></tr></thead>
          <tbody>
            <tr><th scope="row">Direct identifiers found</th><td>{pct(M.fast.direct)}</td><td>{pct(M.standard.direct)}</td></tr>
            <tr><th scope="row">Indirect identifiers found</th><td>{pct(M.fast.indirect)}</td><td>{pct(M.standard.indirect)}</td></tr>
            <tr><th scope="row">Direct identifiers left readable</th><td>{M.fast.leftReadable}</td><td>{M.standard.leftReadable}</td></tr>
            <tr><th scope="row">Highlighted characters that were labelled personal data</th><td>{pct(M.fast.precision)}</td><td>{pct(M.standard.precision)}</td></tr>
          </tbody>
        </table>
      </details>
    </div>
  );
}
