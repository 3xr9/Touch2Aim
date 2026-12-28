from cases import CASES
from .test_aim import audit

cases = CASES.copy()


def inspect_log(text, selected, check):
    if "reload" in selected:
        check("release requests", r"Reload totals: release=(\d+)", lambda n: n > 0)
    if "aim" not in selected and "fire" not in selected:
        return
    minimum = 10 if "aim" in selected else 5
    check("pistol taps", r"Aim totals taps=(\d+)", lambda taps: taps >= minimum)
    _, stats = audit(text.splitlines())
    if stats["mixed"]:
        print("[CHECK] Use a single game session.")
        return "CHECK"
    print("Fire calls:", stats["calls"], "successes:", stats["logged_shots"],
          "rejected:", stats["rejected"], "off tap:", stats["extra"])
    print("Tap frames without a call:", stats["missing"], "repeat calls:", stats["repeated"],
          "calls without a target record:", stats["unmatched"])
    print("Targets:", stats["logged_targets"], "shots compared:", stats["compared"],
          "aim errors:", stats["aim_errors"], "call position errors:", stats["call_position_errors"])
    print("Moves after release:", stats["release_moves"], "missing releases:", stats["missing_release_trace"])
    if stats["rejected"]:
        print("[CHECK] Review every rejected call.")
    if not stats["counts_match"]:
        print("[CHECK] Cannot match calls to the final shot count.")
    if not stats["complete"]:
        print("[CHECK] Incomplete trace. Counts above cover logged events only.")
    return stats["result"]
