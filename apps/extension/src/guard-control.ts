// Turning the send warning on and off: it needs access to the chat sites, asked for only when switched on.
export const CHAT_SITES = ["https://chatgpt.com/*", "https://claude.ai/*", "https://gemini.google.com/*"];

export async function setGuard(on: boolean, matches: string[] = CHAT_SITES) {
  const registered = await chrome.scripting.getRegisteredContentScripts({ ids: ["guard"] });
  if (registered.length) await chrome.scripting.unregisterContentScripts({ ids: ["guard"] });
  if (on) await chrome.scripting.registerContentScripts([{ id: "guard", js: ["guard.js"], matches, runAt: "document_start" }]);
}
