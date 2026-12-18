# H4 held-out evaluation: e231253 (claude/research-exp-a) vs program baseline f02b4bf

Evaluator run, 18 Dec 2026, on claude/research-heldout only. Numbers only. The candidate has `Options.structure` on by
default and `institution_ids="redact"`. Both commits were checked out as detached worktrees with identical models
(`browser/models`) and identical held-out data. Scoring used `data/tools/run_baseline.py` and `bench/score.py` from
this branch (byte-identical to claude/research-data). Each cell is baseline -> candidate. Gold is raw.

## Held-out sets
```
## standard: set | direct50 | direct90 | ind50 | ind90 | doc-direct | charP | spanP | FP/1k | direct-in-output | leak_check (base -> exp)
heldout_payments_struct | 99.6->99.6 | 99.0->99.0 | 97.8->97.8 | 95.7->95.7 | 96.0->96.0 | 44.2->65.5 | 31.6->57.2 | 32.4->11.1 | 14->13 | 0->0
   party: direct 99.5/98.7 -> 99.5/98.7; indirect 98.0/95.7 -> 98.0/95.7; all-mentions direct 99.5 -> 99.5
   institution: direct 100.0/99.7 -> 100.0/99.7; indirect 97.5/95.9 -> 97.5/95.9; all-mentions direct 100.0 -> 100.0
   party-only gold: direct 99.5/98.7 -> 99.5/98.7; doc-direct 96.0 -> 96.0; charP 32.4 -> 47.9; spanP 23.1 -> 41.9; FP/1k 36.4 -> 15.1
   institution spans redacted@50 (direct, indirect): {'direct': [776, 776], 'indirect': [588, 573]} -> {'direct': [776, 776], 'indirect': [588, 573]}
heldout_work | 100.0->100.0 | 100.0->100.0 | 98.1->98.1 | 97.0->97.0 | 100.0->100.0 | 80.0->80.6 | 73.0->72.8 | 10.2->10.3 | 0->0 | 0->0
heldout_finance_v2 | 99.9->99.9 | 99.4->99.4 | 98.9->98.9 | 96.9->96.9 | 99.0->99.0 | 64.8->71.8 | 51.2->60.2 | 23.8->16.5 | 1->1 | 0->0
heldout_work_hard | 98.6->98.6 | 95.4->95.4 | 99.7->99.7 | 99.5->99.5 | 81.0->81.0 | 84.9->85.0 | 75.4->75.5 | 9.7->9.6 | 41->41 | 0->0
heldout_finance_hard | 98.3->98.3 | 95.2->95.2 | 98.8->98.8 | 96.3->96.3 | 87.0->87.0 | 68.1->72.4 | 59.1->64.8 | 21.2->16.7 | 21->21 | 0->0
eval_gretel_fin_holdout | 99.2->99.2 | 97.8->97.8 | 96.2->96.2 | 94.7->94.7 | 97.2->97.2 | 35.2->35.4 | 26.2->26.4 | 10.0->9.9 | 6->6 | 0->0
eval_fin_holdout2 | 99.2->99.2 | 98.7->98.7 | 92.8->92.8 | 91.0->91.0 | 98.0->98.0 | 36.4->36.5 | 25.6->26.0 | 9.7->9.5 | 3->3 | 0->0
eval_nemotron_fin_structured | 99.9->99.9 | 99.9->99.9 | 93.0->93.0 | 92.7->92.7 | 99.3->99.3 | 80.5->80.5 | 78.4->78.4 | 2.1->2.1 | 2->2 | 0->0
eval_gretel_en | 100.0->100.0 | 99.6->99.6 | 100.0->100.0 | 99.2->99.2 | 100.0->100.0 | 77.4->77.6 | 73.6->73.8 | 6.4->6.4 | 0->0 | 0->0
eval_nemotron_med | 100.0->100.0 | 100.0->100.0 | 94.1->94.1 | 93.3->93.3 | 100.0->100.0 | 63.1->63.1 | 62.1->62.1 | 6.3->6.3 | 1->1 | 0->0
## rules: set | direct50 | direct90 | ind50 | ind90 | doc-direct | charP | spanP | FP/1k | direct-in-output | leak_check (base -> exp)
heldout_payments_struct | 64.3->64.3 | 63.6->63.6 | 55.2->55.2 | 54.6->54.6 | 14.0->14.0 | 90.6->90.6 | 91.0->91.0 | 0.9->0.9 | 986->986 | 0->0
   party: direct 60.7/59.8 -> 60.7/59.8; indirect 54.8/54.7 -> 54.8/54.7; all-mentions direct 61.1 -> 61.1
   institution: direct 73.8/73.5 -> 73.8/73.5; indirect 56.3/54.4 -> 56.3/54.4; all-mentions direct 73.8 -> 73.8
   party-only gold: direct 60.7/59.8 -> 60.7/59.8; doc-direct 26.5 -> 26.5; charP 65.3 -> 65.3; spanP 62.6 -> 62.6; FP/1k 3.8 -> 3.8
   institution spans redacted@50 (direct, indirect): {'direct': [776, 573], 'indirect': [588, 331]} -> {'direct': [776, 573], 'indirect': [588, 331]}
heldout_work | 22.2->22.2 | 22.2->22.2 | 55.9->55.9 | 53.5->53.5 | 0.0->0.0 | 92.2->92.2 | 90.9->90.9 | 1.1->1.1 | 1467->1467 | 0->0
heldout_finance_v2 | 50.9->50.9 | 50.2->50.2 | 56.8->56.8 | 56.6->56.6 | 19.5->19.5 | 90.5->90.5 | 86.4->86.4 | 2.0->2.0 | 1182->1182 | 0->0
heldout_work_hard | 31.0->31.0 | 29.2->29.2 | 57.0->57.0 | 47.4->47.4 | 0.0->0.0 | 97.5->97.5 | 96.4->96.4 | 0.5->0.5 | 1522->1522 | 0->0
heldout_finance_hard | 29.3->29.3 | 29.3->29.3 | 55.2->55.2 | 55.2->55.2 | 0.5->0.5 | 90.2->90.2 | 85.3->85.3 | 2.0->2.0 | 1355->1355 | 0->0
eval_gretel_fin_holdout | 43.6->43.6 | 42.1->42.1 | 62.4->62.4 | 56.8->56.8 | 10.6->10.6 | 49.8->49.8 | 47.3->47.3 | 2.1->2.1 | 379->379 | 0->0
eval_fin_holdout2 | 44.1->44.1 | 41.1->41.1 | 62.8->62.8 | 60.1->60.1 | 11.3->11.3 | 51.9->51.9 | 46.9->46.9 | 2.1->2.1 | 346->346 | 0->0
eval_nemotron_fin_structured | 51.0->51.0 | 48.7->48.7 | 51.9->51.9 | 50.3->50.3 | 14.7->14.7 | 91.9->91.9 | 93.2->93.2 | 0.3->0.3 | 586->586 | 0->0
eval_gretel_en | 45.6->45.6 | 42.5->42.5 | 71.8->71.8 | 61.3->61.3 | 7.8->7.8 | 87.7->87.7 | 87.9->87.9 | 1.3->1.3 | 609->609 | 0->0
eval_nemotron_med | 44.0->44.0 | 42.3->42.3 | 31.5->31.5 | 29.8->29.8 | 4.0->4.0 | 94.0->94.0 | 96.2->96.2 | 0.2->0.2 | 643->643 | 0->0
```

No fine-label recall regression on any held-out set in either mode: every `tier:label` row in Standard and Rules has
candidate recall @50 and @90 at least equal to the baseline. In Rules mode the two commits give identical numbers on
every set; only type accuracy differs on the payments pack (89.4 -> 92.0). The structure step changes Standard mode.

## bench/gate.py against bench/baseline.json (full: rules:all, standard:all, thorough:50)

| Key | f02b4bf (baseline commit) | e231253 (candidate) |
|---|---|---|
| rules:all | pass | pass |
| standard:all | FAIL, 5 indirect-recall items | FAIL, the same 5 items with the same values |
| thorough:50 | FAIL, 5 items | FAIL, the same 5 items with the same values |

The failures are identical on both commits: every recall, leak_check and gold-direct-in-output value matches, and
only precision differs. So `bench/baseline.json` does not reproduce in this environment at f02b4bf itself. The
failures are not caused by e231253.

- standard:all failing items: eval_gretel_fin_holdout indirect_r90 95.3 -> 94.7; eval_fin_holdout2 indirect_r50
  93.3 -> 92.8 and indirect_r90 91.7 -> 91.0; eval_gretel_en indirect_r90 100.0 -> 99.2; eval_nemotron_med
  indirect_r50 94.9 -> 94.1.
- thorough:50 failing items: eval_gretel_fin_holdout direct_r50 99.4 -> 98.9; eval_fin_holdout2 indirect_r50 and
  indirect_r90 97.3 -> 94.7; eval_medical_synthetic indirect_r90 80.7 -> 78.7; dev_nemotron_fin_structured
  indirect_r50 95.1 -> 94.4.

leak_check failures: 0 on every set, mode and commit.
