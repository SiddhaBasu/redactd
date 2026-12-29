// Shared helpers for the e2e scripts: settings are in the left panel, export extras under "More".
const scanButton = (p) => p.locator("button.btn-primary").filter({ hasText: /^(Redact|Redact again|Scanning…)$/ }).first();

async function loadSample(p) {
  const scan = scanButton(p);
  for (let i = 0; i < 20 && !(await scan.isEnabled()); i++) { await p.getByRole("button", { name: "Try a sample" }).click().catch(() => {}); await p.waitForTimeout(300); }
  return scan;
}
/** opts: { mode: "Fast"|"Standard"|"Thorough", where: "server"|"device", preset: "standard"|"llm"|"legal"|"analytics", keepLast4: boolean } */
async function openSettings(p) {
  const d = p.getByRole("region", { name: "Document settings" });
  if (!(await d.isVisible())) await p.getByRole("button", { name: "Settings", exact: true }).click();
  await d.waitFor();
  return d;
}
const closeSettings = (p) => p.getByRole("button", { name: "Close settings" }).click();
/** opts: { mode: "Fast"|"Standard"|"Thorough", where: "server"|"device", preset: "standard"|"llm"|"legal"|"financial"|"analytics", keepLast4: boolean } */
async function setOptions(p, opts) {
  const d = await openSettings(p);
  if (opts.mode) await d.getByRole("group", { name: "Detection mode" }).getByRole("button", { name: opts.mode, exact: true }).click();
  if (opts.where) await d.getByRole("group", { name: "Where to process" }).getByRole("button", { name: opts.where === "device" ? "This device" : "Our server" }).click();
  if (opts.preset) await d.locator("#preset").selectOption(opts.preset);
  if (opts.keepLast4 !== undefined) {
    const fine = d.locator("summary", { hasText: "Fine-tune" });
    if (!(await fine.evaluate((e) => e.parentElement.open))) await fine.click();
    const sw = d.getByRole("switch", { name: "Keep last 4 digits" });
    if ((await sw.getAttribute("aria-checked")) !== String(opts.keepLast4)) await sw.click();
  }
  await closeSettings(p);
  await p.evaluate(() => document.activeElement?.blur());   // so review shortcuts reach the page again
}
async function openMore(p) {
  const more = p.getByRole("button", { name: /More$/ });
  if ((await more.getAttribute("aria-expanded")) !== "true") await more.click();
}
module.exports = { scanButton, loadSample, openSettings, closeSettings, setOptions, openMore };
