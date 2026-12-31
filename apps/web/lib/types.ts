export type PiiType = "NAME" | "CONTACT" | "ADDRESS" | "GOV_ID" | "FIN_ID" | "SECRET" | "NETWORK" | "DATE" | "ORG" | "DEMOGRAPHIC" | "HEALTH" | "CUSTOM";
/** Document type: adds that domain's model labels on top of the general detectors (redactd/domains.py). */
export type Domain = "general" | "medical";
export type DetectMode = "rules" | "standard" | "thorough";
export type OutputStyle = "placeholder" | "label" | "block";

/** A finding. Offsets are UTF-16 code units in the browser (JS string indices). The API speaks Unicode code points;
 *  lib/api.ts converts at the boundary. */
export interface Span {
  start: number;
  end: number;
  type: PiiType;
  /** "rules" | "openmed" | "gliner" | "distilled" | "propagated" | "manual" | "custom" */
  source: string;
  score?: number | null;
  /** rule id or the model's fine label */
  label?: string | null;
  why?: string[];
  sources?: string[];
}
/** decided: the person chose; auto: left visible by the Light setting. */
export interface ReviewSpan extends Span { id: number; accepted: boolean; decided?: boolean; auto?: boolean }

/** Mirrors redactd.post.Options */
export interface Options {
  sensitivity: number;
  /** Browser only: drop findings of the word-level model below this score when no rule backs them. 0 = keep all. */
  minScore?: number;
  thresholds?: Record<string, Record<string, number>> | null;
  soloThresholds?: Record<string, Record<string, number>> | null;
  orgAllowlist: boolean;
  dropNonpersonalDates: boolean;
  keepLast4: boolean;
  customTerms: string[];
  allowTerms: string[];
  excludeTypes: PiiType[];
  /** recognise payment / data formats (XML, JSON, CSV, SWIFT, FIX, EDIFACT, NACHA, W-2/1099): field names are never redacted,
   *  person-name findings in bank / agent slots become ORG (lib/structure.ts) */
  /** also hide sums of money, durations and ages (rules amount_*; the Legal mode) */
  amounts: boolean;
  structure: boolean;
  /** "keep": leave names, addresses and identifiers in bank / agent slots visible. Default "redact". */
  institutionIds: "redact" | "keep";
}
export const DEFAULT_OPTIONS: Options = {
  sensitivity: 0.35, thresholds: null, orgAllowlist: true, dropNonpersonalDates: true, keepLast4: false,
  customTerms: [], allowTerms: [], excludeTypes: [], amounts: false, structure: true, institutionIds: "redact",
};

export type WorkerRequest = { kind: "detect"; text: string; mode: DetectMode; sensitivity: number; domain?: Domain };
export type WorkerResponse =
  | { kind: "progress"; stage: string; pct: number }
  | { kind: "result"; spans: Span[]; ms: number; versions?: Record<string, string>; timings?: Record<string, number> }
  | { kind: "error"; message: string };
