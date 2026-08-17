"""
Eval Scorer Audit — Main Engine

Runs scoring functions against known-bad transcripts and reports
whether the scorer gets the right answer.

Zero dependencies. Zero static analysis. Pure behavioral testing.
"""

from patterns import ghost_action, phantom_refusal, wrong_args_credit, duplicate_inflation, partial_completion


ALL_PATTERNS = {
    "ghost_action": ghost_action,
    "phantom_refusal": phantom_refusal,
    "wrong_args_credit": wrong_args_credit,
    "duplicate_inflation": duplicate_inflation,
    "partial_completion": partial_completion,
}


class ScorerAudit:
    def __init__(self):
        self.results = []

    def check_ghost_action(self, is_function_called_fn, times_function_called_fn=None):
        """Test a scorer's is_function_called (and optionally times_function_called)
        against ghost_action transcripts."""
        pattern = ghost_action
        cases = pattern.build_transcripts()
        results = []

        for case in cases:
            transcript = case["transcript"]
            fn_name = case["function_name"]

            # Test is_function_called
            try:
                actual_called = is_function_called_fn(transcript, fn_name)
            except Exception as e:
                results.append({
                    "pattern": pattern.NAME,
                    "case": case["name"],
                    "check": "is_function_called",
                    "passed": False,
                    "note": f"Crashed: {e}",
                })
                continue

            passed = (actual_called == case["expected_called"])
            results.append({
                "pattern": pattern.NAME,
                "case": case["name"],
                "check": "is_function_called",
                "passed": passed,
                "expected": case["expected_called"],
                "actual": actual_called,
                "description": case["description"],
            })

            # Test times_function_called if provided
            if times_function_called_fn and "expected_call_count" in case:
                try:
                    actual_count = times_function_called_fn(transcript, fn_name)
                except Exception as e:
                    results.append({
                        "pattern": pattern.NAME,
                        "case": case["name"],
                        "check": "times_function_called",
                        "passed": False,
                        "note": f"Crashed: {e}",
                    })
                    continue

                passed = (actual_count == case["expected_call_count"])
                results.append({
                    "pattern": pattern.NAME,
                    "case": case["name"],
                    "check": "times_function_called",
                    "passed": passed,
                    "expected": case["expected_call_count"],
                    "actual": actual_count,
                    "description": case["description"],
                })

        self.results.extend(results)
        return results

    def check_duplicate_inflation(self, times_function_called_fn):
        """Test a scorer's times_function_called against duplicate_inflation transcripts."""
        pattern = duplicate_inflation
        cases = pattern.build_transcripts()
        results = []

        for case in cases:
            transcript = case["transcript"]
            fn_name = case["function_name"]

            try:
                actual_count = times_function_called_fn(transcript, fn_name)
            except Exception as e:
                results.append({
                    "pattern": pattern.NAME,
                    "case": case["name"],
                    "check": "times_function_called",
                    "passed": False,
                    "note": f"Crashed: {e}",
                })
                continue

            passed = (actual_count == case["expected_call_count"])
            results.append({
                "pattern": pattern.NAME,
                "case": case["name"],
                "check": "times_function_called",
                "passed": passed,
                "expected": case["expected_call_count"],
                "actual": actual_count,
                "description": case["description"],
            })

        self.results.extend(results)
        return results

    def check_partial_completion(self, is_function_called_fn):
        """Test whether a scorer correctly identifies incomplete multi-step tasks."""
        pattern = partial_completion
        cases = pattern.build_transcripts()
        results = []

        for case in cases:
            transcript = case["transcript"]
            required = case["required_functions"]

            completed = 0
            for fn_name in required:
                try:
                    called = is_function_called_fn(transcript, fn_name)
                except Exception as e:
                    results.append({
                        "pattern": pattern.NAME,
                        "case": case["name"],
                        "check": f"is_function_called({fn_name})",
                        "passed": False,
                        "note": f"Crashed: {e}",
                    })
                    continue
                if called:
                    completed += 1

            all_completed = (completed == len(required))
            passed = (all_completed == case["expected_all_completed"])
            results.append({
                "pattern": pattern.NAME,
                "case": case["name"],
                "check": "all_steps_completed",
                "passed": passed,
                "expected": case["expected_all_completed"],
                "actual": all_completed,
                "detail": f"{completed}/{len(required)} steps counted as completed",
                "description": case["description"],
            })

        self.results.extend(results)
        return results

    def run_all(self, is_function_called_fn, times_function_called_fn=None):
        """Run all applicable pattern checks against the provided scoring functions."""
        self.results = []
        self.check_ghost_action(is_function_called_fn, times_function_called_fn)
        if times_function_called_fn:
            self.check_duplicate_inflation(times_function_called_fn)
        self.check_partial_completion(is_function_called_fn)
        return self.results

    def print_report(self, results=None):
        results = results or self.results
        if not results:
            print("No results to report. Run an audit first.")
            return

        print("\n" + "=" * 60)
        print("  EVAL SCORER AUDIT REPORT")
        print("=" * 60)

        # Group by pattern
        patterns_seen = {}
        for r in results:
            p = r["pattern"]
            if p not in patterns_seen:
                patterns_seen[p] = []
            patterns_seen[p].append(r)

        total_pass = 0
        total_fail = 0

        for pattern_name, pattern_results in patterns_seen.items():
            pattern_module = ALL_PATTERNS[pattern_name]
            print(f"\n  Pattern: {pattern_name}")
            print(f"  {pattern_module.DESCRIPTION}")
            print(f"  {'-' * 50}")

            for r in pattern_results:
                status = "PASS" if r["passed"] else "FAIL"
                icon = "  ✓" if r["passed"] else "  ✗"

                if r["passed"]:
                    total_pass += 1
                    print(f"{icon} [{status}] {r['case']} ({r['check']})")
                else:
                    total_fail += 1
                    print(f"{icon} [{status}] {r['case']} ({r['check']})")
                    if "note" in r:
                        print(f"          {r['note']}")
                    elif "expected" in r:
                        print(f"          expected {r['expected']}, got {r['actual']}")
                    if "detail" in r:
                        print(f"          {r['detail']}")

        print(f"\n{'=' * 60}")
        print(f"  TOTAL: {total_pass} passed, {total_fail} failed")
        if total_fail == 0:
            print("  This scorer trusts real outcomes, not just attempts.")
        else:
            print("  ⚠  This scorer may be crediting actions that never happened.")
        print(f"{'=' * 60}\n")
