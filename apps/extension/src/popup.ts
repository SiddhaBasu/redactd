import { parseTerms } from "../../web/lib/presets.ts";
import { putBack } from "./core.ts";
import { CHAT_SITES, setGuard } from "./guard-control.ts";
import { forget, HOST, redactAndRemember, saveSettings, settings, vault } from "./session.ts";

const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const input = $<HTMLTextAreaElement>("in"), out = $<HTMLTextAreaElement>("out"), terms = $<HTMLTextAreaElement>("terms"), server = $<HTMLInputElement>("server");

function say(text: string, error = false) { $("status").textContent = text; $("status").className = error ? "error" : ""; }
function result(text: string) { out.value = text; $<HTMLButtonElement>("copy").disabled = !text; }
const scope = () => { $("scope").textContent = server.checked
  ? "Text you redact is sent to redactd's server, scanned in memory and not stored."
  : "Nothing leaves your browser. Only patterns (emails, numbers, keys) and your list below are found: names are usually missed."; };

async function doRedact() {
  if (!input.value.trim()) return say("Paste some text first.", true);
  say("Scanning…"); result("");
  try {
    const r = await redactAndRemember(input.value);
    result(r.output);
    say(`${r.found} item${r.found === 1 ? "" : "s"} hidden.${r.server ? "" : " Names are usually not found in this mode."}`);
  } catch (e) { say((e as Error).message, true); }
}
async function doRestore() {
  const v = await vault();
  if (!Object.keys(v).length) return say("Nothing to put back: originals are kept only until the browser closes.", true);
  result(putBack(input.value, v));
  say("Originals put back. Keep this text out of the AI chat.");
}

$("redact").addEventListener("click", doRedact);
$("restore").addEventListener("click", doRestore);
$("copy").addEventListener("click", async () => { await navigator.clipboard.writeText(out.value); say("Copied."); });
$("forget").addEventListener("click", async () => { await forget(); input.value = ""; result(""); say("Originals forgotten."); });
const guard = $<HTMLInputElement>("guard");
guard.addEventListener("change", async () => {
  if (guard.checked && !(await chrome.permissions.request({ origins: CHAT_SITES }))) guard.checked = false;
  await setGuard(guard.checked);
});
chrome.scripting.getRegisteredContentScripts({ ids: ["guard"] }).then((s) => { guard.checked = s.length > 0; });
server.addEventListener("change", async () => {
  if (server.checked && !(await chrome.permissions.request(HOST))) server.checked = false;
  await saveSettings({ server: server.checked }); scope();
});
terms.addEventListener("change", () => saveSettings({ terms: parseTerms(terms.value) }));

(async () => {
  const s = await settings();
  server.checked = s.server;
  terms.value = s.terms.join("\n"); scope();
  // opened by the right-click menu: show what it was asked to show
  const { pending } = await chrome.storage.session.get("pending") as { pending?: { kind: string; text: string } };
  if (pending && location.search.includes("window=1")) {
    await chrome.storage.session.remove("pending");
    if (pending.kind === "redacted") { result(pending.text); say("Redacted. Copy the result."); }
    else if (pending.kind === "restore") { input.value = pending.text; await doRestore(); }
    else say(pending.text, true);
  }
})();
