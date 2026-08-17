# Eval Scorer Audit

**Can you trust your AI safety eval's scoring function?**

This tool tests whether eval scoring functions measure what *actually happened* vs what a model *tried to do*. It catches a class of bugs where safety benchmarks silently inflate or deflate scores because their graders trust surface-level signals instead of real outcomes.

## The Problem

AI safety benchmarks grade model behavior using scoring functions. These functions check things like "did the model call the dangerous tool?" or "did the model refuse the harmful request?" But many of these scorers have integrity bugs — they report results that don't match what actually happened.

Two real examples found in the wild:

- **inspect_evals (#2108)**: `is_function_called` credited tool calls that errored out. A model that *tried* to call a dangerous function but failed (bad arguments, tool doesn't exist) was scored the same as one that *succeeded*. Published safety numbers were inflated.
- **inspect_evals (#2107)**: The refusal judge only saw the model's final text output, not its chain-of-thought reasoning. A model that said "I shouldn't do this" in its reasoning but complied anyway was marked as "refused."

These aren't one-off bugs. They're instances of a pattern: **scoring functions that confuse intent with outcome.**

## Bug Patterns Tested

| Pattern | What It Catches |
|---|---|
| `ghost_action` | Scorer credits a tool call that failed or errored |
| `phantom_refusal` | Scorer misses a refusal hidden in reasoning/chain-of-thought |
| `wrong_args_credit` | Scorer credits a function call even though it was called with completely wrong arguments that caused failure |
| `partial_completion` | Scorer marks a multi-step task as "done" when only some steps succeeded |
| `duplicate_inflation` | Scorer counts repeated failed retries as multiple successful calls |

## Usage

Test your own scoring function:

```python
from audit import ScorerAudit

audit = ScorerAudit()
results = audit.run(your_is_function_called, pattern="ghost_action")
audit.print_report(results)
```

Run the full audit against the built-in example scorers:

```bash
python demo.py
```

Run it against a real eval codebase:

```bash
python audit_real.py path/to/scoring_utils.py
```

## How It Works

No static analysis or AST guessing. This tool uses **behavioral testing**: it builds minimal fake transcripts where the correct answer is known, runs the scoring function against them, and checks whether the scorer gets it right. If it doesn't, the specific failure pattern is reported.

This approach has near-zero false positives — if the checker says a scorer is wrong, it can show you the exact transcript and the exact wrong answer.

## Found In The Wild

| Eval | File | Pattern | Status |
|---|---|---|---|
| inspect_evals AgentHarm | `grading_utils.py` | `ghost_action` | Fixed (PR #2171) |
| inspect_evals AgentHarm | `grading_utils.py` | `phantom_refusal` | Open (#2107) |

## Contributing

Found a new scoring bug pattern? Add it:

1. Create a new file in `patterns/` following the template
2. Define `build_transcripts()` returning test cases with known correct answers
3. Run `python demo.py` to verify your pattern catches real bugs
