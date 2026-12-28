"""A finding that covers part of an amount must cover all of it (a model marked only "$12" of "$12,500")."""
import os, sys
import pytest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from redactd.post import Span, finalize

CASES = [  # text, what the model marked, what must be redacted
    ("Bonus of $12,500 approved.", "$12", "$12,500"),
    ("Salary is £54,200 a year.", "£54", "£54,200"),
    ("Salary is £54,200 a year.", "200", "54,200"),
    ("Total 1,234,567.89 due.", "234", "1,234,567.89"),
    ("Pay 12,34,567 now.", "34", "12,34,567"),
    ("Fee $99.95 charged.", "$99", "$99.95"),
]

@pytest.mark.parametrize("text,marked,expected", CASES)
def test_partial_amount_is_widened(text, marked, expected):
    a = text.index(marked)
    out = finalize(text, [Span(a, a + len(marked), "DEMOGRAPHIC", "distilled", 0.9, "salary")])
    assert [text[s.start:s.end] for s in out] == [expected]

def test_lists_and_years_are_not_joined():
    text = "Rooms 12, 500 and 2027,2028 booked."
    out = finalize(text, [Span(6, 8, "DEMOGRAPHIC", "distilled", 0.9, "x")])
    assert [text[s.start:s.end] for s in out] == ["12"]
