// On AI chat sites, when turned on: checks what is about to be sent and stops it if it holds personal data.
// The check runs here with the pattern rules and the person's own list, so nothing leaves the page to be checked.
// The warning names kinds of data, never the values.
import { finalize } from "../../web/lib/redact.ts";
import { detectRules } from "../../web/lib/rules.ts";
import { TYPE_INFO } from "../../web/lib/labels.ts";
import { options } from "./core.ts";

let terms: string[] = [];
let approved = "";          // text the person chose to send as it is
chrome.storage.local.get("terms").then((s) => { terms = (s.terms as string[]) ?? []; });
chrome.storage.onChanged.addListener((c, area) => { if (area === "local" && c.terms) terms = (c.terms.newValue as string[]) ?? []; });

const editorOf = (el: EventTarget | null) => (el instanceof Element ? el.closest<HTMLElement>('textarea, [contenteditable="true"], [contenteditable=""]') : null);
const textOf = (el: HTMLElement) => (el instanceof HTMLTextAreaElement ? el.value : el.innerText).trim();
let last: HTMLElement | null = null;
window.addEventListener("focusin", (e) => { last = editorOf(e.target) ?? last; }, true);

function stop(e: Event, editor: HTMLElement | null) {
  if (!editor) return;
  const text = textOf(editor);
  if (!text || text === approved) return;
  const found = finalize(text, detectRules(text), options(terms));
  if (!found.length) return;
  e.preventDefault(); e.stopImmediatePropagation();
  warn(editor, text, [...new Set(found.map((s) => TYPE_INFO[s.type].label))], found.length);
}

window.addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.shiftKey && !e.isComposing) stop(e, editorOf(e.target)); }, true);
window.addEventListener("click", (e) => {
  const b = e.target instanceof Element ? e.target.closest('button[data-testid*="send" i], button[aria-label*="send" i], button[type="submit"]') : null;
  if (b) stop(e, last && last.isConnected ? last : null);
}, true);

function replaceAll(editor: HTMLElement, value: string) {
  editor.focus();
  if (editor instanceof HTMLTextAreaElement) editor.select();
  else { const r = document.createRange(); r.selectNodeContents(editor); const s = getSelection()!; s.removeAllRanges(); s.addRange(r); }
  if (!document.execCommand("insertText", false, value) && editor instanceof HTMLTextAreaElement) { editor.value = value; editor.dispatchEvent(new Event("input", { bubbles: true })); }
}

function warn(editor: HTMLElement, text: string, kinds: string[], count: number) {
  document.getElementById("redactd-guard")?.remove();
  const host = document.createElement("div"); host.id = "redactd-guard";
  const root = host.attachShadow({ mode: "open" });
  const box = document.createElement("div");
  box.setAttribute("role", "alertdialog"); box.setAttribute("aria-label", "redactd warning");
  box.style.cssText = "position:fixed;right:16px;bottom:16px;z-index:2147483647;max-width:340px;padding:14px;border-radius:10px;border:1px solid #5458d8;background:#111422;color:#eef0fb;font:13px/1.45 system-ui,sans-serif;box-shadow:0 8px 30px rgba(0,0,0,.45)";
  const message = document.createElement("p");
  message.style.margin = "0 0 10px";
  message.textContent = `Not sent. ${count} item${count === 1 ? " looks" : "s look"} personal (${kinds.join(", ").toLowerCase()}). Names are usually not detected here.`;
  box.append(message);
  const button = (label: string, primary: boolean, act: () => void) => {
    const b = document.createElement("button");
    b.type = "button"; b.textContent = label;
    b.style.cssText = `margin-right:8px;padding:6px 10px;border-radius:8px;border:1px solid #2a2f45;cursor:pointer;font:inherit;color:#fff;background:${primary ? "#5458d8" : "#171b2d"}`;
    b.addEventListener("click", (e) => { e.stopPropagation(); act(); });
    box.append(b);
  };
  button("Redact", true, async () => {
    const r = await chrome.runtime.sendMessage({ kind: "redact", text }) as { output?: string; error?: string };
    if (r.output === undefined) { message.textContent = r.error ?? "Could not redact."; return; }
    if (textOf(editor) !== text) { message.textContent = "The text changed meanwhile. Press Enter to check it again."; return; }
    replaceAll(editor, r.output); host.remove();
  });
  button("Send as is", false, () => { approved = text; host.remove(); editor.focus(); });
  button("Close", false, () => host.remove());
  root.append(box); document.documentElement.append(host);
}
