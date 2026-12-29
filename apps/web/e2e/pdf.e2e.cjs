// PDF in, redacted PDF out. Makes a PDF, redacts it in the app, then checks the result the way an attacker would:
// no text layer, and no redacted value readable by OCR (needs pdftotext, pdftoppm and tesseract).
//   BASE_URL=http://localhost:3000 node e2e/pdf.e2e.cjs [output folder]
const { chromium } = require("playwright");
const { execFileSync } = require("node:child_process");
const fs = require("node:fs"), os = require("node:os"), path = require("node:path");

const BASE = process.env.BASE_URL || "http://localhost:3000";
const out = process.argv[2] || fs.mkdtempSync(path.join(os.tmpdir(), "redactd-pdf-"));
const SECRETS = ["priya.raman@example.org", "078-05-1120", "4111 1111 1111 1111", "+1 (415) 555-0132", "wm.okafor@example.net", "GB82 WEST 1234 5698 7654 32"];
const HTML = `<body style="font-family:serif;margin:0">
<h1 style="font-family:sans-serif">Employee record</h1>
<p>Please write to priya.raman@example.org about the file. The social security number is 078-05-1120, and the card on record is 4111 1111 1111 1111.</p>
<p style="text-align:justify;width:420px">This justified paragraph stretches its spaces so that the telephone number +1 (415) 555-0132 lands in an unexpected place on the line, which is a good test.</p>
<p style="font-size:8px;font-family:monospace">Small print: wm.okafor@example.net</p>
<table style="font-family:sans-serif;font-weight:bold;font-size:22px"><tr><td>IBAN</td><td style="padding-left:60px">GB82 WEST 1234 5698 7654 32</td></tr></table>
<div style="transform:rotate(-12deg);margin:70px 40px;font-style:italic">Signed copy sent to priya.raman@example.org</div>
<div style="break-before:page">Second page. Contact priya.raman@example.org again. Nothing else here is private.</div></body>`;

const read = (file, name) => {
  execFileSync("pdftoppm", ["-r", "200", "-png", file, path.join(out, name)]);
  return fs.readdirSync(out).filter((f) => f.startsWith(name + "-") && f.endsWith(".png")).sort()
    .map((f) => execFileSync("tesseract", [path.join(out, f), "-"], { stdio: ["ignore", "pipe", "ignore"] }).toString()).join("\n");
};
const squash = (s) => s.toLowerCase().replace(/[^a-z0-9]/g, "");

(async () => {
  const browser = await chromium.launch(), page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const errors = []; page.on("pageerror", (e) => errors.push(e.message)); page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
  const maker = await browser.newPage();
  await maker.setContent(HTML);
  const input = path.join(out, "input.pdf");
  await maker.pdf({ path: input, format: "A4", margin: { top: "20mm", left: "20mm", right: "20mm", bottom: "20mm" } });
  const before = squash(read(input, "before"));
  const readable = SECRETS.filter((s) => before.includes(squash(s)));

  const uploads = []; page.on("request", (r) => { if (r.url().includes("/v1/extract")) uploads.push(r.url()); });
  await page.goto(`${BASE}/redact`);
  await page.locator('input[type="file"]').first().setInputFiles(input);
  await page.getByText("input.pdf").first().waitFor();
  await page.getByTestId("scan").click();
  const button = page.getByRole("button", { name: "Download PDF" }).first();
  await button.waitFor({ timeout: 120000 });
  for (let i = 0; i < 100 && !(await button.isEnabled()); i++) await page.waitForTimeout(100);
  const [download] = await Promise.all([page.waitForEvent("download"), button.click()]);
  const output = path.join(out, "output.pdf");
  await download.saveAs(output);
  await page.screenshot({ path: path.join(out, "app.png") });

  const layer = execFileSync("pdftotext", [output, "-"]).toString().trim();
  const after = squash(read(output, "after"));
  const raw = fs.readFileSync(output).toString("latin1");
  const checks = {
    "OCR can read the secrets in the original": readable.length >= SECRETS.length - 1,
    "output has no text layer": layer === "",
    "output has no readable secret (OCR)": SECRETS.every((s) => !after.includes(squash(s))),
    "output bytes hold no secret": SECRETS.every((s) => !raw.includes(s)),
    "other text survives": after.includes("employeerecord") && after.includes("secondpage") && after.includes("nothingelsehereisprivate"),
    "the file was not uploaded": uploads.length === 0,
    "no page errors": errors.length === 0,
  };
  console.log(checks, { readable: readable.length, leaked: SECRETS.filter((s) => after.includes(squash(s))), errors });
  await browser.close();
  console.log("output in", out);
  process.exit(Object.values(checks).every(Boolean) ? 0 : 1);
})();
