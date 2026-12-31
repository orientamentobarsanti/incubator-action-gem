#!/usr/bin/env python3
"""Compila con Gemini i campi role che iniziano con 'Da descrivere:' in repo_map.json."""

from __future__ import annotations

import argparse
import json
import os
import time
from pathlib import Path

from google import genai
from google.genai import errors

RETRY_DELAYS_503 = (5, 10, 20, 40)


def is_quota_or_limit_error(exc: errors.APIError) -> bool:
    code = getattr(exc, "code", None)
    msg = str(exc).lower()
    return code == 429 or "resource_exhausted" in msg or "quota" in msg or "rate limit" in msg


def call_with_503_retry(
    client: genai.Client,
    model: str,
    prompt: str,
    label: str,
) -> tuple[str | None, str | None]:
    """Chiama un modello con retry su 503.

    Ritorna (testo_o_None, stato_errore):
    - stato_errore = None se ok
    - stato_errore = 'limit' se quota/token esauriti (429 / RESOURCE_EXHAUSTED)
    - stato_errore = '503' se sovraccarico persistente dopo i tentativi
    - stato_errore = 'other' per altri errori API
    """
    for attempt_idx, delay in enumerate((0, *RETRY_DELAYS_503)):
        if delay:
            print(f"[503] {label} su {model}: attendo {delay}s prima di riprovare...")
            time.sleep(delay)

        try:
            resp = client.models.generate_content(model=model, contents=prompt)
            text = (resp.text or "").strip().splitlines()[0] if resp.text else ""
            return text.strip('"').strip("'"), None
        except errors.ServerError as exc:
            if exc.code == 503 and attempt_idx < len(RETRY_DELAYS_503):
                continue
            print(f"[WARN] ServerError {exc.code} su {label} ({model}): {exc.message}")
            return None, "503" if exc.code == 503 else "other"
        except errors.APIError as exc:
            if is_quota_or_limit_error(exc):
                print(f"[LIMIT] Quota/token esauriti su {label} ({model}): {exc.message}")
                return None, "limit"
            print(f"[WARN] APIError {exc.code} su {label} ({model}): {exc.message}")
            return None, "other"

    return None, "503"


def summarize_file(
    client: genai.Client,
    model: str,
    fallback_model: str,
    rel_path: str,
    content: str,
    exports: list[str],
    force_fallback: bool = False,
) -> tuple[str | None, bool]:
    """Ritorna (descrizione_o_None, attiva_fallback_per_i_prossimi_file)."""
    prompt = (
        "Scrivi UNA sola frase in italiano (max 18 parole) che descriva cosa contiene e fa questo file.\n"
        f"Percorso: {rel_path}\n"
        f"Export rilevati: {', '.join(exports) if exports else 'nessuno'}\n"
        f"Estratto codice:\n```\n{content[:4000]}\n```"
    )

    use_fallback = force_fallback
    if not use_fallback:
        desc, status = call_with_503_retry(client, model, prompt, rel_path)
        if status is None:
            return desc, False
        if status == "limit":
            use_fallback = True
        else:
            return None, False

    if fallback_model and fallback_model != model:
        print(f"[FALLBACK] Uso {fallback_model} per {rel_path}...")
        desc, status = call_with_503_retry(client, fallback_model, prompt, rel_path)
        if status is None:
            return desc, use_fallback
        if status == "limit":
            print(f"[WARN] Anche {fallback_model} ha raggiunto il limite/quota.")
            return None, True

    return None, use_fallback


def count_pending(files: dict) -> int:
    pending = 0
    for meta in files.values():
        if isinstance(meta, dict):
            role = str(meta.get("role", "")).strip().lower()
            if role.startswith("da descrivere:"):
                pending += 1
    return pending


def save_map(map_path: Path, data: dict) -> None:
    map_path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=".")
    parser.add_argument("--map", default="repo_map.json")
    parser.add_argument("--model", default="gemini-3.5-flash")
    parser.add_argument("--fallback-model", default="gemini-3.5-flash-lite")
    parser.add_argument("--max-files", type=int, default=40)
    args = parser.parse_args()

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise SystemExit("GEMINI_API_KEY mancante: salta o configura il Secret.")

    root = Path(args.root).resolve()
    map_path = (root / args.map).resolve()
    data = json.loads(map_path.read_text(encoding="utf-8"))
    files = data.get("files", {})
    if not isinstance(files, dict):
        files = {}

    initial_pending = count_pending(files)
    client = genai.Client(api_key=api_key)

    updated = 0
    sticky_fallback = False
    fatal_error: Exception | None = None

    try:
        for rel_path, meta in files.items():
            if updated >= args.max_files:
                break
            if not isinstance(meta, dict):
                continue
            role = str(meta.get("role", ""))
            if not role.strip().lower().startswith("da descrivere:"):
                continue

            target = root / rel_path
            if not target.is_file():
                continue

            content = target.read_text(encoding="utf-8", errors="ignore")
            exports = meta.get("exports") if isinstance(meta.get("exports"), list) else []

            desc, sticky_fallback = summarize_file(
                client=client,
                model=args.model,
                fallback_model=args.fallback_model,
                rel_path=rel_path,
                content=content,
                exports=exports,
                force_fallback=sticky_fallback,
            )
            if desc:
                meta["role"] = desc
                updated += 1
                if updated % 5 == 0:
                    save_map(map_path, data)
    except Exception as exc:
        fatal_error = exc
        print(f"[ERROR] Interrotto durante l'arricchimento IA: {exc}")
    finally:
        save_map(map_path, data)
        remaining = count_pending(files)
        print(
            f"Riepilogo IA in {map_path}: completati {updated} file "
            f"(iniziali 'Da descrivere:': {initial_pending}, rimanenti 'Da descrivere:': {remaining})."
        )

    if fatal_error is not None:
        raise SystemExit(1)


if __name__ == "__main__":
    main()