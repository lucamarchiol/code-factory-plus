"""Read-only resolution of the factory policy; never edits a Hermes home."""

import argparse
import copy
import json
from pathlib import Path

PLAN = json.loads(
    (Path(__file__).resolve().parents[1] / "profiles/runtime.json").read_text(
        encoding="utf-8"
    )
)


def resolve(role, reason=None, *, used=False):
    row = PLAN["roles"][role]
    if reason is not None and (used or reason not in row["triggers"]):
        raise ValueError("Escalation non prevista o già consumata")
    cfg = copy.deepcopy(PLAN["common"])
    cfg["agent"].update(
        reasoning_effort=row["default" if reason is None else "ceiling"],
        max_turns=row["max_turns"],
        run_budget_seconds=row["run_minutes"] * 60,
    )
    return cfg


def admit(round_number, quota_blocked, capacity_full, uncertain_write):
    if (
        type(round_number) is not int
        or round_number < 1
        or not all(
            type(v) is bool for v in (quota_blocked, capacity_full, uncertain_write)
        )
    ):
        raise ValueError("Stato di ingresso non valido")
    if uncertain_write:
        return "reconcile"
    if round_number > PLAN["limits"]["feature_rounds"]:
        return "human"
    if quota_blocked:
        return "wait_quota"
    if capacity_full:
        return "wait_capacity"
    return "run"


def quota_action(remaining, *, exhausted=False):
    if type(exhausted) is not bool:
        raise ValueError("Stato quota non valido")
    if exhausted:
        return "pause"
    if remaining is None:
        return "serial"
    if type(remaining) not in (int, float) or not 0 <= remaining <= 100:
        raise ValueError("Percentuale non valida")
    if remaining < PLAN["limits"]["stop_automatic_below_pct"]:
        return "pause"
    if remaining < PLAN["limits"]["pause_new_work_below_pct"]:
        return "finish_only"
    return "normal"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role", choices=[*PLAN["roles"], "dispatcher"])
    parser.add_argument("--reason")
    args = parser.parse_args()
    try:
        if args.role == "dispatcher":
            if args.reason is not None:
                parser.error("Il dispatcher non usa un modello")
            cfg = PLAN["dispatcher"]
        else:
            cfg = resolve(args.role, args.reason)
    except ValueError as err:
        parser.error(str(err))
    print(json.dumps(cfg, indent=2))


if __name__ == "__main__":
    main()
