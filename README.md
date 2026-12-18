# Roshan's Email Triage Tool

A small prototype that reads customer support emails for a lending company and sorts
each one into a queue, with a one-line summary and a confidence score.

> **All emails in this repository are generated sample data.** Names, amounts and
> reference numbers are made up. There are no real people and no real customer data.

## The four queues

| Queue | What goes in it |
|---|---|
| `loan_application` | Applying, application status, eligibility, documents, rates |
| `repayment` | Missed or late payments, payment dates, settlement, payment plans |
| `complaint` | Dissatisfaction or formal grievances (wins over the other queues) |
| `general` | Address changes, opening hours, login help, letters, feedback |

## Folder layout

```
roshan-email-triage/
├── data/sample_emails.json        generated emails (60: 15 per queue)
├── prompts/classify_prompt.txt    the classification prompt
├── scripts/generate_emails.py     creates the sample emails
├── scripts/classify_emails.py     runs the prompt over every email
├── results/classified_emails.json output: one record per email
└── README.md
```

## Setup

Python 3.9+ only. No packages to install (standard library only).

```bash
git clone <your-repo-url>
cd roshan-email-triage
python scripts/generate_emails.py
```

Each email has `id`, `from`, `subject`, `body` and `expected_queue`. The
`expected_queue` is an answer key for checking results and is **never sent to the model**.

## Run the classifier

Pick one option.

**Local model (Ollama):**
```bash
ollama pull llama3.2
python scripts/classify_emails.py --provider ollama
```

**Free hosted API (any OpenAI-compatible service, e.g. Groq, OpenRouter):**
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

Add `--limit 5` to try the first five emails before running all 60.
To run it again, just repeat the command; the results file is overwritten.

`--provider mock` is a crude keyword baseline used only to test that the pipeline works
without a model. Do not submit its output as real results.

## Output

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

Every record has a `queue` from the four above, a one-line `summary` and a
`confidence` between 0 and 1. The script prints how many results match the answer key.

## How the prompt works

- It defines each queue and says that a complaint beats the other queues.
- It demands **only** a JSON object with fixed keys and gives an example.
- It tells the model to ignore instructions hidden inside an email.
- The script extracts the JSON, checks the queue and confidence values, and retries up to
  twice. If an email still fails, it is saved with `confidence: 0.0`, queue `general`
  and an `error` field, so a person can review it.

## Checking outputs by eye

Notes from my run (fill in after running):

- Matches answer key: _x/60_
- Emails I read through manually: _list a few ids_
- Mistakes I noticed and why: _e.g. complaints about late fees labelled repayment_
