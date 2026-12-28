// Accuracy figures shown on the landing page. They are the CI benchmark's reference values (bench/baseline.json)
// on the held-out set eval_gretel_fin_holdout: 300 synthetic English finance documents never used for tuning.
// lib/metrics.test.ts fails if these drift from the baseline. "Found" means at least 90% of the identifier's
// characters were covered, the stricter of the two recall measures.
export const METRICS = {
  docs: 300,
  fast: { direct: 42.3, indirect: 56.8, leftReadable: 378, precision: 49.8 },
  standard: { direct: 97.8, indirect: 94.9, leftReadable: 6, precision: 35.2 },
} as const;
