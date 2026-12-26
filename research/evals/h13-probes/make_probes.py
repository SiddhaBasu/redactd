"""Hand-written synthetic probes for EXP-005 (H13-a) rules. Negatives: every finding on the `neg` text is a false positive.
Positives: `pos` texts with the value that must be found. All strings invented by the scout; no dataset text."""
import json, os
NEG = {
 "phone_spaced": ["Survey item scores: 4 5 3 4 5 4 4 3 5 4 (n=10).",
                  "Week   M T W T F S S\nTickets 1 0 2 1 0 3 1 1 0 2 4\n",
                  "Bins are labelled 0 1 2 3 4 5 6 7 8 9 in the chart.",
                  "A = [1 0 0 0 1 0 0 0 1 0 0 1]",
                  "Votes per round: 3 7 2 9 4 4 1 8 6 5 2",
                  "Seat map row C: 1 1 0 1 0 0 1 1 1 0"],
 "uk_nino": ["Replace filter PC123456A before Friday.", "Order ref SW 12 34 56 A shipped.", "Bay CE 10 12 14 A is free.",
             "Total HR 12\n   34 56 D items", "Section JK 12 34\n56 C. Contents", "Lot MA 123456 B passed QA.",
             "Gate WP 22 41 07 C closes at 6."],
 "email_obfuscated": ["The guide is available at docs.example.com today.", "Revenue was up at Amazon.com last quarter.",
                      "She logged in at portal.acme.io at 9am.", "We look at this dot com bubble again.",
                      "Tickets are sold at box office dot net prices.", "Data sits at rest in s3.region.io buckets."],
 "card_wrapped": ["021000021\n123456780\n026009593\n", "Routing 021000021\nAccount 4111111111\n",
                  "Ref 1234 5678\n9012 3456 7 units"],
 "ssn_wrapped": ["Build 123-45-\n6789 passed"],
 "dotted_initials": ["Uma Singh joined the U.S. desk.", "Nadia Vos works for Acme N.V. in Utrecht.",
                     "Sara Alves moved to Lisbon S.A. offices."],
 "nickname_prefix": ["Octavia Reyes will present on 3 Oct.", "Marcus Lee: deadline 14 Mar.", "Junia Park, Jun 2026 review",
                     "Decima Hart filed it on 2 Dec.", "Sunita Rao is off on Sun.", "Robert Kay said not to Rob the budget.",
                     "Donovan Fry: Don't wait.", "Augustine Bell, Aug figures", "Janetta Moss — Jan close"],
}
POS = {
 "phone_spaced": [("call me on 0 7 7 0 0 9 0 0 1 2 3", "0 7 7 0 0 9 0 0 1 2 3")],
 "uk_nino": [("NI number: JM 12 34 56 C", "JM 12 34 56 C"), ("NINO AB 12 3\n4 56 C", "AB 12 3\n4 56 C")],
 "email_obfuscated": [("write to jane.roe at example dot com", "jane.roe at example dot com"),
                      ("jroe [at] mail [dot] example [dot] org", "jroe [at] mail [dot] example [dot] org")],
}
out = os.path.join(os.path.dirname(__file__), "h13_probes.jsonl")
with open(out, "w") as f:
    for rid, xs in NEG.items():
        for t in xs: f.write(json.dumps({"rule": rid, "kind": "neg", "text": t}) + "\n")
    for rid, xs in POS.items():
        for t, v in xs: f.write(json.dumps({"rule": rid, "kind": "pos", "text": t, "value": v}) + "\n")
print(out)
