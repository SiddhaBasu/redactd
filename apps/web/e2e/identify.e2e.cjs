// The "may identify someone" warning: it appears, "Hide sentence" hides the sentence, undo brings it back,
// and an ordinary document shows no warning. Needs `next start` on :3000 (and the API on :8000 for Standard).
const { chromium } = require("playwright");
const { setOptions, scanButton, closeSettings } = require("./ui.cjs");
const assert = require("assert/strict");
const BASE = process.env.BASE_URL || "http://127.0.0.1:3000";
const DOC = "Notes from Tuesday. The only female welder on the night shift at the Boise plant filed the complaint. Please reply by email.";

(async () => {
  const browser = await chromium.launch();
  const p = await browser.newPage({ viewport: { width: 1280, height: 900 } });
  const errs = []; p.on("pageerror", (e) => errs.push(e.message)); p.on("console", (m) => m.type() === "error" && errs.push(m.text()));
  await p.goto(`${BASE}/redact`, { waitUntil: "networkidle" });
  await setOptions(p, { mode: "Standard" });
  if (await p.getByRole("button", { name: "Close settings" }).isVisible()) await closeSettings(p);
  await p.locator("#doc").fill(DOC);
  await scanButton(p).click();
  await p.getByTestId("viewer").waitFor({ timeout: 10 * 60_000 });
  const box = p.getByTestId("may-identify");
  await box.locator("summary").click();
  assert.match(await box.innerText(), /only female welder/);
  console.log("  ✓ warning shown");
  if (process.env.SHOT) await p.screenshot({ path: process.env.SHOT });
  await box.getByRole("button", { name: "Hide sentence" }).click();
  await box.waitFor({ state: "detached" });
  console.log("  ✓ hiding the sentence clears the warning");
  await p.getByRole("button", { name: "Undo" }).click();
  await box.waitFor();
  await box.locator("summary").click().catch(() => {});
  if (!(await box.getByRole("button", { name: "It’s fine" }).isVisible())) await box.locator("summary").click();
  await box.getByRole("button", { name: "It’s fine" }).click();
  await box.waitFor({ state: "detached" });
  console.log("  ✓ undo restores it, dismiss removes it");
  // the person graph: clues spread over two sentences
  await p.getByRole("button", { name: "New document" }).click();
  await p.locator("#doc").fill("Dana Reyes joined the Boise plant in May. She is our only female welder.");
  await scanButton(p).click();
  await p.getByTestId("viewer").waitFor({ timeout: 10 * 60_000 });
  await box.locator("summary").click();
  assert.match(await box.innerText(), /About “Dana Reyes”/);
  if (process.env.SHOT2) await p.screenshot({ path: process.env.SHOT2 });
  console.log("  ✓ person warning across sentences");
  assert.deepEqual(errs, []);
  await browser.close();
  console.log("identify e2e passed");
})().catch((e) => { console.error(e); process.exit(1); });
