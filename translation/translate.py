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
import urllib.parse
import urllib.request

from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]

SOURCE = ROOT / "src"
TARGET = ROOT / "src-en"

STATE_FILE = ROOT / "translation" / "state.json"
PROMPT_FILE = ROOT / "translation" / "prompts" / "translate.md"
GLOSSARY_FILE = ROOT / "translation" / "glossary.yml"

GEMINI_API_BASE_URL = (
    "https://generativelanguage.googleapis.com/v1beta"
)

DEFAULT_MODEL = "gemini-3.5-flash-lite"

MAX_RETRIES = 5
REQUEST_TIMEOUT = 180

TOKEN_RE = re.compile(r"ZXQPROTECTED\d{6}QXZ")
FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,}).*$")
INLINE_RE = re.compile(r"(`+)(.+?)\1")
HTML_RE = re.compile(r"</?[A-Za-z][^>]*>|<!--.*?-->", re.DOTALL)

LINK_DEST_RE = re.compile(
    r"(!?\[[^\]]*\]\()"
    r"([^\s)]*(?:\([^)]*\)[^\s)]*)?)"
    r"(\))"
)

BARE_URL_RE = re.compile(r"https?://[^\s<>\])}]+")


def digest(value: str) -> str:
    """Calculate SHA-256 hash."""
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def get_api_key() -> str:
    """Read and validate Gemini API key."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()

    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not configured")

    return api_key


def get_model() -> str:
    """
    Read model name.

    An empty GEMINI_MODEL must use the default model.
    """
    model = os.environ.get("GEMINI_MODEL", "").strip() or DEFAULT_MODEL

    if not re.fullmatch(r"[A-Za-z0-9._-]+", model):
        raise RuntimeError(
            f"Invalid GEMINI_MODEL value: {model!r}"
        )

    return model


def read_error_response(error: urllib.error.HTTPError) -> str:
    """Read and format an HTTP error response without exposing secrets."""
    response_body = error.read().decode(
        "utf-8",
        errors="replace",
    )

    try:
        details = json.loads(response_body)
        formatted = json.dumps(
            details,
            ensure_ascii=False,
            indent=2,
        )
    except json.JSONDecodeError:
        formatted = response_body

    return formatted[:8000]


def gemini_api_request(
    path: str,
    api_key: str,
    timeout: int = 30,
) -> dict[str, Any]:
    """Send an authenticated GET request to Gemini API."""
    endpoint = f"{GEMINI_API_BASE_URL}/{path.lstrip('/')}"

    request = urllib.request.Request(
        url=endpoint,
        headers={
            "x-goog-api-key": api_key,
            "Accept": "application/json",
        },
        method="GET",
    )

    try:
        with urllib.request.urlopen(
            request,
            timeout=timeout,
        ) as response:
            return json.loads(
                response.read().decode("utf-8")
            )

    except urllib.error.HTTPError as error:
        details = read_error_response(error)

        raise RuntimeError(
            f"Gemini API diagnostic HTTP {error.code}:\n"
            f"{details}"
        ) from error

    except urllib.error.URLError as error:
        raise RuntimeError(
            f"Gemini API connection failed: {error.reason}"
        ) from error


def diagnose_gemini_model(
    model: str,
    api_key: str,
) -> None:
    """
    Verify model availability and generateContent support.

    Uses the models.list endpoint before starting translation.
    """
    print(f"Checking Gemini API model: {model}", flush=True)

    response = gemini_api_request(
        "models?pageSize=1000",
        api_key,
    )

    models = response.get("models", [])

    available_models = {}

    for item in models:
        name = item.get("name", "").removeprefix("models/")

        if name:
            available_models[name] = item

    model_info = available_models.get(model)

    if model_info is None:
        supported_models = []

        for item in models:
            methods = item.get(
                "supportedGenerationMethods",
                [],
            )

            if "generateContent" in methods:
                supported_models.append(
                    item.get("name", "")
                )

        print(
            "Models supporting generateContent:",
            flush=True,
        )

        for name in supported_models:
            print(f"  - {name}", flush=True)

        raise RuntimeError(
            f"Gemini model {model!r} was not found "
            "in the models.list response."
        )

    methods = model_info.get(
        "supportedGenerationMethods",
        [],
    )

    if "generateContent" not in methods:
        raise RuntimeError(
            f"Gemini model {model!r} does not support "
            f"generateContent. Supported methods: {methods}"
        )

    print(
        f"Gemini model {model!r} is available.",
        flush=True,
    )

    print(
        "Supported methods: " + ", ".join(methods),
        flush=True,
    )


def protect_markdown(
    text: str,
) -> tuple[str, list[str]]:
    """Replace protected Markdown fragments with placeholders."""
    protected: list[str] = []

    def stash(value: str) -> str:
        token = (
            f"ZXQPROTECTED{len(protected) + 1:06d}QXZ"
        )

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

            if (
                match
                and match.group(1)[0] == fence[0]
                and len(match.group(1)) >= len(fence)
            ):
                output.append(stash("".join(block)))

                fence = None
                block = []

        else:
            output.append(line)

    if block:
        output.append(stash("".join(block)))

    value = "".join(output)

    # Protect inline code first.
    value = INLINE_RE.sub(
        lambda match: stash(match.group(0)),
        value,
    )

    # Protect HTML tags and comments.
    value = HTML_RE.sub(
        lambda match: stash(match.group(0)),
        value,
    )

    # Protect Markdown link destinations.
    value = LINK_DEST_RE.sub(
        lambda match: (
            match.group(1)
            + stash(match.group(2))
            + match.group(3)
        ),
        value,
    )

    # Protect bare URLs.
    value = BARE_URL_RE.sub(
        lambda match: stash(match.group(0)),
        value,
    )

    return value, protected


def restore_markdown(
    text: str,
    protected: list[str],
) -> str:
    """Restore protected fragments and validate placeholders."""
    expected = {
        f"ZXQPROTECTED{i:06d}QXZ": value
        for i, value in enumerate(protected, 1)
    }

    found = TOKEN_RE.findall(text)

    if (
        len(found) != len(expected)
        or set(found) != set(expected)
        or any(found.count(key) != 1 for key in expected)
    ):
        raise ValueError(
            "Translation changed, removed, duplicated, "
            "or introduced protected placeholders"
        )

    for token, value in expected.items():
        text = text.replace(token, value)

    if TOKEN_RE.search(text):
        raise ValueError(
            "Unrestored protected placeholder remains"
        )

    return text


def structural_signature(text: str) -> tuple:
    """Extract Markdown structure without depending on prose line wrapping."""
    fences = []
    headings = []
    table_rows = []

    in_fence = False
    fence_char = ""
    fence_length = 0

    for line in text.splitlines():
        match = FENCE_RE.match(line)

        if not in_fence and match:
            in_fence = True
            fence_char = match.group(1)[0]
            fence_length = len(match.group(1))

            fences.append((fence_char, fence_length))
            continue

        if in_fence:
            if (
                match
                and match.group(1)[0] == fence_char
                and len(match.group(1)) >= fence_length
            ):
                in_fence = False

            continue

        heading_match = re.match(r"^ {0,3}(#{1,6})\s", line)

        if heading_match:
            headings.append(len(heading_match.group(1)))

        # Track only actual pipe-containing rows.
        # Ordinary prose line wrapping must not affect the signature.
        if "|" in line:
            table_rows.append(line.count("|"))

    inline = tuple(INLINE_RE.findall(text))
    html = tuple(HTML_RE.findall(text))

    links = tuple(
        match.group(2)
        for match in LINK_DEST_RE.finditer(text)
    )

    return (
        tuple(fences),
        inline,
        html,
        links,
        tuple(headings),
        tuple(table_rows),
    )


def request_translation(
    text: str,
    prompt: str,
    glossary: str,
    model: str,
    api_key: str,
) -> str:
    """Translate one Markdown document using Gemini."""
    encoded_model = urllib.parse.quote(
        model,
        safe="",
    )

    endpoint = (
        f"{GEMINI_API_BASE_URL}/models/"
        f"{encoded_model}:generateContent"
    )

    body = {
        "system_instruction": {
            "parts": [
                {
                    "text": (
                        prompt
                        + "\n\nGlossary:\n"
                        + glossary
                    )
                }
            ]
        },
        "contents": [
            {
                "role": "user",
                "parts": [
                    {
                        "text": text,
                    }
                ],
            }
        ],
        "generationConfig": {
            "temperature": 0.15,
            "maxOutputTokens": 16384,
        },
    }

    payload = json.dumps(
        body,
        ensure_ascii=False,
    ).encode("utf-8")

    for attempt in range(MAX_RETRIES):
        request = urllib.request.Request(
            endpoint,
            data=payload,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
                "x-goog-api-key": api_key,
            },
            method="POST",
        )

        try:
            with urllib.request.urlopen(
                request,
                timeout=REQUEST_TIMEOUT,
            ) as response:
                data = json.loads(
                    response.read().decode("utf-8")
                )

            candidates = data.get("candidates", [])

            if not candidates:
                raise RuntimeError(
                    "Gemini returned no translation candidates: "
                    + json.dumps(
                        data,
                        ensure_ascii=False,
                    )[:4000]
                )

            parts = (
                candidates[0]
                .get("content", {})
                .get("parts", [])
            )

            result = "".join(
                part.get("text", "")
                for part in parts
            )

            if not result.strip():
                raise RuntimeError(
                    "Gemini returned an empty translation"
                )

            return result.strip() + "\n"

        except urllib.error.HTTPError as error:
            details = read_error_response(error)

            retryable = error.code in (
                408,
                429,
                500,
                502,
                503,
                504,
            )

            if not retryable or attempt == MAX_RETRIES - 1:
                raise RuntimeError(
                    f"Gemini API HTTP {error.code}:\n"
                    f"{details}"
                ) from error

            print(
                f"Gemini API HTTP {error.code}. "
                f"Retry {attempt + 1}/{MAX_RETRIES - 1}.",
                flush=True,
            )

        except (
            urllib.error.URLError,
            TimeoutError,
        ) as error:
            if attempt == MAX_RETRIES - 1:
                raise RuntimeError(
                    f"Gemini API connection failed: {error}"
                ) from error

            print(
                f"Gemini connection error. "
                f"Retry {attempt + 1}/{MAX_RETRIES - 1}.",
                flush=True,
            )

        delay = min(
            60,
            2 ** attempt * 2,
        ) + random.random()

        time.sleep(delay)

    raise RuntimeError(
        "Translation retries exhausted"
    )


def load_state() -> dict[str, Any]:
    """Load incremental translation state."""
    try:
        return json.loads(
            STATE_FILE.read_text(encoding="utf-8")
        )

    except FileNotFoundError:
        return {}


def save_state(
    state: dict[str, Any],
) -> None:
    """Atomically save incremental translation state."""
    STATE_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    temporary = STATE_FILE.with_suffix(".json.tmp")

    temporary.write_text(
        json.dumps(
            state,
            ensure_ascii=False,
            indent=2,
        ) + "\n",
        encoding="utf-8",
    )

    temporary.replace(STATE_FILE)


def validate_book_paths(
    target: Path,
) -> None:
    """Validate all internal Markdown links in English SUMMARY."""
    summary = target / "SUMMARY.md"

    if not summary.exists():
        raise RuntimeError(
            "English SUMMARY.md was not generated"
        )

    content = summary.read_text(encoding="utf-8")

    for match in re.finditer(
        r"\]\(([^)#]+\.md)(?:#[^)]*)?\)",
        content,
    ):
        target_path = (
            target / match.group(1)
        ).resolve()

        if (
            not target_path.is_relative_to(target.resolve())
            or not target_path.is_file()
        ):
            raise RuntimeError(
                f"Broken English SUMMARY link: {match.group(1)}"
            )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Translate Russian Markdown book into English."
    )

    parser.add_argument(
        "--source",
        type=Path,
        default=SOURCE,
    )

    parser.add_argument(
        "--target",
        type=Path,
        default=TARGET,
    )

    args = parser.parse_args()

    try:
        api_key = get_api_key()
        model = get_model()

    except RuntimeError as error:
        parser.error(str(error))

    # Verify API access and model availability before translation.
    diagnose_gemini_model(
        model=model,
        api_key=api_key,
    )

    prompt = PROMPT_FILE.read_text(
        encoding="utf-8"
    )

    glossary = GLOSSARY_FILE.read_text(
        encoding="utf-8"
    )

    prompt_hash = digest(prompt)
    glossary_hash = digest(glossary)

    state = load_state()

    files = sorted(
        args.source.rglob("*.md")
    )

    current: set[str] = set()

    min_interval = float(
        os.environ.get(
            "TRANSLATION_MIN_INTERVAL",
            "12",
        )
    )

    last_request = 0.0

    for source in files:
        relative = source.relative_to(
            args.source
        ).as_posix()

        current.add(relative)

        destination = args.target / relative

        source_text = source.read_text(
            encoding="utf-8"
        )

        source_hash = digest(source_text)

        entry = state.get(relative, {})

        expected_entry = {
            "source": source_hash,
            "prompt": prompt_hash,
            "glossary": glossary_hash,
            "model": model,
        }

        if (
            destination.exists()
            and entry == expected_entry
        ):
            print(
                f"SKIP {relative}",
                flush=True,
            )

            continue

        protected_text, protected = protect_markdown(
            source_text
        )

        delay = min_interval - (
            time.monotonic() - last_request
        )

        if delay > 0:
            time.sleep(delay)

        translated = request_translation(
            text=protected_text,
            prompt=prompt,
            glossary=glossary,
            model=model,
            api_key=api_key,
        )

        last_request = time.monotonic()

        restored = restore_markdown(
            translated,
            protected,
        )

        source_signature = structural_signature(source_text)
        translated_signature = structural_signature(restored)

        if source_signature != translated_signature:
            labels = (
                "fenced code blocks",
                "inline code",
                "HTML elements",
                "link destinations",
                "heading levels",
                "table rows",
            )

            differences = [
                label
                for label, source_part, translated_part
                in zip(labels, source_signature, translated_signature)
                if source_part != translated_part
            ]

            raise RuntimeError(
                f"Markdown structure validation failed: {relative}. "
                f"Differences: {', '.join(differences)}"
            )

        destination.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        temporary = destination.with_suffix(
            destination.suffix + ".tmp"
        )

        temporary.write_text(
            restored,
            encoding="utf-8",
        )

        temporary.replace(destination)

        state[relative] = expected_entry

        save_state(state)

        print(
            f"TRANSLATED {relative}",
            flush=True,
        )

    # Remove outputs and state entries for deleted source files.
    stale_state_entries = set(state) - current

    for stale in stale_state_entries:
        state.pop(stale, None)

        stale_target = args.target / stale

        stale_target.unlink(missing_ok=True)

    save_state(state)

    validate_book_paths(args.target)

    print(
        f"Translation completed. Processed {len(files)} source files.",
        flush=True,
    )

    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())

    except Exception as error:
        print(
            f"ERROR: {error}",
            file=sys.stderr,
            flush=True,
        )

        raise SystemExit(1)
