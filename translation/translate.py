#!/usr/bin/env python3
"""Incremental RU→EN Markdown translation using the Gemini REST API."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import json
import os
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "src"
TARGET = ROOT / "src-en"
STATE_FILE = ROOT / "translation" / "state.json"
PROMPT_FILE = ROOT / "translation" / "prompts" / "translate.md"
GLOSSARY_FILE = ROOT / "translation" / "glossary.yml"
TOKEN_RE = re.compile(r"ZXQPROTECTED\d{6}QXZ")
FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,}).*$")
INLINE_RE = re.compile(r"(`+)(.+?)\1")
HTML_RE = re.compile(r"</?[A-Za-z][^>]*>|<!--.*?-->", re.DOTALL)
LINK_DEST_RE = re.compile(r"(!?\[[^\]]*\]\()([^\s)]*(?:\([^)]*\)[^\s)]*)?)(\))")
BARE_URL_RE = re.compile(r"https?://[^\s<>\])}]+")







GEMINI_API_BASE_URL = "https://generativelanguage.googleapis.com/v1beta"


def gemini_api_request(path: str, timeout: int = 30) -> dict:
    """Send an authenticated request to Gemini API and return JSON."""
    api_key = os.environ.get("GEMINI_API_KEY")

    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not configured")

    request = urllib.request.Request(
        url=f"{GEMINI_API_BASE_URL}/{path.lstrip('/')}",
        headers={
            "x-goog-api-key": api_key,
            "Accept": "application/json",
        },
        method="GET",
    )

    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))

    except urllib.error.HTTPError as error:
        response_body = error.read().decode("utf-8", errors="replace")

        try:
            details = json.loads(response_body)
        except json.JSONDecodeError:
            details = {"raw_response": response_body}

        raise RuntimeError(
            "Gemini API diagnostic request failed: "
            f"HTTP {error.code}\n"
            f"{json.dumps(details, ensure_ascii=False, indent=2)}"
        ) from error


def diagnose_gemini_model(model: str) -> None:
    """Verify model availability and generateContent support."""
    print(f"Checking Gemini model: {model}")

    response = gemini_api_request("models")

    models = response.get("models", [])

    available_models = {
        item.get("name", "").removeprefix("models/"): item
        for item in models
    }

    model_info = available_models.get(model)

    if model_info is None:
        print(f"Model {model!r} is not available for this API key.")

        print("Available models supporting generateContent:")

        for item in models:
            methods = item.get("supportedGenerationMethods", [])

            if "generateContent" in methods:
                print(f"  - {item.get('name')}")

        raise RuntimeError(
            f"Gemini model {model!r} is not available "
            "or does not appear in the models list."
        )

    methods = model_info.get("supportedGenerationMethods", [])

    if "generateContent" not in methods:
        raise RuntimeError(
            f"Model {model!r} does not support generateContent. "
            f"Supported methods: {methods}"
        )

    print(f"Model {model!r} is available.")
    print("Supported methods:", ", ".join(methods))













def digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def protect_markdown(text: str) -> tuple[str, list[str]]:
    protected: list[str] = []

    def stash(value: str) -> str:
        token = f"ZXQPROTECTED{len(protected) + 1:06d}QXZ"
        protected.append(value)
        return token

    lines = text.splitlines(keepends=True)
    output: list[str] = []
    fence: str | None = None
    block: list[str] = []
    for line in lines:
        match = FENCE_RE.match(line)
        if fence is None and match:
            fence = match.group(1)
            block = [line]
        elif fence is not None:
            block.append(line)
            if match and match.group(1)[0] == fence[0] and len(match.group(1)) >= len(fence):
                output.append(stash("".join(block)))
                fence = None
                block = []
        else:
            output.append(line)
    if block:
        output.append(stash("".join(block)))

    value = "".join(output)
    # Inline code first; then HTML, link destinations and bare URLs.
    value = INLINE_RE.sub(lambda m: stash(m.group(0)), value)
    value = HTML_RE.sub(lambda m: stash(m.group(0)), value)
    value = LINK_DEST_RE.sub(lambda m: m.group(1) + stash(m.group(2)) + m.group(3), value)
    value = BARE_URL_RE.sub(lambda m: stash(m.group(0)), value)
    return value, protected


def restore_markdown(text: str, protected: list[str]) -> str:
    expected = {f"ZXQPROTECTED{i:06d}QXZ": value for i, value in enumerate(protected, 1)}
    found = TOKEN_RE.findall(text)
    if len(found) != len(expected) or set(found) != set(expected) or any(found.count(k) != 1 for k in expected):
        raise ValueError("Translation changed, removed, duplicated, or introduced protected placeholders")
    for token, value in expected.items():
        text = text.replace(token, value)
    if TOKEN_RE.search(text):
        raise ValueError("Unrestored protected placeholder remains")
    return text


def structural_signature(text: str) -> tuple:
    fences = []
    inline = []
    html = []
    links = []
    headings = []
    table_rows = []
    in_fence = False
    fence_char = ""
    for line in text.splitlines():
        match = FENCE_RE.match(line)
        if not in_fence and match:
            in_fence, fence_char = True, match.group(1)[0]
            fences.append((fence_char, len(match.group(1))))
            continue
        if in_fence:
            if match and match.group(1)[0] == fence_char:
                in_fence = False
            continue
        headings.extend([len(m.group(1)) for m in re.finditer(r"^(#{1,6})\s", line)])
        table_rows.append(line.count("|") if "|" in line else None)
    inline = tuple(INLINE_RE.findall(text))
    html = tuple(HTML_RE.findall(text))
    links = tuple(m.group(2) for m in LINK_DEST_RE.finditer(text))
    return tuple(fences), inline, html, links, tuple(headings), tuple(table_rows)


def request_translation(text: str, prompt: str, glossary: str, model: str, api_key: str) -> str:
    endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    body = {
        "system_instruction": {"parts": [{"text": prompt + "\n\nGlossary:\n" + glossary}]},
        "contents": [{"role": "user", "parts": [{"text": text}]}],
        "generationConfig": {"temperature": 0.15, "maxOutputTokens": 16384},
    }
    payload = json.dumps(body, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(endpoint, data=payload, headers={
        "Content-Type": "application/json", "x-goog-api-key": api_key,
    }, method="POST")
    for attempt in range(5):
        try:
            with urllib.request.urlopen(request, timeout=180) as response:
                data = json.loads(response.read().decode("utf-8"))
            parts = data.get("candidates", [{}])[0].get("content", {}).get("parts", [])
            result = "".join(part.get("text", "") for part in parts)
            if not result.strip():
                raise RuntimeError("Gemini returned an empty translation")
            return result.strip() + "\n"
        except urllib.error.HTTPError as error:
            if error.code not in (408, 429, 500, 502, 503, 504) or attempt == 4:
                detail = error.read().decode("utf-8", errors="replace")[:2000]
                raise RuntimeError(f"Gemini API HTTP {error.code}: {detail}") from error
        except (urllib.error.URLError, TimeoutError):
            if attempt == 4:
                raise
        time.sleep(min(60, 2 ** attempt * 2) + random.random())
    raise RuntimeError("Translation retries exhausted")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=SOURCE)
    parser.add_argument("--target", type=Path, default=TARGET)
    args = parser.parse_args()
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        parser.error("GEMINI_API_KEY is required")
    model = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
    prompt, glossary = PROMPT_FILE.read_text(encoding="utf-8"), GLOSSARY_FILE.read_text(encoding="utf-8")
    prompt_hash, glossary_hash = digest(prompt), digest(glossary)
    try:
        state = json.loads(STATE_FILE.read_text(encoding="utf-8"))
    except FileNotFoundError:
        state = {}
    files = sorted(args.source.rglob("*.md"))
    current: set[str] = set()
    min_interval = float(os.environ.get("TRANSLATION_MIN_INTERVAL", "12"))
    last_request = 0.0
    for source in files:
        relative = source.relative_to(args.source).as_posix()
        current.add(relative)
        destination = args.target / relative
        source_text = source.read_text(encoding="utf-8")
        source_hash = digest(source_text)
        entry = state.get(relative, {})
        if destination.exists() and entry == {
            "source": source_hash, "prompt": prompt_hash, "glossary": glossary_hash, "model": model,
        }:
            print(f"SKIP {relative}")
            continue
        protected_text, protected = protect_markdown(source_text)
        delay = min_interval - (time.monotonic() - last_request)
        if delay > 0:
            time.sleep(delay)
        translated = request_translation(protected_text, prompt, glossary, model, api_key)
        last_request = time.monotonic()
        restored = restore_markdown(translated, protected)
        if structural_signature(source_text) != structural_signature(restored):
            raise RuntimeError(f"Markdown structure validation failed: {relative}")
        destination.parent.mkdir(parents=True, exist_ok=True)
        temporary = destination.with_suffix(destination.suffix + ".tmp")
        temporary.write_text(restored, encoding="utf-8")
        temporary.replace(destination)
        state[relative] = {"source": source_hash, "prompt": prompt_hash, "glossary": glossary_hash, "model": model}
        STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
        STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"TRANSLATED {relative}")
    for stale in set(state) - current:
        state.pop(stale, None)
        (args.target / stale).unlink(missing_ok=True)
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    summary = args.target / "SUMMARY.md"
    if not summary.exists():
        raise RuntimeError("English SUMMARY.md was not generated")
    for match in re.finditer(r"\]\(([^)#]+\.md)(?:#[^)]*)?\)", summary.read_text(encoding="utf-8")):
        target = (args.target / match.group(1)).resolve()
        if not target.is_relative_to(args.target.resolve()) or not target.is_file():
            raise RuntimeError(f"Broken English SUMMARY link: {match.group(1)}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        print(f"ERROR: {error}", file=sys.stderr)
        raise SystemExit(1)
