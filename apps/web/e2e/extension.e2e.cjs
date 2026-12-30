// Loads the built extension in Chromium and uses it the way a person would.   npm run extension && node e2e/extension.e2e.cjs
// The copy under test gets host access to its test page, standing in for the access a real click would grant.
const { chromium } = require("playwright");
const fs = require("node:fs"), os = require("node:os"), path = require("node:path"), http = require("node:http");

const TEXT = "Reach Project Falcon lead at priya.raman@example.org or +1 (415) 555-0132.";

(async () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "redactd-ext-")), ext = path.join(dir, "ext");
  fs.cpSync(path.join(__dirname, "../../extension/dist"), ext, { recursive: true });
  const manifest = JSON.parse(fs.readFileSync(path.join(ext, "manifest.json")));
  fs.writeFileSync(path.join(ext, "manifest.json"), JSON.stringify({ ...manifest, host_permissions: ["http://127.0.0.1/*"] }));
  const site = http.createServer((_, res) => res.setHeader("content-type", "text/html").end('<textarea id="box" rows="5" cols="90"></textarea><div id="rich" contenteditable="true"></div><textarea id="chat"></textarea><ul id="sent"></ul>' +
    '<script>const c = document.getElementById("chat"); c.addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); const li = document.createElement("li"); li.textContent = c.value; document.getElementById("sent").append(li); c.value = ""; } });</script>'));
  await new Promise((r) => site.listen(0, "127.0.0.1", r));

  const context = await chromium.launchPersistentContext(path.join(dir, "profile"), { channel: "chromium", args: [`--disable-extensions-except=${ext}`, `--load-extension=${ext}`] });
  const worker = context.serviceWorkers()[0] ?? (await context.waitForEvent("serviceworker"));
  const id = new URL(worker.url()).host, errors = [], sent = [];
  context.on("request", (r) => { if (/redactd-api|\/v1\//.test(r.url())) sent.push(r.url()); });

  const popup = await context.newPage(); popup.on("pageerror", (e) => errors.push(e.message));
  await popup.goto(`chrome-extension://${id}/popup.html`);
  await popup.fill("#terms", "Project Falcon"); await popup.locator("#terms").blur();
  await popup.fill("#in", TEXT); await popup.click("#redact");
  await popup.waitForFunction(() => document.getElementById("out").value);
  const redacted = await popup.inputValue("#out");
  await popup.fill("#in", `Reply: I wrote to ${redacted.match(/\[CONTACT_1\]/)?.[0]} about ${redacted.match(/\[CUSTOM_1\]/)?.[0]}.`);
  await popup.click("#restore");
  await popup.waitForFunction(() => document.getElementById("out").value.startsWith("Reply"));
  const restored = await popup.inputValue("#out");
  await popup.screenshot({ path: path.join(dir, "popup.png"), fullPage: true });

  const page = await context.newPage();
  await page.goto(`http://127.0.0.1:${site.address().port}/`);
  const inPage = async (selector) => {
    await page.locator(selector).fill("Write to priya.raman@example.org and sam@example.net today.");
    await page.locator(selector).selectText();
    await worker.evaluate(async () => { const [tab] = await chrome.tabs.query({ active: true, currentWindow: true }); await globalThis.redactdHandle("redact", tab.id); });
    return page.locator(selector).evaluate((e) => e.value ?? e.textContent);
  };
  const box = await inPage("#box"), rich = await inPage("#rich");

  // the send warning
  await worker.evaluate(() => globalThis.redactdGuard(true, ["http://127.0.0.1/*"]));
  await page.reload();
  const chat = page.locator("#chat"), sentList = () => page.locator("#sent li").allInnerTexts();
  await chat.fill("My email is priya.raman@example.org"); await chat.press("Enter");
  const warning = page.getByRole("alertdialog", { name: "redactd warning" });
  const warned = await warning.innerText(), held = await sentList();
  await warning.getByRole("button", { name: "Redact" }).click();
  await warning.waitFor({ state: "detached" });
  await chat.press("Enter");
  const afterRedact = await sentList();
  await chat.fill("Nothing private here"); await chat.press("Enter");
  await chat.fill("Call +1 (415) 555-0132"); await chat.press("Enter");
  await warning.getByRole("button", { name: "Send as is" }).click(); await chat.press("Enter");
  const all = await sentList();

  const checks = {
    "a message with personal data is held, without repeating it": held.length === 0 && /Not sent/.test(warned) && !warned.includes("priya"),
    "redact, then send, sends the placeholder": afterRedact.length === 1 && !afterRedact[0].includes("priya") && /\[CONTACT_\d\]/.test(afterRedact[0]),
    "clean messages pass, and send as is works": all[1] === "Nothing private here" && all[2] === "Call +1 (415) 555-0132",
    "popup hides email, phone and listed words": !/priya|555-0132|Falcon/.test(redacted),
    "originals go back into the reply": restored === "Reply: I wrote to priya.raman@example.org about Project Falcon.",
    "a text box is replaced in place": !box.includes("@") && box.includes("[CONTACT_1]") && box.includes("[CONTACT_3]"),
    "a rich text editor is replaced in place": rich === box,
    "nothing was sent anywhere": sent.length === 0,
    "no errors": errors.length === 0,
  };
  console.log(checks, { redacted, restored, box, rich, errors });
  await context.close(); site.close();
  console.log("screenshot in", dir);
  process.exit(Object.values(checks).every(Boolean) ? 0 : 1);
})();
