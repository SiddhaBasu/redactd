// Originals live in the browser's session storage: memory only, gone when the browser closes, unreadable by web pages.
import { API_BASE, detectOnServer } from "../../web/lib/api.ts";
import { options, redact, type Redacted, type Vault } from "./core.ts";

export const MAX_CHARS = 50_000;
/** The access the person grants when they turn server names on (manifest.json: optional_host_permissions). */
export const HOST = { origins: [`${new URL(API_BASE).protocol}//${new URL(API_BASE).hostname}/*`] };
export interface Settings { server: boolean; terms: string[] }

export async function settings(): Promise<Settings> {
  const s: Settings = { server: false, terms: [], ...((await chrome.storage.local.get(["server", "terms"])) as Partial<Settings>) };
  return { ...s, server: s.server && (await chrome.permissions.contains(HOST)) };      // access can be withdrawn in the browser
}
export const saveSettings = (s: Partial<Settings>) => chrome.storage.local.set(s);
export const vault = async (): Promise<Vault> => ((await chrome.storage.session.get("vault")).vault as Vault) ?? {};
export const forget = () => chrome.storage.session.remove(["vault", "pending"]);

export async function redactAndRemember(text: string): Promise<Redacted & { server: boolean }> {
  if (text.length > MAX_CHARS) throw new Error(`Up to ${MAX_CHARS.toLocaleString("en")} characters at a time. Use the website for longer documents.`);
  const s = await settings();
  // never fall back silently to the weaker local rules: if names were asked for and cannot be had, say so
  const raw = s.server ? (await detectOnServer(text, "standard", options(s.terms))).spans : undefined;
  const r = redact(text, await vault(), s.terms, raw);
  await chrome.storage.session.set({ vault: r.vault });
  return { ...r, server: s.server };
}
