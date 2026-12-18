#!/usr/bin/env python3
"""Run every sample email through the classification prompt and save results.

Providers (choose with --provider):
  ollama     local model via Ollama            (default model: llama3.2)
  openai     any OpenAI-compatible API         (Groq, OpenRouter, Gemini, ...)
  anthropic  Claude API
  mock       offline keyword baseline, ONLY for testing the pipeline (not an LLM)

Environment variables:
  openai:    LLM_BASE_URL (e.g. https://api.groq.com/openai/v1), LLM_API_KEY, LLM_MODEL
  anthropic: ANTHROPIC_API_KEY, optional ANTHROPIC_MODEL
  ollama:    optional OLLAMA_MODEL, OLLAMA_URL

Examples:
  python scripts/classify_emails.py --provider ollama
  python scripts/classify_emails.py --provider openai --limit 5
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EMAILS_PATH = ROOT / "data" / "sample_emails.json"
PROMPT_PATH = ROOT / "prompts" / "classify_prompt.txt"
RESULTS_PATH = ROOT / "results" / "classified_emails.json"

QUEUES = ["loan_application", "repayment", "complaint", "general"]


def post_json(url: str, payload: dict, headers: dict) -> dict:
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", **headers})
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read().decode("utf-8"))


def call_ollama(prompt: str):
    model = os.environ.get("OLLAMA_MODEL", "llama3.2")
    url = os.environ.get("OLLAMA_URL", "http://localhost:11434") + "/api/chat"
    out = post_json(url, {
        "model": model, "stream": False, "format": "json",
        "options": {"temperature": 0},
        "messages": [{"role": "user", "content": prompt}],
    }, {})
    return out["message"]["content"], model


def call_openai(prompt: str):
    base = os.environ["LLM_BASE_URL"].rstrip("/")
    model = os.environ["LLM_MODEL"]
    out = post_json(base + "/chat/completions", {
        "model": model, "temperature": 0,
        "messages": [{"role": "user", "content": prompt}],
    }, {"Authorization": "Bearer " + os.environ["LLM_API_KEY"]})
    return out["choices"][0]["message"]["content"], model


def call_anthropic(prompt: str):
    model = os.environ.get("ANTHROPIC_MODEL", "claude-haiku-5-5")
    out = post_json("https://api.anthropic.com/v1/messages", {
        "model": model, "max_tokens": 300, "temperature": 0,
        "messages": [{"role": "user", "content": prompt}],
    }, {"x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01"})
    return out["content"][0]["text"], model


KEYWORDS = {
    "complaint": ["complaint", "unacceptable", "rude", "unhappy", "frustrated", "unfair", "terrible", "refund"],
    "repayment": ["missed", "instalment", "settlement", "payment date", "direct debit", "repayment", "pay off", "payments"],
    "loan_application": ["apply", "application", "eligib", "interest rate", "documents"],
}


def call_mock(prompt: str):
    text = prompt.split("Email subject:", 1)[-1].lower()
    for queue, words in KEYWORDS.items():
        if any(w in text for w in words):
            return json.dumps({"queue": queue, "summary": "Keyword baseline (mock), not an LLM.", "confidence": 0.5}), "keyword-mock"
    return json.dumps({"queue": "general", "summary": "Keyword baseline (mock), not an LLM.", "confidence": 0.5}), "keyword-mock"


PROVIDERS = {"ollama": call_ollama, "openai": call_openai, "anthropic": call_anthropic, "mock": call_mock}


def parse_output(text: str) -> dict:
    """Pull the JSON object out of the reply and check it has the fixed shape."""
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        raise ValueError("no JSON object in reply")
    data = json.loads(match.group(0))
    queue = str(data["queue"]).strip().lower()
    if queue not in QUEUES:
        raise ValueError(f"unknown queue {queue!r}")
    confidence = float(data["confidence"])
    if not 0 <= confidence <= 1:
        raise ValueError(f"confidence out of range: {confidence}")
    summary = str(data["summary"]).strip()
    if not summary:
        raise ValueError("empty summary")
    return {"queue": queue, "summary": summary, "confidence": round(confidence, 2)}


def classify(email: dict, template: str, call, retries: int = 2):
    # use replace (not format) so braces in email text cannot break the prompt
    prompt = template.replace("{subject}", email["subject"]).replace("{body}", email["body"])
    last_error = ""
    for attempt in range(retries + 1):
        try:
            raw, model = call(prompt)
            return parse_output(raw), model, None
        except Exception as exc:  # network error, bad JSON, bad values
            last_error = f"{type(exc).__name__}: {exc}"
            time.sleep(1)
    return {"queue": "general", "summary": "Could not classify; needs manual review.", "confidence": 0.0}, None, last_error


def main() -> None:
    parser = argparse.ArgumentParser(description="Classify sample emails into queues.")
    parser.add_argument("--provider", choices=PROVIDERS, required=True)
    parser.add_argument("--limit", type=int, help="only classify the first N emails")
    args = parser.parse_args()

    emails = json.loads(EMAILS_PATH.read_text(encoding="utf-8"))
    if args.limit:
        emails = emails[: args.limit]
    template = PROMPT_PATH.read_text(encoding="utf-8")
    call = PROVIDERS[args.provider]

    results, correct, errors = [], 0, 0
    for i, email in enumerate(emails, start=1):
        result, model, error = classify(email, template, call)
        record = {
            "id": email["id"],
            "subject": email["subject"],
            **result,
            "expected_queue": email["expected_queue"],
            "provider": args.provider,
            "model": model,
        }
        if error:
            record["error"] = error
            errors += 1
        correct += record["queue"] == record["expected_queue"]
        results.append(record)
        print(f"[{i}/{len(emails)}] {email['id']} -> {record['queue']} ({record['confidence']})")

    RESULTS_PATH.parent.mkdir(exist_ok=True)
    RESULTS_PATH.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {len(results)} results to {RESULTS_PATH.relative_to(ROOT)}")
    print(f"Matches answer key: {correct}/{len(results)}   Failed calls: {errors}")
    if errors:
        sys.exit("Some emails failed. Check the 'error' field in the results file.")


if __name__ == "__main__":
    main()
