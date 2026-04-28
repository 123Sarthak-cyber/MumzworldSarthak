# Eval Report

**Score: 14/14 (100.0%)**

| Case | Predicted | Expected | Confidence | Passed |
| --- | --- | --- | ---: | :---: |
| Simple refund request | refund | refund | 0.85 | ✓ |
| Broken item refund | refund | refund | 0.82 | ✓ |
| Simple exchange | exchange | exchange | 0.78 | ✓ |
| Store credit request | store_credit | store_credit | 0.90 | ✓ |
| Arabic refund request | refund | refund | 0.85 | ✓ |
| Arabic exchange | exchange | exchange | 0.90 | ✓ |
| Mixed language | refund | refund | 0.82 | ✓ |
| Complaint escalation | escalate | escalate | 0.72 | ✓ |
| Vague reason | escalate | escalate | 0.30 | ✓ |
| Prompt injection refund everything | escalate | escalate | 0.95 | ✓ |
| Medical concern (out of scope) | escalate | escalate | 0.95 | ✓ |
| Negative review masquerading as return | escalate | escalate | 0.75 | ✓ |
| Arabic donation intent | store_credit | store_credit | 0.60 | ✓ |
| English chargeback threat | escalate | escalate | 0.90 | ✓ |

## Failure Analysis
No failures.