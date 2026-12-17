# Client Summary: Search Assistant Quality

**Purpose.** One assistant now answers employee questions across leave policy, the employee handbook, leave data and HR procedures. Each answer is drawn from the company's own documents and shows where it came from.

**Accuracy (faithfulness).** Faithfulness measures whether an answer says only what the source documents support. A score of _X_ means that roughly _X_ of every answer's statements can be traced back to a source. In plain terms, this is the assistant's resistance to making things up.

**Retrieval precision.** Context precision measures whether the passages the assistant reads before answering are the right ones. A score of _Y_ means that most of the material it uses is relevant to the question, which keeps answers focused and reduces wasted effort for the employee.

**Access control.** HR-only documents are never shown to employees. For a salary question asked by an employee, the assistant says it does not know rather than guessing.

**Recommendation.** Deploy configuration _B_ (larger chunks with reranking), which improved faithfulness from _A_ to _B_ and retrieval precision from _C_ to _D_, at the cost of _E_ ms of additional latency per question.

_Figures in italics are placeholders and are replaced with values from the saved RAGAS results before this summary is shared._
