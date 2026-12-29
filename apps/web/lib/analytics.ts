// Anonymous usage counts: an event name and nothing else. No cookie, no identifier, no document content. The server
// adds one to a total per day. Not sent when the browser asks not to be tracked.
import { API_BASE } from "./api.ts";

export type Event = "visit_home" | "visit_redact" | "visit_bulk" | "scan_device" | "scan_server" | "copy" | "text_download" | "pdf_download" | "bulk_scan" | "zip_download";

export function count(event: Event): void {
  if (typeof navigator === "undefined") return;
  const n = navigator as Navigator & { globalPrivacyControl?: boolean };
  if (n.doNotTrack === "1" || n.globalPrivacyControl) return;
  fetch(`${API_BASE}/v1/count`, { method: "POST", body: event, keepalive: true, credentials: "omit", referrerPolicy: "no-referrer" }).catch(() => { /* counting must never matter */ });
}
