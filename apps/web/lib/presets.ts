// Redaction policies (task D4). A preset is plain data: an output style plus detection options. Unit-tested in
// presets.test.ts. Custom terms and the allow-list are per user, stored in this browser only (localStorage) and
// applied on the device; they are never sent to the server.
import { DEFAULT_OPTIONS, type Domain, type Options, type OutputStyle, type PiiType } from "./types.ts";

/** `purpose`: offered above the document as "what are you redacting for?". The others are picked in Settings. */
export interface Preset { id: string; name: string; summary: string; style: OutputStyle; options: Partial<Options>; purpose?: boolean; keepLast4?: boolean }
export const PRESETS: Preset[] = [
  { id: "llm", name: "Personal", purpose: true, summary: "Before you paste into an AI tool. Removes who you are, keeps organisations and dates so the answer still makes sense. Reversible.",
    style: "placeholder", options: { excludeTypes: ["ORG", "DATE"], orgAllowlist: true, dropNonpersonalDates: true } },
  { id: "standard", name: "Workplace", purpose: true, summary: "Sharing work documents. Removes every category, keeps public bodies and reporting periods. Reversible.",
    style: "placeholder", options: { excludeTypes: [], orgAllowlist: true, dropNonpersonalDates: true } },
  { id: "legal", name: "Legal", purpose: true, summary: "Solid blocks that cannot be undone. Removes everything, including public bodies, all dates, sums of money and ages.",
    style: "block", options: { excludeTypes: [], orgAllowlist: false, dropNonpersonalDates: false, amounts: true } },
  { id: "financial", name: "Financial", purpose: true, keepLast4: true, summary: "Statements and payments. Hides accounts and cards but keeps their last 4 digits, and keeps dates. Reversible.",
    style: "placeholder", options: { excludeTypes: ["DATE"], orgAllowlist: true, dropNonpersonalDates: true } },
  { id: "analytics", name: "Analytics", summary: "Category labels like [NAME], not reversible. Keeps dates for time-series work.",
    style: "label", options: { excludeTypes: ["DATE"], orgAllowlist: true, dropNonpersonalDates: true } },
];
export const presetById = (id: string) => PRESETS.find((p) => p.id === id) ?? PRESETS.find((p) => p.id === "standard")!;
/** Switching preset also sets the options that belong to it. */
export const choosePreset = (policy: UserPolicy, id: string): UserPolicy => ({ ...policy, presetId: presetById(id).id, keepLast4: presetById(id).keepLast4 ?? false });

/** How readily the model's findings are hidden. Chosen on the dev sets: see docs/ROADMAP.md. */
export type Strictness = "careful" | "balanced" | "light";
export const STRICTNESS: { id: Strictness; name: string; minScore: number; note: string }[] = [
  { id: "careful", name: "Careful", minScore: 0, note: "Hides everything the detectors flag. Most over-redaction." },
  { id: "balanced", name: "Balanced", minScore: 0.65, note: "Leaves out findings the model is unsure of." },
  { id: "light", name: "Light", minScore: 0.65, note: "Also starts doubtful findings as visible. Check them: more can slip through." },
];
export const strictnessById = (id: unknown) => STRICTNESS.find((s) => s.id === id) ?? STRICTNESS[1];
export interface UserPolicy { presetId: string; keepLast4: boolean; customTerms: string[]; allowTerms: string[]; sensitivity: number; domain: Domain; strictness: Strictness }
export const DEFAULT_POLICY: UserPolicy = { presetId: "standard", keepLast4: false, customTerms: [], allowTerms: [], sensitivity: DEFAULT_OPTIONS.sensitivity, domain: "general", strictness: "balanced" };
export const DOMAIN_IDS: Domain[] = ["general", "medical"];

/** Detection options for a preset plus the user's own settings. */
export function optionsFor(policy: UserPolicy): Options {
  const p = presetById(policy.presetId);
  return { ...DEFAULT_OPTIONS, ...p.options, excludeTypes: [...(p.options.excludeTypes ?? [])] as PiiType[], sensitivity: policy.sensitivity, minScore: strictnessById(policy.strictness).minScore,
    keepLast4: policy.keepLast4, customTerms: cleanTerms(policy.customTerms), allowTerms: cleanTerms(policy.allowTerms) };
}
export const styleFor = (policy: UserPolicy): OutputStyle => presetById(policy.presetId).style;

export function cleanTerms(terms: string[]): string[] {
  const seen = new Set<string>(), out: string[] = [];
  for (const t of terms) { const v = t.trim(); const k = v.toLowerCase(); if (v.length >= 2 && !seen.has(k)) { seen.add(k); out.push(v); } }
  return out.slice(0, 500);
}
export const parseTerms = (raw: string) => cleanTerms(raw.split(/[\n,;]+/));

const KEY = "redactd.policy.v1";
export function loadPolicy(): UserPolicy {
  try {
    const raw = JSON.parse(localStorage.getItem(KEY) || "null");
    if (!raw || typeof raw !== "object") return DEFAULT_POLICY;
    return { presetId: presetById(String(raw.presetId)).id, keepLast4: !!raw.keepLast4, customTerms: cleanTerms(Array.isArray(raw.customTerms) ? raw.customTerms.map(String) : []),
      allowTerms: cleanTerms(Array.isArray(raw.allowTerms) ? raw.allowTerms.map(String) : []),
      sensitivity: DEFAULT_POLICY.sensitivity, strictness: strictnessById(raw.strictness).id,
      domain: DOMAIN_IDS.includes(raw.domain) ? raw.domain : "general" };
  } catch { return DEFAULT_POLICY; }
}
export function savePolicy(p: UserPolicy) { try { localStorage.setItem(KEY, JSON.stringify(p)); } catch { /* private mode: keep in memory only */ } }
