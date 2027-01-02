# English edition automation

The Russian edition in `src/` remains the source of truth. The workflow translates changed Markdown files into the matching paths under `src-en/` using the Gemini API, then opens or updates a pull request. Translations are never committed directly to `main` by the workflow.

## Setup

1. Create a Gemini API key in Google AI Studio.
2. Add it to the GitHub repository as the Actions secret `GEMINI_API_KEY`.
3. In repository Settings → Actions → General, allow GitHub Actions to create and approve pull requests.
4. Run **Translate English edition** manually, or push a change to `src/**/*.md` / `translation/**`.

The default model is `gemini-3.5-flash-lite`; override it with the repository Actions variable `GEMINI_MODEL`. Model availability and free-tier quotas depend on the Google project and can change. A quota-limited run can be rerun; completed files are cached and skipped when source, prompt, glossary, and model hashes match.

## Safety and review

The translator protects fenced and inline code, HTML tags, Markdown link destinations, and bare URLs with placeholders. It validates placeholders and structural signatures before writing each file. The workflow creates a pull request for human review. It does not deploy an unreviewed translation.

Google's free tier is not a guaranteed service level. Review the current terms and data-use settings before sending unpublished or confidential material to a third-party API. No paid fallback is configured.

## Local run

```bash
python3 translation/translate.py
```

Set `GEMINI_API_KEY` in the environment first. Optional variables: `GEMINI_MODEL` and `TRANSLATION_MIN_INTERVAL` (seconds, default `12`).
