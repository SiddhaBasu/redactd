// Right-click a selection (or press Alt+Shift+R). In a text box the selection is replaced; anywhere else the result
// opens in the extension's own window. Originals are never written into a web page.
import { setGuard } from "./guard-control.ts";
import { redactAndRemember } from "./session.ts";

chrome.runtime.onInstalled.addListener(() => {
  chrome.contextMenus.create({ id: "redact", title: "Redact with redactd", contexts: ["selection"] });
  chrome.contextMenus.create({ id: "restore", title: "Show originals with redactd", contexts: ["selection"] });
});

/** Runs in the page. Returns the selected text and whether it can be replaced where it is. */
function readSelection(): { text: string; editable: boolean } {
  const a = document.activeElement as HTMLTextAreaElement | HTMLElement | null;
  if (a && "selectionStart" in a && typeof a.selectionStart === "number" && a.selectionEnd! > a.selectionStart)
    return { text: a.value.slice(a.selectionStart, a.selectionEnd!), editable: !a.readOnly && !a.disabled };
  return { text: String(getSelection() ?? ""), editable: !!a?.isContentEditable };
}

/** Runs in the page. Replaces the selection the way typing would, so that the page notices. */
function replaceSelection(expected: string, value: string): boolean {
  const a = document.activeElement as HTMLTextAreaElement | HTMLElement | null;
  const current = a && "selectionStart" in a && typeof a.selectionStart === "number" ? a.value.slice(a.selectionStart, a.selectionEnd!) : String(getSelection() ?? "");
  if (current !== expected) return false;              // the person moved on while we were scanning
  if (document.execCommand("insertText", false, value)) return true;
  if (a && "setRangeText" in a) { a.setRangeText(value); a.dispatchEvent(new Event("input", { bubbles: true })); return true; }
  return false;
}

const badge = (tabId: number, text: string) => {
  chrome.action.setBadgeText({ tabId, text });
  setTimeout(() => chrome.action.setBadgeText({ tabId, text: "" }), 4000);
};

async function show(pending: { kind: "redacted" | "restore" | "error"; text: string }) {
  await chrome.storage.session.set({ pending });
  await chrome.windows.create({ url: chrome.runtime.getURL("popup.html?window=1"), type: "popup", width: 440, height: 620 });
}

export async function handle(action: "redact" | "restore", tabId: number, frameId = 0, fallback = "") {
  const target = { tabId, frameIds: [frameId] };
  let sel = { text: fallback, editable: false };
  try { sel = (await chrome.scripting.executeScript({ target, func: readSelection }))[0].result ?? sel; } catch { /* pages extensions may not script */ }
  const text = sel.text || fallback;
  if (!text.trim()) return badge(tabId, "?");
  if (action === "restore") return show({ kind: "restore", text });
  try {
    const r = await redactAndRemember(text);
    if (sel.editable && (await chrome.scripting.executeScript({ target, func: replaceSelection, args: [text, r.output] }))[0].result) return badge(tabId, String(r.found));
    await show({ kind: "redacted", text: r.output });
  } catch (e) { await show({ kind: "error", text: (e as Error).message }); }
}

chrome.contextMenus.onClicked.addListener((info, tab) => {
  if (tab?.id != null) void handle(info.menuItemId as "redact" | "restore", tab.id, info.frameId, info.selectionText);
});
chrome.commands.onCommand.addListener((command, tab) => {
  if (command === "redact-selection" && tab?.id != null) void handle("redact", tab.id);
});

// the send warning asks for a redaction; only this extension's own scripts can send this
chrome.runtime.onMessage.addListener((m: { kind?: string; text?: string }, sender, reply) => {
  if (sender.id !== chrome.runtime.id || m.kind !== "redact" || typeof m.text !== "string") return;
  redactAndRemember(m.text).then((r) => reply({ output: r.output }), (e: Error) => reply({ error: e.message }));
  return true;      // the reply comes later
});

Object.assign(globalThis, { redactdHandle: handle, redactdGuard: setGuard });   // for e2e/extension.e2e.cjs; pages cannot reach these
