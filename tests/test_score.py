"""bench/score.py: all-mentions entity recall (TAB-style, exact-string grouping) and the per-doc_type breakdown."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "bench"))
from score import score_doc, aggregate, aggregate_by, doc_type

TEXT = "Ann Lee met Bob. Ann Lee paid. Bob left on 3 May."
def g(v, label, tier, nth=1):
    i = -1
    for _ in range(nth): i = TEXT.index(v, i + 1)
    return {"start": i, "end": i + len(v), "label": label, "tier": tier}
GOLD = [g("Ann Lee", "name", "direct"), g("Bob", "first_name", "direct"), g("Ann Lee", "name", "direct", 2),
        g("Bob", "first_name", "direct", 2), g("3 May", "date", "indirect")]
def pred(*spans): return [(s["start"], s["end"], "NAME") for s in spans]

def test_all_mentions_counts_an_entity_only_when_every_mention_is_masked():
    # both "Ann Lee" mentions masked, only the first "Bob": mention recall 3/4, entity recall 1/2
    a = aggregate([score_doc(TEXT, GOLD, pred(GOLD[0], GOLD[1], GOLD[2]))])
    assert a["direct_recall50"] == 0.75
    assert a["direct_entities"] == 2 and a["direct_entity_recall_all"] == 0.5
    assert a["indirect_entities"] == 1 and a["indirect_entity_recall_all"] == 0.0

def test_all_mentions_uses_the_50_percent_rule_per_mention():
    half = [(GOLD[0]["start"], GOLD[0]["start"] + 4, "NAME"), (GOLD[2]["start"], GOLD[2]["end"], "NAME")]   # 4/7 of the first mention
    a = aggregate([score_doc(TEXT, GOLD[:1] + GOLD[2:3], half)])
    assert a["direct_entity_recall_all"] == 1.0
    a = aggregate([score_doc(TEXT, GOLD[:1] + GOLD[2:3], [(GOLD[0]["start"], GOLD[0]["start"] + 3, "NAME")] + half[1:])])
    assert a["direct_entity_recall_all"] == 0.0                                                             # 3/7 < 50%

def test_groups_are_per_document_and_tier_is_direct_if_any_mention_is():
    mixed = [g("Bob", "first_name", "direct"), dict(g("Bob", "first_name", "direct", 2), tier="indirect")]
    r = score_doc(TEXT, mixed, [])
    assert r["ent_direct_n"] == 1 and "ent_indirect_n" not in r
    a = aggregate([score_doc(TEXT, GOLD, pred(*GOLD)), score_doc(TEXT, GOLD, [])])   # same strings, two documents
    assert a["direct_entities"] == 4 and a["direct_entity_recall_all"] == 0.5

def test_existing_keys_unchanged_and_no_gold_is_safe():
    a = aggregate([score_doc(TEXT, GOLD, pred(*GOLD))])
    for k in ("direct_recall50", "direct_recall90", "indirect_recall50", "char_precision", "span_precision", "fp_per_1k_chars", "doc_direct_recall", "type_accuracy"):
        assert k in a
    a = aggregate([score_doc(TEXT, [], [(0, 3, "NAME")])])
    assert a["direct_entity_recall_all"] is None and a["direct_entities"] == 0

def test_aggregate_by_doc_type():
    per = [score_doc(TEXT, GOLD, pred(*GOLD)), score_doc(TEXT, GOLD, []), score_doc(TEXT, GOLD, pred(*GOLD))]
    rows = [{"doc_type": "email"}, {"doc_type": "chat"}, {"domain": "email"}]
    by = aggregate_by(per, [doc_type(r) for r in rows])
    assert set(by) == {"email", "chat"} and by["email"]["docs"] == 2
    assert by["email"]["direct_entity_recall_all"] == 1.0 and by["chat"]["direct_entity_recall_all"] == 0.0
    assert doc_type({}) == "?"
