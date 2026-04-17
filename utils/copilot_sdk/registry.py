from __future__ import annotations

from pathlib import Path

from .models import RegistryEntry, SurfaceKind
from .parsers import build_registry_entry, parse_interface_metadata


GUIDANCE_FILES = {
    "github-readme": ".github/README.md",
    "copilot-instructions": ".github/copilot-instructions.md",
    "repo-guides-readme": ".github/repo-guides/README.md",
    "repo-guides-content-index": ".github/repo-guides/CONTENT_INDEX.md",
    "docs-readme": ".github/docs/README.md",
}


class KnowledgeBaseRegistry:
    def __init__(self, entries: list[RegistryEntry]):
        self._entries = entries
        self._by_kind: dict[SurfaceKind, list[RegistryEntry]] = {}
        self._by_key: dict[tuple[SurfaceKind, str], RegistryEntry] = {}

        for entry in entries:
            self._by_kind.setdefault(entry.kind, []).append(entry)
            self._by_key[(entry.kind, entry.id)] = entry

    @property
    def entries(self) -> list[RegistryEntry]:
        return list(self._entries)

    def list_by_kind(self, kind: SurfaceKind) -> list[RegistryEntry]:
        return list(self._by_kind.get(kind, []))

    def get(self, kind: SurfaceKind, entry_id: str) -> RegistryEntry | None:
        return self._by_key.get((kind, entry_id))


def _repo_root_from(path: Path | None) -> Path:
    return path or Path(__file__).resolve().parents[2]


def build_registry(repo_root: Path | None = None) -> KnowledgeBaseRegistry:
    resolved_repo_root = _repo_root_from(repo_root)
    github_root = resolved_repo_root / ".github"
    entries: list[RegistryEntry] = []

    for entry_id, relative_path in GUIDANCE_FILES.items():
        path = resolved_repo_root / relative_path
        if not path.exists():
            continue
        slug = path.stem.replace(".", "-")
        entries.append(
            build_registry_entry(
                kind=SurfaceKind.GUIDANCE,
                path=path,
                repo_root=resolved_repo_root,
                slug=slug,
                entry_id=entry_id,
            )
        )

    for path in sorted((github_root / "agents").glob("*.agent.md")):
        slug = path.name.removesuffix(".agent.md")
        entries.append(
            build_registry_entry(
                kind=SurfaceKind.AGENT,
                path=path,
                repo_root=resolved_repo_root,
                slug=slug,
                entry_id=slug,
            )
        )

    for path in sorted((github_root / "prompts").glob("*.prompt.md")):
        slug = path.name.removesuffix(".prompt.md")
        entries.append(
            build_registry_entry(
                kind=SurfaceKind.PROMPT,
                path=path,
                repo_root=resolved_repo_root,
                slug=slug,
                entry_id=slug,
            )
        )

    for path in sorted((github_root / "instructions").glob("*.instructions.md")):
        slug = path.name.removesuffix(".instructions.md")
        entries.append(
            build_registry_entry(
                kind=SurfaceKind.INSTRUCTION,
                path=path,
                repo_root=resolved_repo_root,
                slug=slug,
                entry_id=slug,
            )
        )

    for path in sorted((github_root / "skills").glob("*/SKILL.md")):
        slug = path.parent.name
        interface_path = path.parent / "agents" / "openai.yaml"
        interface = parse_interface_metadata(interface_path) if interface_path.exists() else None
        entries.append(
            build_registry_entry(
                kind=SurfaceKind.SKILL,
                path=path,
                repo_root=resolved_repo_root,
                slug=slug,
                entry_id=slug,
                interface=interface,
            )
        )

    return KnowledgeBaseRegistry(entries)
