# Decisions

| Date | Decision | Why |
|---|---|---|
| 2026-12-18 | Program started with the smaller team (supervisor, scout, experimenter A, data engineer) | Owner's choice |
| 2026-12-18 | Work pack added alongside the finance pack | Owner: anything shared between colleagues (emails, messages, meeting notes, employee documents, salaries) |
| 2026-12-18 | First DEMOGRAPHIC cue filter withdrawn | Lost medical and finance recall on held-out sets; model files health data under DEMOGRAPHIC |
| 2026-12-18 | nvidia/gliner-PII cannot ship (licence: other, NVIDIA Open Model License) | Scout B05; verified on Hugging Face |
| 2026-12-18 | NVIDIA gliner-PII and OpenMed held-out scores flagged as possibly contaminated (trained on Nemotron-PII/Gretel data that our held-out sets come from) | Scout B05 |
| 2026-12-18 | Adopt TAB-style entity-level recall and a leak count in bench/score.py (Scout #1) | Cheap, and every experiment needs the right yardstick; assigned to EXA before H1 |
| 2026-12-18 | Work dev data must not reuse Nemotron-PII or Gretel test-split documents | Our held-out sets come from those splits; reuse would leak held-out data into tuning |
| 2026-12-18 | H4 (structure parsing) raised to top priority for the next experimenter | Finance v2 baselines: FP/1k is worst on ISO 20022 XML (50.9), W-2 (42.9), trade confirmations (39.9), MT103 (38.1) |
