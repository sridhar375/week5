"""End-to-end pipeline: route -> retrieve or SQL -> answer, with 'I don't know' when unsupported."""
import os
import re

from config import RERANK_THRESHOLD
from router import route

DONT_KNOW = "I don't know."
DEPT = re.compile(r"\b(Engineering|HR|Finance|Sales|Marketing|Operations)\b", re.I)
_retriever = None


def get_retriever():
    global _retriever
    if _retriever is None:
        from retrieval.search import Retriever
        _retriever = Retriever()
    return _retriever


def data_answer(question):
    from security.sql_tools import get_leave_balance, count_employees
    m = re.search(r"\bE\d{4}\b", question)
    if m and re.search(r"balance|leave", question, re.I):
        r = get_leave_balance(m.group(0))
        return f"Employee {m.group(0)} has {r['balance']} days of annual leave left." if "balance" in r else None
    d = DEPT.search(question)
    if d and re.search(r"how many|count|number", question, re.I):
        n = count_employees(d.group(1).capitalize())["count"]
        return f"{n} employees work in {d.group(1).capitalize()}."
    return None


def generate(question, contexts):
    if os.getenv("OPENAI_API_KEY"):
        from openai import OpenAI
        client = OpenAI()
        ctx = "\n\n".join(f"[{i + 1}] {c}" for i, c in enumerate(contexts))
        resp = client.chat.completions.create(
            model=os.getenv("LLM_MODEL", "gpt-4o-mini"),
            temperature=0,
            messages=[
                {"role": "system", "content": "Answer only from the context. If the context does not "
                 "contain the answer, reply exactly: I don't know. Cite sources as [n]."},
                {"role": "user", "content": f"Context:\n{ctx}\n\nQuestion: {question}"},
            ],
        )
        return resp.choices[0].message.content.strip()
    return contexts[0][:400]  # extractive fallback without an LLM key


def run_pipeline(question, role, rerank=True):
    """Returns (answer, contexts)."""
    kind = route(question)
    contexts = []
    if kind in ("data", "mixed"):
        d = data_answer(question)
        if d:
            contexts.append(d)
    if kind in ("policy", "mixed"):
        hits = get_retriever().search(question, role, mode="hybrid_rerank" if rerank else "hybrid", top_k=5)
        if hits and (not rerank or hits[0][1] >= RERANK_THRESHOLD):
            contexts += [f"[{c['source']}, {c['page_or_section']}] {c['text']}" for c, _ in hits[:3]]
    if not contexts:
        return DONT_KNOW, []
    if kind == "data":
        return contexts[0], contexts
    return generate(question, contexts), contexts
