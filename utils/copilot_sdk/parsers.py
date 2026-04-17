from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import yaml

from .models import InterfaceMetadata, RegistryEntry, SurfaceKind, SurfaceSection

FRONTMATTER_PATTERN = re.compile(r"\A---\s*\n(.*?)\n---\s*(?:\n|$)", re.DOTALL)
HEADING_PATTERN = re.compile(r"^(#{1,6})\s+(.*?)\s*$", re.MULTILINE)
MARKDOWN_LINK_PATTERN = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
CODE_REFERENCE_PATTERN = re.compile(r"`([^`]+)`")


def load_text(path: Path) -> str:
    return path.read_text(encoding="utf-8").strip()


def parse_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    match = FRONTMATTER_PATTERN.match(text)
    if not match:
        return {}, text.strip()

    frontmatter = yaml.safe_load(match.group(1)) or {}
    if not isinstance(frontmatter, dict):
        raise ValueError("Markdown frontmatter must parse to a mapping.")

    body = text[match.end() :].strip()
    return frontmatter, body


def split_markdown_sections(body: str) -> list[SurfaceSection]:
    matches = list(HEADING_PATTERN.finditer(body))
    if not matches:
        return []

    sections: list[SurfaceSection] = []
    for index, match in enumerate(matches):
        heading = match.group(2).strip()
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(body)
        content = body[start:end].strip()
        sections.append(SurfaceSection(heading=heading, content=content))
    return sections


def extract_references(body: str) -> list[str]:
    references: list[str] = []
    seen: set[str] = set()

    for match in MARKDOWN_LINK_PATTERN.findall(body):
        if match not in seen:
            references.append(match)
            seen.add(match)

    for match in CODE_REFERENCE_PATTERN.findall(body):
        if "/" in match and match not in seen:
            references.append(match)
            seen.add(match)

    return references


def normalize_apply_to(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if isinstance(value, str):
        return [item.strip() for item in value.split(",") if item.strip()]
    return [str(value).strip()]


def parse_interface_metadata(path: Path) -> InterfaceMetadata:
    payload = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    interface = payload.get("interface") or {}
    if not isinstance(interface, dict):
        raise ValueError(f"{path} does not contain a valid interface mapping.")
    return InterfaceMetadata(
        display_name=interface.get("display_name"),
        short_description=interface.get("short_description"),
        default_prompt=interface.get("default_prompt"),
    )


def build_registry_entry(
    *,
    kind: SurfaceKind,
    path: Path,
    repo_root: Path,
    slug: str,
    entry_id: str,
    interface: InterfaceMetadata | None = None,
) -> RegistryEntry:
    raw_text = path.read_text(encoding="utf-8")
    frontmatter, body = parse_frontmatter(raw_text)
    title = str(frontmatter.get("name") or frontmatter.get("title") or slug)
    description = str(frontmatter.get("description") or "")
    tools = [str(item).strip() for item in frontmatter.get("tools", []) or [] if str(item).strip()]
    argument_hint = frontmatter.get("argument-hint")
    agent_ref = frontmatter.get("agent")

    return RegistryEntry(
        kind=kind,
        id=entry_id,
        slug=slug,
        title=title,
        description=description,
        source_path=str(path.relative_to(repo_root)),
        frontmatter=frontmatter,
        body=body,
        tools=tools,
        argument_hint=str(argument_hint).strip() if argument_hint else None,
        agent_ref=str(agent_ref).strip() if agent_ref else None,
        apply_to=normalize_apply_to(frontmatter.get("applyTo")),
        sections=split_markdown_sections(body),
        references=extract_references(body),
        interface=interface,
    )
