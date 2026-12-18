#!/usr/bin/env python3
"""Generate fictional support emails for four queues.

All names, amounts and reference numbers are randomly made up. No real people
or customer data are used.

Usage:
    python scripts/generate_emails.py              # 60 emails, seed 42
    python scripts/generate_emails.py --per-queue 20 --seed 7
"""
import argparse
import json
import random
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_PATH = ROOT / "data" / "sample_emails.json"

FIRST = ["Amira", "Daniel", "Priya", "Tomas", "Lena", "Kofi", "Maria", "Jun", "Sara", "Omar",
         "Hannah", "Ravi", "Elena", "Marcus", "Nadia", "Luca", "Aisha", "Peter", "Mei", "Sam"]
LAST = ["Hart", "Okafor", "Nguyen", "Silva", "Brandt", "Khan", "Moreau", "Ivanov", "Walsh",
        "Tanaka", "Costa", "Reyes", "Novak", "Adeyemi", "Fischer"]
PRODUCTS = ["personal loan", "car loan", "home improvement loan", "small business loan"]

# Each template: (subject, body). Slots: {name} {product} {amount} {ref} {date} {months} {n}
TEMPLATES = {
    "loan_application": [
        ("Applying for a {product}",
         "Hello,\n\nI would like to apply for a {product} of about {amount}. Could you tell me what documents I need to send and how long a decision usually takes?\n\nThanks,\n{name}"),
        ("Status of my application {ref}",
         "Hi,\n\nI submitted a loan application ({ref}) on {date} and have not heard anything. Can you tell me where it is in the process?\n\nRegards,\n{name}"),
        ("Documents for loan application",
         "Dear team,\n\nI am attaching my last three payslips and bank statements for my {product} application. Please confirm you have everything you need to proceed.\n\n{name}"),
        ("Can I increase my requested amount?",
         "Hello,\n\nI applied for {amount} last week but I now need a bit more. Is it possible to change the amount before the application is approved?\n\n{name}"),
        ("Eligibility question for {product}",
         "Hi,\n\nI have been self-employed for {months} months. Am I eligible to apply for a {product}, and what income proof would you accept?\n\nBest,\n{name}"),
        ("Interest rate on new loan",
         "Good morning,\n\nBefore I apply for a {product} of {amount}, could you tell me the current interest rate and whether there is an arrangement fee?\n\n{name}"),
    ],
    "repayment": [
        ("Missed payment on loan {ref}",
         "Hello,\n\nI missed this month's instalment on loan {ref} because my salary was delayed. I can pay {amount} on {date}. Please let me know if there is a late fee.\n\n{name}"),
        ("Request to change my payment date",
         "Hi,\n\nMy salary now arrives on the 25th. Can the due date for loan {ref} be moved from the 5th to the 28th?\n\nThanks,\n{name}"),
        ("Early settlement figure",
         "Dear team,\n\nI would like to pay off loan {ref} in full. Please send me the settlement amount as of {date} and any early repayment charges.\n\nRegards,\n{name}"),
        ("Struggling to keep up with repayments",
         "Hello,\n\nI have lost some income and am finding the {amount} monthly payment difficult. Could we discuss a temporary reduction or a payment plan for loan {ref}?\n\n{name}"),
        ("Direct debit failed",
         "Hi,\n\nMy direct debit for loan {ref} bounced on {date}. I have since topped up my account. Can you collect the payment again?\n\n{name}"),
        ("Statement of payments made",
         "Good afternoon,\n\nCould you send a statement showing all repayments I have made on loan {ref} so far and the remaining balance?\n\n{name}"),
    ],
    "complaint": [
        ("Formal complaint - wrong charge",
         "To whom it may concern,\n\nI was charged a late fee of {amount} on {date} even though my payment arrived on time. This is unacceptable. I want the fee refunded and a written explanation.\n\n{name}"),
        ("Terrible service from your call centre",
         "Hello,\n\nI have called {n} times about loan {ref} and each time I was cut off or told someone would ring me back. Nobody did. I am very unhappy and want this escalated.\n\n{name}"),
        ("Complaint about rude staff",
         "Dear Sir or Madam,\n\nThe advisor I spoke to on {date} was dismissive and rude when I asked about my {product}. I expect an apology and a review of how your staff speak to customers.\n\n{name}"),
        ("Application rejected without explanation",
         "Hi,\n\nMy {product} application {ref} was declined and nobody will tell me why. I find this unfair and want to make a formal complaint.\n\n{name}"),
        ("Incorrect data on my credit file",
         "Hello,\n\nYou reported a missed payment to the credit agencies for {date}, but I never missed it. This is damaging my credit score. Please correct it immediately; I am considering taking this further.\n\n{name}"),
        ("Still waiting for my refund",
         "Dear team,\n\nYou promised to refund {amount} within 10 working days. It has now been {n} weeks. This is the second time I am writing and I am extremely frustrated.\n\n{name}"),
    ],
    "general": [
        ("Change of address",
         "Hello,\n\nI have moved house. How do I update my address and phone number on my account?\n\nThanks,\n{name}"),
        ("Opening hours over the holidays",
         "Hi,\n\nAre your branches open between Christmas and New Year? I need to drop off a form.\n\n{name}"),
        ("How do I log in to the online portal?",
         "Dear team,\n\nI cannot find the link to the customer portal and I forgot my username. Could you point me in the right direction?\n\n{name}"),
        ("Do you offer savings accounts?",
         "Good morning,\n\nI am a current customer and wondered whether you also offer savings products, or only loans.\n\n{name}"),
        ("Request for a letter confirming my account",
         "Hello,\n\nMy landlord has asked for a letter confirming I hold an account with you. Can you send one by email?\n\n{name}"),
        ("Feedback on your new website",
         "Hi,\n\nJust a quick note: the new website is easier to use than the old one. Nice work. One question though: where can I find your privacy policy?\n\n{name}"),
    ],
}


def fill(template: str, rng: random.Random) -> str:
    return template.format(
        name=f"{rng.choice(FIRST)} {rng.choice(LAST)}",
        product=rng.choice(PRODUCTS),
        amount=f"${rng.choice([150, 240, 380, 500, 1200, 3500, 8000, 15000, 25000]):,}",
        ref=f"{rng.choice(['LN', 'AP', 'RC'])}-{rng.randint(10000, 99999)}",
        date=(datetime(2026, 1, 1) + timedelta(days=rng.randint(0, 330))).strftime("%d %b %Y"),
        months=rng.choice([8, 14, 18, 30]),
        n=rng.choice([2, 3, 4, 5]),
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate fictional support emails.")
    parser.add_argument("--per-queue", type=int, default=15, help="emails per queue (default 15, total 60)")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    rng = random.Random(args.seed)
    emails = []
    for queue, templates in TEMPLATES.items():
        for k in range(args.per_queue):
            subject_t, body_t = templates[k % len(templates)]
            # use the same slot values in subject and body
            state = rng.getstate()
            subject = fill(subject_t, rng)
            rng.setstate(state)
            body = fill(body_t, rng)
            emails.append({"queue": queue, "subject": subject, "body": body})
    rng.shuffle(emails)

    records = []
    for i, e in enumerate(emails, start=1):
        sender = e["body"].strip().splitlines()[-1].strip()
        records.append({
            "id": f"EM-{i:03d}",
            "from": sender,
            "subject": e["subject"],
            "body": e["body"],
            "expected_queue": e["queue"],  # answer key for checking; NOT sent to the model
        })
    OUT_PATH.parent.mkdir(exist_ok=True)
    OUT_PATH.write_text(json.dumps(records, indent=2), encoding="utf-8")
    print(f"Wrote {len(records)} sample emails to {OUT_PATH.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
