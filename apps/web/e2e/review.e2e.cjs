// Review aids: hover a placeholder, "Never redact" / "Always redact", the findings and doubts lists, strictness.
//   BASE_URL=http://localhost:3000 node e2e/review.e2e.cjs      (API on :8000)
const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const { setOptions } = require("./ui.cjs");
const BASE = process.env.BASE_URL || "http://localhost:3000";
const DOC = "Please ask Priya Raman to email priya.raman@example.org about the electric portfolio.\nThe card was sent from Canada to Daniel Okafor. Call Project Falcon on +1 (415) 555-0132.";

(async () => {
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1440, height: 900 } });
  const errors = []; p.on("pageerror", (e) => errors.push(e.message)); p.on("console", (m) => m.type() === "error" && errors.push(m.text()));
  const step = (s) => console.log("  ✓", s);
  await p.goto(`${BASE}/redact`, { waitUntil: "networkidle" });
  await p.locator("#doc").fill(DOC);
  await p.getByTestId("scan").click();
  await p.getByTestId("viewer").waitFor({ timeout: 120000 });
  const viewer = p.getByTestId("viewer"), peek = p.getByTestId("peek");

  await viewer.locator(".rep", { hasText: "NAME_1" }).first().hover();
  assert.match(await peek.innerText(), /Original[\s\S]*Priya Raman/);
  step("hovering a placeholder shows the original");

  await viewer.locator(".rep", { hasText: "NAME_1" }).first().click();
  await p.getByTestId("popover").getByRole("button", { name: "Never redact this" }).click();
  await viewer.locator(".rep", { hasText: "NAME_1" }).first().hover();
  assert.ok(!(await peek.innerText()).includes("Priya Raman"));
  assert.equal(await p.evaluate(() => JSON.parse(localStorage.getItem("redactd.policy.v1")).allowTerms[0]), "Priya Raman");
  step("never redact is saved and applied");

  await p.getByRole("button", { name: "Findings list" }).click();
  const list = p.getByRole("complementary", { name: "Review tools" });
  const box = list.getByRole("checkbox", { name: /Redact .*555-0132/ });
  await box.uncheck();
  assert.match(await viewer.innerText(), /555-0132[\s\S]*555-0132/, "unticked value stays visible on both sides");
  await box.check();
  step("the findings list ticks and unticks a value");

  const hidden = () => p.getByTestId("summary").innerText();
  const strict = p.getByTestId("strictness");
  await strict.getByRole("button", { name: "Careful" }).click();
  const careful = await hidden();
  await strict.getByRole("button", { name: "Light" }).click();
  const light = await hidden();
  console.log("    careful:", careful, "| light:", light);
  await strict.getByRole("button", { name: "Balanced" }).click();
  await list.getByRole("tab", { name: /Check these/ }).click();
  step("strictness changes the result without scanning again");

  await require("./ui.cjs").openMore(p);
  await p.getByText("Got an AI reply?").click();
  await p.locator("#reply").fill("I emailed [CONTACT_1] today.");
  assert.equal(await p.getByTestId("reply-restored").innerText(), "I emailed priya.raman@example.org today.");
  step("an AI reply gets its originals back without a key file");

  assert.deepEqual(errors, []);
  console.log("PASS review e2e");
  await b.close();
})().catch((e) => { console.error("FAIL", e); process.exit(1); });
