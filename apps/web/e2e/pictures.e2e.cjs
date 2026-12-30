// Screenshots and scans in, redacted copies out, and a hand-drawn box. The output is read back with tesseract
// (the command line one) as an attacker would.   BASE_URL=http://localhost:3000 node e2e/pictures.e2e.cjs [folder]
const { chromium } = require("playwright");
const { execFileSync } = require("node:child_process");
const assert = require("node:assert/strict");
const fs = require("node:fs"), os = require("node:os"), path = require("node:path");
const BASE = process.env.BASE_URL || "http://localhost:3000";
const out = process.argv[2] || fs.mkdtempSync(path.join(os.tmpdir(), "redactd-pic-"));
const SECRETS = ["priya.raman@example.org", "078-05-1120", "4111 1111 1111 1111", "+1 (415) 555-0132"];
const HTML = `<body style="font:18px/2 sans-serif;margin:30px;background:#fff;color:#111"><h2>Account summary</h2>
<div>Email: priya.raman@example.org</div><div>SSN: 078-05-1120</div><div>Card: 4111 1111 1111 1111</div><div>Phone: +1 (415) 555-0132</div>
<div>Nothing on this line is private.</div><div style="margin-top:30px;font:italic 34px serif">Signature here</div></body>`;
const squash = (s) => s.toLowerCase().replace(/[^a-z0-9]/g, "");
const ocr = (png) => squash(execFileSync("tesseract", [png, "-"], { stdio: ["ignore", "pipe", "ignore"] }).toString());

(async () => {
  const b = await chromium.launch(), maker = await b.newPage({ viewport: { width: 700, height: 480 } });
  await maker.setContent(HTML);
  const shot = path.join(out, "shot.png"), scan = path.join(out, "scan.pdf");
  await maker.screenshot({ path: shot });
  // a "scanned" PDF: the page is one picture, with no text of its own
  const printer = await b.newPage();
  await printer.setContent(`<body style="margin:0"><img style="width:100%" src="data:image/png;base64,${fs.readFileSync(shot).toString("base64")}"></body>`);
  await printer.pdf({ path: scan, format: "A4" });

  for (const [file, ext] of [[shot, "png"], [scan, "pdf"]]) {
    const p = await b.newPage({ viewport: { width: 1440, height: 900 } });
    const errors = [], sent = []; p.on("pageerror", (e) => errors.push(e.message)); p.on("console", (m) => m.type() === "error" && errors.push(m.text()));
    p.on("request", (r) => { if (/v1\/extract/.test(r.url())) sent.push(r.url()); });
    await p.goto(`${BASE}/redact`, { waitUntil: "networkidle" });
    await p.locator('input[type="file"]').first().setInputFiles(file);
    await p.getByText(path.basename(file)).first().waitFor({ timeout: 120000 });
    await p.getByTestId("scan").click();
    await p.getByTestId("viewer").waitFor({ timeout: 120000 });
    await p.getByRole("group", { name: "Show" }).getByRole("button", { name: "Pages" }).click();
    const page1 = p.getByTestId("page-1");
    await page1.locator(".pbox[data-peek]").first().waitFor();
    await p.waitForTimeout(1500);                                   // the page is drawn after the boxes
    await page1.locator(".pbox[data-peek]").first().hover();
    assert.match(await p.getByTestId("peek").innerText(), /Under this box/);
    // cover the "signature" by hand
    const r = await page1.boundingBox(), k = ext === "png" ? { x: 0.02, y: 0.65, w: 0.5, h: 0.12 } : { x: 0.02, y: 0.31, w: 0.5, h: 0.07 };
    await page1.scrollIntoViewIfNeeded();
    const at = async () => await page1.boundingBox();
    let bb = await at();
    await p.getByTestId("pages").evaluate((e, y) => { e.scrollTop = Math.max(0, y - 100); }, bb.height * k.y);
    bb = await at();
    await p.mouse.move(bb.x + bb.width * k.x, bb.y + bb.height * k.y); await p.mouse.down();
    await p.mouse.move(bb.x + bb.width * (k.x + k.w), bb.y + bb.height * (k.y + k.h), { steps: 5 }); await p.mouse.up();
    assert.equal(await page1.locator(".pbox[data-manual]").count(), 1, "a box was drawn");
    await p.screenshot({ path: path.join(out, `app-${ext}.png`) });
    const button = p.getByRole("button", { name: ext === "png" ? "Download picture" : "Download PDF" }).first();
    for (let i = 0; i < 100 && !(await button.isEnabled()); i++) await p.waitForTimeout(100);
    const [d] = await Promise.all([p.waitForEvent("download", { timeout: 120000 }), button.click()]);
    const made = path.join(out, `redacted-${ext}.${ext}`); await d.saveAs(made);
    let png = made;
    if (ext === "pdf") { execFileSync("pdftoppm", ["-r", "150", "-png", "-singlefile", made, path.join(out, "page")]); png = path.join(out, "page.png"); }
    const read = ocr(png);
    assert.deepEqual(SECRETS.filter((s) => read.includes(squash(s))), [], `${ext}: readable after redaction`);
    assert.ok(read.includes("nothingonthislineisprivate"), `${ext}: other text survives`);
    assert.ok(!read.includes("signaturehere"), `${ext}: the drawn box covers the signature`);
    assert.deepEqual(sent, []); assert.deepEqual(errors, []);
    console.log("  ✓", ext === "png" ? "screenshot" : "scanned PDF");
    await p.close();
  }
  console.log("PASS pictures e2e; files in", out);
  await b.close();
})().catch((e) => { console.error("FAIL", e.message, "\nfiles in", out); process.exit(1); });
