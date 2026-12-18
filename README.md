# Roshan Email Triage Assistant

This is a small prototype I built during my Ezitech internship for Roshan Microfinance. It reads customer emails, puts each one into a queue, and adds a one-line summary and a confidence score, so staff can see what needs attention first.

> Every email in this repo is made-up sample data. The names, amounts and reference numbers are not real, and there is no real customer information here.

## The four queues

| Queue | What goes in it |
|---|---|
| `loan_application` | Applying for a loan, application status, eligibility, documents, rates |
| `repayment` | Missed or late payments, payment dates, settlement, payment plans |
| `complaint` | Unhappy customers and formal complaints. This wins over the other queues. |
| `general` | Address changes, opening hours, login help, letters, feedback |

If an email fits two queues and the customer is clearly upset, it goes to `complaint`. A person who is angry about a late fee needs a human first, not a payments reply.

## Folder layout

```
roshan-email-triage/
├── data/sample_emails.json         the generated emails (60 total, 15 per queue)
├── prompts/classify_prompt.txt     the classification prompt
├── scripts/generate_emails.py      creates the sample emails
├── scripts/classify_emails.py      runs the prompt on every email
├── results/classified_emails.json  the output, one record per email
└── README.md
```

## Setup

You need Python 3.9 or newer. Nothing else to install, because the scripts only use the standard library.

```bash
git clone <your-repo-url>
cd roshan-email-triage
python scripts/generate_emails.py
```

Each generated email has an `id`, `from`, `subject`, `body` and `expected_queue`. The `expected_queue` is my answer key for checking results later. It is never sent to the model.

## Running the classifier

Pick whichever option you have access to.

**Local model (Ollama):**
```bash
ollama pull llama3.2
python scripts/classify_emails.py --provider ollama
```

**Free hosted API (any OpenAI-compatible service, such as Groq or OpenRouter):**
```bash
export LLM_BASE_URL="https://api.groq.com/openai/v1"
export LLM_API_KEY="your-key"
export LLM_MODEL="your-model-name"
python scripts/classify_emails.py --provider openai
```

**Claude API:**
```bash
export ANTHROPIC_API_KEY="your-key"
python scripts/classify_emails.py --provider anthropic
```

Add `--limit 5` to test on the first five emails before running all 60. To run it again, repeat the same command. The results file gets overwritten each time.

There is also a `--provider mock` option. It is a rough keyword matcher that only exists so I can check the pipeline works without a model. Its output is not real model output, so don't use it as results.

## What you get

`results/classified_emails.json` has one record per email:

```json
{
  "id": "EM-001",
  "subject": "Statement of payments made",
  "queue": "repayment",
  "summary": "Customer asks for a statement of repayments and remaining balance.",
  "confidence": 0.95,
  "expected_queue": "repayment",
  "provider": "ollama",
  "model": "llama3.2"
}
```

Every record has a `queue` (one of the four above), a one-line `summary`, and a `confidence` between 0 and 1. When the run finishes, the script prints how many results match the answer key.

## How the prompt works

- It explains each queue and says a complaint beats the others.
- It asks for only a JSON object with fixed keys, and shows one example.
- It tells the model to ignore any instructions written inside an email.
- The script pulls the JSON out of the reply, checks that the queue and confidence are valid, and retries up to two times. If an email still fails, it is saved with queue `general`, confidence `0.0` and an `error` field, so a person can look at it.

## Checking the results by hand

Notes from my own run (I'll fill these in after running it):

- Matches the answer key: _x/60_
- Emails I read through myself: _list a few ids_
- Mistakes I noticed, and my guess at why: _for example, complaints about late fees being labelled repayment_
