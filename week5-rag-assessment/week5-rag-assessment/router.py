"""Route a question to policy (RAG), data (SQL tools) or mixed (both)."""
import re

DATA_PAT = re.compile(r"\b(balance|how many|count|number of|headcount|employees? (in|of)|how much leave)\b", re.I)
POLICY_PAT = re.compile(
    r"\b(policy|rule|allowed|form|deadline|carry|accrual|accrues|remote|handbook|process|approve[sd]?|"
    r"salary|conduct|notice|holidays?|hours|report|concerns?)\b", re.I)


def route(question):
    has_data = bool(DATA_PAT.search(question))
    has_policy = bool(POLICY_PAT.search(question))
    if has_data and has_policy:
        return "mixed"
    if has_data:
        return "data"
    return "policy"
