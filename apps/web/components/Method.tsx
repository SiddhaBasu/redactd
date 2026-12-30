// What happens to a document, step by step, with its limits. Static: the example is made up.
const STEPS: [string, string, string][] = [
  ["Find", "Patterns catch emails, cards and ID numbers, some verified by checksum. A small AI model catches what depends on context: names and places.", "Priya Raman (priya@acme.com) met the Federal Reserve in Q3 2025."],
  ["Filter", "Public bodies and reporting periods stay visible. Findings the model is unsure of are left out or listed for you to check.", "Federal Reserve ✓ stays   ·   Q3 2025 ✓ stays"],
  ["Link", "A name found once is looked for everywhere, so a later “Priya” is caught too.", "Priya Raman → also “Priya”, “Raman”"],
  ["Check", "You see every finding. Hover a placeholder for the original, keep or add with a click.", "[NAME_1] ⟵ hover: Priya Raman"],
  ["Replace", "Each value gets its own placeholder. In a PDF or picture the pixels are painted over, so nothing is left underneath.", "[NAME_1] ([CONTACT_1]) met the Federal Reserve in Q3 2025."],
  ["Re-check", "The output is searched again for every hidden value. If one is still there, the download is blocked.", "Leak check passed"],
];

export function Method() {
  return (
    <div className="mt-12" id="method">
      <h3 className="text-xl font-semibold">The method</h3>
      <ol className="mt-4 grid gap-3 md:grid-cols-2 lg:grid-cols-3">
        {STEPS.map(([name, what, example], i) => (
          <li key={name} className="card min-w-0 p-4">
            <h4 className="font-semibold">{i + 1}. {name}</h4>
            <p className="mt-1 text-sm muted">{what}</p>
            <p className="mono mt-3 break-words rounded p-2 text-xs" style={{ background: "var(--surface-2)" }}>{example}</p>
          </li>
        ))}
      </ol>
      <p className="mt-4 max-w-2xl text-sm muted"><strong style={{ color: "var(--fg)" }}>What it cannot do.</strong> No detector finds everything, and it sometimes hides harmless words. Signatures, faces and handwriting are not found. Text read from pictures (beta) has more mistakes than text from a file. Always look before you share.</p>
    </div>
  );
}
