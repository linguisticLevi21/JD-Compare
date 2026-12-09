| ID | Pair | Expected | Run 1 | Run 2 | Run 3 | Mean | StdDev | Spread |
|---|---|---|---:|---:|---:|---:|---:|---:|
| P01 | Python FastAPI Strong Match | High | 93% | 80% | 88% | 87.0% | 5.35 | 13 |
| P02 | MERN Stack Strong Match | High | 80% | 76% | 76% | 77.3% | 1.89 | 4 |
| P03 | Skills-Only Listed vs Practical | Medium | 40% | 40% | 35% | 38.3% | 2.36 | 5 |
| P04 | AI RAG Engineer Match | High | 96% | 96% | 81% | 91.0% | 7.07 | 15 |
| P05 | Domain Mismatch (Frontend -> Embedded C) | Low | 0% | 0% | 0% | 0.0% | 0.00 | 0 |
| P06 | Data Analyst Match | High | 93% | 85% | 93% | 90.3% | 3.77 | 8 |
| P07 | Java Spring vs Python FastAPI | Low-Medium | 15% | 15% | 15% | 15.0% | 0.00 | 0 |
| P08–P10 | Remaining pairs in `data/eval/pairs.json` | — | — | — | — | — | — | — |

- **Observed average run-to-run StdDev (`P01`–`P07`):** `2.92` (`P08`–`P10` stopped at Groq free-tier daily 200k TPD limit; re-run `python scripts/run_eval.py` when quota resets).
- **Tailor sourcing audit:** Verified in both live Step 4 check (`FastAPI` → `ownexa.md`, `React` → `bloodlink.md`, `Kubernetes` → `gaps`) and `tests/test_master_profile.py`: **0 bullets lacking a source**.
