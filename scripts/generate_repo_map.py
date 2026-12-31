#!/usr/bin/env python3
"""Genera o aggiorna repo_map.json in modo incrementale per qualsiasi progetto."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

DEFAULT_IGNORES = {
    ".git",
    ".github",
    ".dart_tool",
    ".idea",
    ".vscode",
    "build",
    "dist",
    "node_modules",
    "venv",
    ".venv",
    "__pycache__",
    "ios",
    "macos",
    "linux",
    "web",
    "windows",
    "android/.gradle",
}

ALLOWED_EXTS = {
    ".dart",
    ".py",
    ".ts",
    ".tsx",
    ".js",
    ".jsx",
    ".go",
    ".rs",
    ".java",
    ".kt",
    ".yaml",
    ".yml",
    ".json",
    ".md",
}

EXPORT_PATTERNS = [
    re.compile(r"^\s*(?:abstract\s+|sealed\s+|final\s+)?class\s+([A-Za-z0-9_]+)"),
    re.compile(r"^\s*enum\s+([A-Za-z0-9_]+)"),
    re.compile(r"^\s*mixin\s+([A-Za-z0-9_]+)"),
    re.compile(r"^\s*export\s+(?:async\s+)?(?:function|class|const)\s+([A-Za-z0-9_]+)"),
    re.compile(r"^\s*def\s+([A-Za-z0-9_]+)\s*\("),
    re.compile(r"^\s*(?:pub\s+)?(?:fn|struct|enum|trait)\s+([A-Za-z0-9_]+)"),
]


def should_ignore(rel_parts: tuple[str, ...], extra_ignores: set[str]) -> bool:
    ignored = DEFAULT_IGNORES | extra_ignores
    if any(part in ignored for part in rel_parts):
        return True
    joined = "/".join(rel_parts)
    return any(joined.startswith(prefix.rstrip("/") + "/") for prefix in ignored if "/" in prefix)


def extract_exports(file_path: Path) -> list[str]:
    if file_path.suffix == ".json":
        return []
    exports: list[str] = []
    try:
        lines = file_path.read_text(encoding="utf-8", errors="ignore").splitlines()[:250]
    except OSError:
        return []

    for line in lines:
        for pat in EXPORT_PATTERNS:
            m = pat.match(line)
            if m:
                name = m.group(1)
                if not name.startswith("_") and name not in exports:
                    exports.append(name)
                if len(exports) >= 12:
                    return exports
    return exports


def infer_features(rel_path: str) -> list[str]:
    parts = [p.lower() for p in Path(rel_path).parts]
    tags: list[str] = []
    for candidate in (
        "auth",
        "settings",
        "api",
        "client",
        "models",
        "widgets",
        "tests",
        "scripts",
        "router",
        "storage",
        "layout",
    ):
        if candidate in parts or any(candidate in p for p in parts):
            tags.append(candidate)
    return tags[:5]


def main() -> None:
    parser = argparse.ArgumentParser(description="Genera repo_map.json in modo incrementale.")
    parser.add_argument("--root", default=".", help="Directory radice del progetto")
    parser.add_argument("--out", default="repo_map.json", help="File di output")
    parser.add_argument("--project", default="", help="Nome progetto (default: nome cartella)")
    parser.add_argument("--ignore", action="append", default=[], help="Cartelle extra da ignorare")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    out_path = (root / args.out).resolve()
    project_name = args.project.strip() or root.name

    existing: dict = {}
    if out_path.exists():
        try:
            existing = json.loads(out_path.read_text(encoding="utf-8"))
        except Exception:
            existing = {}

    existing_files: dict = existing.get("files", {}) if isinstance(existing.get("files"), dict) else {}
    new_files: dict[str, dict] = {}

    all_files = sorted(
        p for p in root.rglob("*") if p.is_file() and p.resolve() != out_path
    )

    for path in all_files:
        rel = path.relative_to(root)
        if should_ignore(rel.parts, set(args.ignore)):
            continue
        if path.suffix.lower() not in ALLOWED_EXTS:
            continue

        rel_str = rel.as_posix()
        exports = extract_exports(path)
        prev = existing_files.get(rel_str)

        if isinstance(prev, dict):
            role = prev.get("role") or f"Modulo {rel.name}"
            features = prev.get("features") or infer_features(rel_str)
            prev_exports = prev.get("exports")
            final_exports = exports if exports else (prev_exports if isinstance(prev_exports, list) else [])
        elif isinstance(prev, str) and prev.strip():
            role = prev.strip()
            features = infer_features(rel_str)
            final_exports = exports
        else:
            role = f"Da descrivere: {rel.name}"
            features = infer_features(rel_str)
            final_exports = exports

        new_files[rel_str] = {
            "role": role,
            "features": features,
            "exports": final_exports,
        }

    payload = {
        "project": project_name,
        "summary": existing.get("summary") or f"Repository {project_name}",
        "files": new_files,
    }

    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Generato {out_path} con {len(new_files)} file mappati.")


if __name__ == "__main__":
    main()