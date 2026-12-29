// Bulk redaction end to end: many files -> one decision per value -> zip + one restore key that opens every file.
// Usage: node e2e/bulk.e2e.cjs [Fast|Standard] [device|server]     (needs `next start` on :3000; the API on :8000 for
// server mode and, when the build points NEXT_PUBLIC_MODEL_BASE at it, for on-device model files)
const { chromium } = require("playwright");
const fs = require("fs"), path = require("path"), os = require("os"), assert = require("assert/strict");
const { execFileSync } = require("child_process");
const BASE = process.env.BASE_URL || "http://localhost:3000";
const [mode = "Fast", where = "device"] = process.argv.slice(2);

(async () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "bulk-"));
  const write = (name, text) => { const p = path.join(dir, name); fs.writeFileSync(p, text); return p; };
  const files = [
    write("priya-refund.txt", "Hi, this is Priya Raman (priya.raman@northgate-mail.com). Refund card 4111 1111 1111 1111 please.\n"),
    write("notes.txt", "Wrote to priya.raman@northgate-mail.com about the card 4111 1111 1111 1111.\n"),
    write("payments.csv", "name,iban\nPriya Raman,GB82WEST12345698765432\n"),
    write("too-big.txt", "x".repeat(1_100_000)),
  ];
  const step = (s) => console.log("  ✓", s);
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 }, acceptDownloads: true });
  const p = await ctx.newPage();
  const errs = []; p.on("pageerror", (e) => errs.push(e.message));
  await p.goto(`${BASE}/bulk`, { waitUntil: "networkidle" });
  await p.getByRole("group", { name: "Where to process" }).getByRole("button", { name: where === "server" ? "Our server" : "This device" }).click();
  await p.getByRole("group", { name: "Detection mode" }).getByRole("button", { name: mode }).click();
  await p.getByTestId("bulk-files").setInputFiles(files);
  const t0 = Date.now();
  await p.getByRole("button", { name: /^Scan 4 files/ }).click();
  await p.getByRole("button", { name: /Download zip/ }).waitFor({ timeout: 8 * 60_000 });
  step(`${mode} on ${where}: scanned in ${((Date.now() - t0) / 1000).toFixed(1)} s`);
  await p.getByText("Larger than 1 MB").waitFor();
  assert.equal(await p.getByRole("button", { name: /Download zip/ }).innerText(), "Download zip (3 files)");
  step("an oversized file fails on its own; the others finish");

  const get = async (click) => { const [d] = await Promise.all([p.waitForEvent("download"), click()]); const to = path.join(dir, d.suggestedFilename()); await d.saveAs(to); return to; };
  const unzip = (z) => JSON.parse(execFileSync("python3", ["-c", "import json,sys,zipfile; z=zipfile.ZipFile(sys.argv[1]); print(json.dumps({n:z.read(n).decode() for n in z.namelist()}))", z], { encoding: "utf8" }));
  let out = unzip(await get(() => p.getByRole("button", { name: /Download zip/ }).click()));
  assert.deepEqual(Object.keys(out), ["document-01-redacted.txt", "document-02-redacted.txt", "document-03-redacted.csv", "report.md"]);
  const all = Object.values(out).join("\n");
  for (const v of ["priya.raman@northgate-mail.com", "4111 1111 1111 1111", "GB82WEST12345698765432", "priya-refund"]) assert.ok(!all.includes(v), `${v} left in the zip`);
  if (mode !== "Fast") assert.ok(!all.includes("Priya Raman"), "name left in the zip");
  const email = out["document-01-redacted.txt"].match(/\[CONTACT_\d+\]/)[0];
  assert.ok(out["document-02-redacted.txt"].includes(email), "same placeholder in both files");
  step("zip holds the redacted files and a report, with one placeholder per value");

  await p.getByLabel(/4111 1111 1111 1111/).uncheck();
  await p.getByLabel("Also redact this text").fill("Refund");
  await p.getByRole("button", { name: "Redact in all files" }).click();
  out = unzip(await get(() => p.getByRole("button", { name: /Download zip/ }).click()));
  assert.ok(out["document-01-redacted.txt"].includes("4111 1111 1111 1111") && out["document-02-redacted.txt"].includes("4111 1111 1111 1111"));
  assert.ok(!out["document-01-redacted.txt"].includes("Refund"));
  step("keeping a value and adding a term apply to every file");

  await p.locator("#bulk-pw").fill("correct horse battery staple");
  const key = await get(() => p.getByRole("button", { name: "Download restore key" }).click());
  for (const i of [0, 1]) {
    await p.goto(`${BASE}/restore`, { waitUntil: "networkidle" });
    await p.locator("#rtext").fill(out[`document-0${i + 1}-redacted.txt`]);
    await p.locator('input[accept=".json,application/json"]').setInputFiles(key);
    await p.locator("#rpw").fill("correct horse battery staple");
    await p.getByRole("button", { name: "Restore", exact: true }).click();
    await p.getByText(fs.readFileSync(files[i], "utf8").trim()).waitFor({ timeout: 30_000 });
  }
  step("one restore key restores every file");

  if (where === "server") {
    const docx = path.join(dir, "letter.docx");
    execFileSync("python3", ["-c", "import docx,sys; d=docx.Document(); d.add_paragraph('Write to tom.ashby@northwind.example today.'); d.save(sys.argv[1])", docx]);
    await p.goto(`${BASE}/bulk`, { waitUntil: "networkidle" });
    await p.getByRole("group", { name: "Where to process" }).getByRole("button", { name: "Our server" }).click();
    await p.getByRole("group", { name: "Detection mode" }).getByRole("button", { name: mode }).click();
    await p.getByTestId("bulk-files").setInputFiles(docx);
    await p.getByRole("button", { name: /^Scan 1 files/ }).click();
    await p.getByRole("button", { name: /Download zip/ }).waitFor({ timeout: 4 * 60_000 });
    out = unzip(await get(() => p.getByRole("button", { name: /Download zip/ }).click()));
    assert.ok(out["document-01-redacted.txt"].startsWith("Write to [CONTACT_1] today."));
    step("a Word file comes back as redacted text");
  }
  await p.setViewportSize({ width: 390, height: 800 });
  assert.equal(await p.evaluate(() => document.documentElement.scrollWidth > innerWidth), false, "no sideways scroll on a phone");
  assert.deepEqual(errs, []);
  await browser.close();
  console.log("bulk e2e passed");
})().catch((e) => { console.error(e); process.exit(1); });
