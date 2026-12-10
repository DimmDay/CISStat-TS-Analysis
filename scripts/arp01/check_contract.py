#!/usr/bin/env python3
"""Deterministic ARP-01 schemas/examples. No database or runtime registration."""

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from apps.api.accounts.personal_access_contract import (
    VERSION,
    COMMAND,
    PreparedProfile,
    AccountSnapshot,
    FundingSnapshot,
    TransitionPlan,
    parse_command,
    build_transition_plan,
)
from datetime import datetime


def text(value):
    return json.dumps(value, ensure_ascii=False, indent=2) + "\n"


def artifacts():
    schemas = {
        "commands": COMMAND.json_schema(),
        "prepared_profile": PreparedProfile.model_json_schema(),
        "account_snapshot": AccountSnapshot.model_json_schema(),
        "funding_snapshot": FundingSnapshot.model_json_schema(),
        "transition_plan": TransitionPlan.model_json_schema(),
    }
    result = {}
    for name, schema in schemas.items():
        result[f"docs/arp01/{name}.schema.json"] = text(
            {
                "$schema": "https://json-schema.org/draft/2020-12/schema",
                "$id": f"urn:cisstat:{VERSION}:{name}",
                **schema,
            }
        )
    data = json.loads(
        (ROOT / "tests/fixtures/arp01/expired_trial.json").read_text(encoding="utf-8")
    )
    result["docs/arp01/examples/edit_policy.json"] = text(data["edit"])
    result["docs/arp01/examples/issue_access.json"] = text(data["issue"])
    parse_command(text(data["edit"]))
    plan = build_transition_plan(
        parse_command(text(data["issue"])),
        PreparedProfile.model_validate_json(text(data["profile"])),
        AccountSnapshot.model_validate_json(text(data["snapshot"])),
        FundingSnapshot.model_validate_json(text(data["funding_snapshot"])),
        now=datetime.fromisoformat(data["now"]),
    )
    result["docs/arp01/examples/transition_plan.json"] = text(
        plan.model_dump(mode="json")
    )
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check", action="store_true")
    group.add_argument("--write", action="store_true")
    args = parser.parse_args(argv)
    for path, expected in artifacts().items():
        target = ROOT / path
        if args.write:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(expected, encoding="utf-8")
        elif not target.is_file() or target.read_text(encoding="utf-8") != expected:
            print("ARP-01 artifact drift: " + path, file=sys.stderr)
            return 1
    print("ARP-01 schemas/examples: PASS (contract only; no runtime effect)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
