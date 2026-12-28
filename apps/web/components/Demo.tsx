"use client";
// Landing page demo: the same letter as written and as it would be shared. All values are made up.
import { useState } from "react";

type Part = string | [type: string, value: string, placeholder: string];
const DOCS: { id: string; team: string; file: string; lines: Part[][] }[] = [
  { id: "hr", team: "HR", file: "offer-letter.txt", lines: [
    ["Dear ", ["name", "Maya Okafor", "[NAME_1]"], ","],
    ["Your first day is ", ["date", "3 March 2027", "[DATE_1]"], "."],
    ["Your pay will go to ", ["fin", "GB29 NWBK 6016 1331 9268 19", "[FIN_ID_1]"], "."],
    ["Questions? Write to ", ["contact", "people@northwind.example", "[CONTACT_1]"], "."],
  ] },
  { id: "legal", team: "Legal", file: "settlement-note.txt", lines: [
    [["name", "Daniel Reyes", "[NAME_1]"], " of ", ["address", "14 Alder Court, Leeds", "[ADDRESS_1]"]],
    ["agrees to settle the claim against ", ["org", "Harbour Logistics Ltd", "[ORG_1]"], "."],
    ["National Insurance number: ", ["gov", "AB 12 34 56 C", "[GOV_ID_1]"]],
    ["Signed on ", ["date", "12 January 2027", "[DATE_1]"], "."],
  ] },
  { id: "finance", team: "Finance", file: "payment-query.txt", lines: [
    ["Card ", ["fin", "4111 1111 1111 1111", "[FIN_ID_1]"], " was charged twice."],
    ["Refund it to account ", ["fin", "0049821774471", "[FIN_ID_2]"], "."],
    ["Cardholder: ", ["name", "Priya Raman", "[NAME_1]"]],
    ["Phone ", ["contact", "(415) 555-0199", "[CONTACT_1]"], "."],
  ] },
];

export function Demo() {
  const [doc, setDoc] = useState(0), [mode, setMode] = useState<"original" | "shared" | "blackout">("shared");
  const d = DOCS[doc];
  return (
    <div className="sheet">
      <div className="flex flex-wrap items-center gap-2 border-b px-4 py-3" style={{ borderColor: "var(--border)", background: "var(--surface-2)" }}>
        <span className="mr-1 hidden gap-1.5 sm:flex" aria-hidden="true">{["#f87171", "#fbbf24", "#34d399"].map((c) => <i key={c} className="dot" style={{ background: c }} />)}</span>
        <div className="seg" role="group" aria-label="Example document">
          {DOCS.map((x, i) => <button key={x.id} type="button" aria-pressed={i === doc} onClick={() => setDoc(i)}>{x.team}</button>)}
        </div>
        <span className="mono ml-auto text-xs muted">{d.file} · {d.lines.flat().filter((x) => typeof x !== "string").length} findings</span>
      </div>
      <div className="min-h-[12.5rem] space-y-2 px-5 py-5 text-[15px] leading-7" aria-live="polite">
        {d.lines.map((line, i) => (
          <p key={`${d.id}-${mode}-${i}`}>{line.map((p, j) => typeof p === "string" ? <span key={j}>{p}</span>
            : mode === "original" ? <span key={j} className={`f t-${p[0]}`}>{p[1]}</span>
            : mode === "shared" ? <span key={j} className="rep demo-hit px-1" style={{ ["--d" as string]: `${200 + i * 180}ms` }}>{p[2]}</span>
            : <span key={j} className="bar demo-hit" style={{ ["--d" as string]: `${i * 180}ms` }}><span className="sr-only">redacted</span><span aria-hidden="true">{p[1]}</span></span>)}</p>
        ))}
      </div>
      <div className="flex flex-wrap items-center gap-2 border-t px-4 py-3" style={{ borderColor: "var(--border)" }}>
        <div className="seg" role="group" aria-label="View">
          {([["original", "As written"], ["shared", "Placeholders"], ["blackout", "Blacked out"]] as const).map(([id, label]) => (
            <button key={id} type="button" aria-pressed={mode === id} onClick={() => setMode(id)}>{label}</button>
          ))}
        </div>
        <span className="ml-auto text-xs muted">Made-up data</span>
      </div>
    </div>
  );
}
