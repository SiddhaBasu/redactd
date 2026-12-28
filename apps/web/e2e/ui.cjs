// Shared helpers for the e2e scripts: settings are in the left panel, export extras under "More".
const scanButton = (p) => p.locator("button.btn-primary").filter({ hasText: /^(Redact|Redact again|Scanning…)$/ }).first();

async function loadSample(p) {
  const scan = scanButton(p);
  for (let i = 0; i < 20 && !(await scan.isEnabled()); i++) { await p.getByRole("button", { name: "Try a sample" }).click().catch(() => {}); await p.waitForTimeout(300); }
  return scan;
}
/** opts: { mode: "Fast"|"Standard"|"Thorough", where: "server"|"device", preset: "standard"|"llm"|"legal"|"analytics", keepLast4: boolean } */
async function setOptions(p, opts) {
  const tab = p.getByRole("group", { name: "Panels" }).getByRole("button", { name: "Settings" });
  const narrow = await tab.isVisible();
  if (narrow) await tab.click();
  const d = p.getByRole("region", { name: "Document settings" }); await d.waitFor();
  if (opts.mode) await d.getByRole("group", { name: "Detection mode" }).getByRole("button", { name: opts.mode, exact: true }).click();
  if (opts.where) await d.getByRole("group", { name: "Where to process" }).getByRole("button", { name: opts.where === "device" ? "This device" : "Our server" }).click();
  if (opts.preset) await d.locator("#preset").selectOption(opts.preset);
  if (opts.keepLast4 !== undefined) {
    const fine = d.locator("summary", { hasText: "Fine-tune" });
    if (!(await fine.evaluate((e) => e.parentElement.open))) await fine.click();
    const sw = d.getByRole("switch", { name: "Keep last 4 digits" });
    if ((await sw.getAttribute("aria-checked")) !== String(opts.keepLast4)) await sw.click();
  }
  await p.evaluate(() => document.activeElement?.blur());   // so review shortcuts reach the page again
  if (narrow) await p.getByRole("group", { name: "Panels" }).getByRole("button", { name: "Text" }).click();
}
async function openMore(p) {
  const more = p.getByRole("button", { name: /More$/ });
  if ((await more.getAttribute("aria-expanded")) !== "true") await more.click();
}
module.exports = { scanButton, loadSample, setOptions, openMore };
