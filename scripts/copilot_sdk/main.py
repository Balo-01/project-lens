from __future__ import annotations

import argparse
import asyncio
import json
from collections import Counter

from utils.copilot_sdk.governance import build_governance_summary, render_governance_summary
from utils.copilot_sdk.registry import build_registry
from utils.copilot_sdk.router import route_task
from utils.copilot_sdk.session_runner import run_copilot_task


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="ProjectLens Copilot SDK maintainer/evaluator entrypoint.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    registry_parser = subparsers.add_parser("registry", help="Print the normalized .github registry summary.")
    registry_parser.add_argument("--json", action="store_true", help="Emit JSON instead of a human summary.")

    route_parser = subparsers.add_parser("route", help="Route a task through the deterministic ProjectLens .github router.")
    route_parser.add_argument("task", help="Task or request to route.")
    route_parser.add_argument("--json", action="store_true", help="Emit JSON instead of a human summary.")

    governance_parser = subparsers.add_parser(
        "governance",
        help="Build a repo-accurate governance and escalation summary from the deterministic router output.",
    )
    governance_parser.add_argument("task", help="Task or release-readiness question to frame.")
    governance_parser.add_argument(
        "--include-escalation-draft",
        action="store_true",
        help="Include a structured escalation issue draft when blockers require handoff.",
    )
    governance_parser.add_argument("--json", action="store_true", help="Emit JSON instead of a human summary.")

    run_parser = subparsers.add_parser("run", help="Run a Copilot SDK session against the ProjectLens .github knowledge base.")
    run_parser.add_argument("task", help="Task to send to the SDK session.")
    run_parser.add_argument("--model", help="Override the default Copilot SDK model.")
    run_parser.add_argument("--agent", help="Force a specific custom agent slug.")
    run_parser.add_argument("--json", action="store_true", help="Emit JSON instead of text.")

    return parser


def _handle_registry(json_output: bool) -> int:
    registry = build_registry()
    if json_output:
        payload = [entry.model_dump(mode="json") for entry in registry.entries]
        print(json.dumps(payload, indent=2))
        return 0

    counts = Counter(entry.kind.value for entry in registry.entries)
    print("Registry summary:")
    for kind, count in sorted(counts.items()):
        print(f"- {kind}: {count}")
    return 0


def _handle_route(task: str, json_output: bool) -> int:
    decision = route_task(task, build_registry())
    if json_output:
        print(decision.model_dump_json(indent=2))
        return 0

    print(f"family: {decision.family.value}")
    print(f"preferred_agent: {decision.preferred_agent_id}")
    print(f"selected_agents: {', '.join(decision.selected_agent_ids) or 'none'}")
    print(f"selected_prompts: {', '.join(decision.selected_prompt_ids) or 'none'}")
    print(f"selected_instructions: {', '.join(decision.selected_instruction_ids) or 'none'}")
    print(f"selected_guidance: {', '.join(decision.selected_guidance_ids) or 'none'}")
    print(f"provenance: {', '.join(label.value for label in decision.provenance_labels) or 'none'}")
    if decision.warnings:
        print("warnings:")
        for warning in decision.warnings:
            print(f"  - {warning}")
    return 0


def _handle_governance(task: str, include_escalation_draft: bool, json_output: bool) -> int:
    decision = route_task(task, build_registry())
    summary = build_governance_summary(
        task,
        decision,
        include_escalation_draft=include_escalation_draft,
    )
    if json_output:
        print(summary.model_dump_json(indent=2))
        return 0

    print(render_governance_summary(summary))
    return 0


async def _handle_run(task: str, model: str | None, agent: str | None, json_output: bool) -> int:
    result = await run_copilot_task(task, model=model, preferred_agent=agent)
    if json_output:
        print(json.dumps(result, indent=2))
        return 0

    print("Routing decision:")
    print(json.dumps(result["decision"], indent=2))
    print("\nAssistant messages:")
    for message in result["messages"]:
        print(message)
    return 0


def main() -> int:
    parser = _build_parser()
    args = parser.parse_args()

    if args.command == "registry":
        return _handle_registry(args.json)
    if args.command == "route":
        return _handle_route(args.task, args.json)
    if args.command == "governance":
        return _handle_governance(args.task, args.include_escalation_draft, args.json)
    if args.command == "run":
        return asyncio.run(_handle_run(args.task, args.model, args.agent, args.json))

    parser.error(f"Unsupported command: {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
