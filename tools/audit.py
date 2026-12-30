#!/usr/bin/env python3
"""Audit real Fleet artifacts without copying private paths, logs or player data."""
import argparse
import json
from pathlib import Path


FORBID = ("TRAP_", "CMD_EXEC_FAIL", "SVC_ERR_", "QUARANTINE", "PACK_SYNC_DECLINED",
          "Failed to load recipe", "Missing texture", "Unable to load model")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def snapshots(client):
    for path in sorted(client.glob("*.json")):
        if path.name == "report.json":
            continue
        state = read(path)
        require(state["mc_version"] == "26.4.1" and state["in_world"], "Unexpected game session")
        require(state["failed_mods"] == state["trap_count"] == state["quarantined_count"]
                == state["dropped_commands"] == 0, "Runtime fault in " + path.name)
        require(state["mod_count"] == state["active_mods"], "Unloaded mod")
        yield path.stem, state


def inputs(state):
    menu = state["client"]["menu"]
    cells = [(v["item"], v["count"], v["eq_id"]) for v in menu["slots"]]
    return menu["container_id"], menu["state_id"], menu["carried"], cells


def check_selection(a, b):
    cid, revision, carried, cells = inputs(a)
    other, changed, next_carried, updated = inputs(b)
    require(cid == other and revision != changed, "Selection lacks a server revision on the same menu")
    require(carried == next_carried and len(cells) == len(updated) == 46
            and cells[1:] == updated[1:] and cells[0] != updated[0],
            "Selection must change only the result")


def check_mp(case, outcome, scenarios):
    srv = outcome["server"]
    require(srv["ready"] and srv["exit_code"] == 0, "Dedicated server did not exit cleanly")
    restarts = srv.get("restarts", 0)
    for phase in srv.get("stages", []):
        require(phase["exit_code"] == 0 and phase["stop_mode"] == "clean", "Dirty restart")
    server = case / "server"
    logs = sorted(server.glob("latest-stage*.log")) or [server / "latest.log"]
    combined = "\n".join(f.read_text(errors="replace") for f in logs)
    steps = marks = 0
    mods = set()
    for who in outcome["clients"]:
        client = case / "clients" / who
        report = read(client / "report.json")
        require(report["ok"] and not report["errors"] and not report["trap_count"], "Client fault")
        require(report["steps_passed"] == report["steps_total"] > 0, "Incomplete script")
        require(report["exit_codes"] == [0] * (1 + restarts), "Client exit code")
        require(report["joins"] == report["disconnects"] == 1 + restarts, "Missing reconnect")
        steps += report["steps_passed"]
        states = dict(snapshots(client))
        mods.update(v["active_mods"] for v in states.values())
        for before, after in [("before", "red"), ("overlap_before", "overlap_after"), ("two_before", "two_after")]:
            if before in states:
                check_selection(states[before], states[after])
        if "yellow_8" in states:
            for n in range(8, 0, -1):
                check_selection(states[f"yellow_{n}"], states[f"white_{n}"])
        if "selector_ready" in states:
            for label in ("selector_ready", "dismiss_open", "dismissed"):
                require((client / (label + ".png")).is_file(), "Missing dismissal frame")
                require(inputs(states["before"]) == inputs(states[label]),
                        "Opening or dismissing the strip changed the menu")
                require(states[label]["client"]["synth_queue_len"] == 0, "Mouse input still queued")
        for labels in [("named", "custom", "enchanted", "damaged"), ("smith_plain", "smith_patched"),
                       ("late_spare",)]:
            if labels[0] + "_before" not in states:
                continue
            for stack in labels:
                require(inputs(states[stack + "_before"]) == inputs(states[stack + "_after"]),
                        f"Stack or menu revision changed on {stack} input")
        if "refusal_before" in states:
            require("choiceproof:hole_b can't be placed due to empty ingredients" in combined,
                    "The negative fixture must contain an unresolved tag")
            require(inputs(states["refusal_before"]) == inputs(states["refusal_after"]),
                    "A refused selection changed the menu")
        if scenarios:
            script = read(scenarios.with_name(f"{scenarios.name}-{who}.json"))
            require(len(script["steps"]) == report["steps_total"], "Wrong scenario length")
            expected_states = {s["save_as"] for s in script["steps"] if s["type"] == "state"}
            require(expected_states == {stem + ".json" for stem in states}, "Wrong menu snapshots")
            for step in script["steps"]:
                expected = step.get("expect_log")
                if expected:
                    require(expected in combined, "Missing server marker " + expected)
                    marks += 1
                if step["type"] == "logs_contains" and step["target"] == "server":
                    require(step["pattern"] in combined, "Missing menu witness")
                    marks += 1
    return dict(clients=len(outcome["clients"]), steps=steps, server_checks=marks,
                restarts=restarts, active_mods=sorted(mods), vanilla_server=outcome["server_vanilla"])


def audit(case, scenarios):
    outcome = read(case / "result.json")
    require(outcome["ok"] and not outcome["errors"], "Fleet case failed")
    logs = sorted(case.rglob("latest*.log"))
    require(logs, "No game logs")
    for log in logs:
        content = log.read_text(errors="replace")
        require(content, "Empty game log")
        for phrase in FORBID:
            require(phrase not in content, f"Runtime error {phrase}")
    kind = outcome["kind"]
    if kind == "multiplayer":
        details = check_mp(case, outcome, scenarios)
    elif kind == "server":
        require(outcome["ready"] and outcome["exit_code"] == 0, "Bad server exit")
        require(len(outcome["stages"]) == 2, "Missing restart")
        for stage, mark in zip(outcome["stages"], ["PM_RELOADED", "PM_RESTARTED"]):
            require(stage["ready"] and not stage["skipped"] and not stage["errors"]
                    and stage["exit_code"] == 0 and stage["stop_mode"] == "clean", "Bad stage")
            require(mark in (case / stage["latest_log"]).read_text(errors="replace"), "Missing " + mark)
        details = dict(stages=2)
    elif kind == "client":
        report = read(case / "report.json")
        require(outcome["exit_code"] == 0 and report["ok"] and report["scenarios"], "Bad client exit")
        checks = 0
        for entry in report["scenarios"]:
            require(entry["passed"] == entry["total_steps"] == len(entry["results"]) > 0
                    and not entry["failed"] and not entry["skipped"] and entry["aborted_at"] is None
                    and all(item["ok"] for item in entry["results"]), "Incomplete client scenario")
            checks += entry["passed"]
        details = dict(checks=checks)
    else:
        raise ValueError("Expected a server, client or multiplayer job")
    print(json.dumps(dict(kind=kind, **details), sort_keys=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path, help="Dedicated Fleet job or batch output directory")
    parser.add_argument("--scenario", type=Path, help="Multiplayer input prefix, for example runs/basic")
    args = parser.parse_args()
    for summary in args.results.rglob("summary.json"):
        batch = read(summary)
        require(batch["total"] == batch["passed"] == len(batch["results"]) > 0 and not batch["failed"],
                "Fleet batch incomplete")
        for job in batch["results"]:
            path = summary.parent / str(job["host"]) / job["job_id"] / "result.json"
            require(job["ok"] and job["marrow_runtime"] == "0.3.26" and path.is_file(),
                    "Missing, failed or mismatched job")
    results = sorted(args.results.rglob("result.json"))
    require(results, "No results")
    for path in results:
        audit(path.parent, args.scenario)
