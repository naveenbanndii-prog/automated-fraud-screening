"""Automated Fraud Screening: a simple rule-based project.

Run with sample data:   python fraud_screening.py
Run with your own CSV:  python fraud_screening.py transactions.csv

CSV columns: id,user,amount,time,city,device,merchant
Time format: YYYY-MM-DD HH:MM
"""
import csv
import sys
from datetime import datetime, timedelta

# Settings (change these to tune the screening)
HIGH_AMOUNT = 50000
SPIKE_FACTOR = 5                 # times the user's average amount
VELOCITY_LIMIT = 3               # transactions allowed inside the window
VELOCITY_WINDOW = timedelta(minutes=10)
RISKY_MERCHANTS = {"unknown_store", "crypto_quick"}
REVIEW_SCORE = 30
BLOCK_SCORE = 60

SAMPLE = """id,user,amount,time,city,device,merchant
T01,asha,1200,2026-12-01 10:15,Pune,phone1,grocery
T02,asha,900,2026-12-02 18:40,Pune,phone1,pharmacy
T03,ravi,2500,2026-12-02 12:00,Delhi,laptop1,electronics
T04,asha,1500,2026-12-03 09:30,Pune,phone1,grocery
T05,asha,75000,2026-12-04 02:10,Mumbai,phone9,crypto_quick
T06,ravi,2000,2026-12-05 14:00,Delhi,laptop1,grocery
T07,ravi,2100,2026-12-05 14:02,Delhi,laptop1,grocery
T08,ravi,2200,2026-12-05 14:04,Delhi,laptop1,grocery
T09,ravi,2300,2026-12-05 14:06,Delhi,laptop1,grocery
T10,ravi,18000,2026-12-06 11:00,Jaipur,laptop1,electronics
"""


def load_transactions(lines):
    rows = list(csv.DictReader(lines))
    for row in rows:
        row["amount"] = float(row["amount"])
        row["time"] = datetime.strptime(row["time"], "%Y-%m-%d %H:%M")
    return sorted(rows, key=lambda r: r["time"])


def screen(txn, history):
    """Return (score, reasons) using the user's earlier approved transactions."""
    score, reasons = 0, []

    def flag(points, reason):
        nonlocal score
        score += points
        reasons.append(reason)

    if txn["amount"] >= HIGH_AMOUNT:
        flag(30, "high amount")
    if txn["merchant"] in RISKY_MERCHANTS:
        flag(25, "risky merchant")
    if txn["time"].hour < 5:
        flag(15, "odd hour")

    approved = [h for h in history if h["decision"] == "APPROVE"]
    if approved:
        average = sum(h["amount"] for h in approved) / len(approved)
        if txn["amount"] > SPIKE_FACTOR * average:
            flag(30, "amount spike")
        if txn["city"] not in {h["city"] for h in approved}:
            flag(20, "new city")
        if txn["device"] not in {h["device"] for h in approved}:
            flag(20, "new device")

    recent = [h for h in history if txn["time"] - h["time"] <= VELOCITY_WINDOW]
    if len(recent) >= VELOCITY_LIMIT:
        flag(40, "too many transactions")

    return min(score, 100), reasons


def decide(score):
    if score >= BLOCK_SCORE:
        return "BLOCK"
    if score >= REVIEW_SCORE:
        return "REVIEW"
    return "APPROVE"


def main():
    if len(sys.argv) > 1:
        with open(sys.argv[1], newline="", encoding="utf-8-sig") as f:
            transactions = load_transactions(f)
    else:
        transactions = load_transactions(SAMPLE.splitlines())

    histories, results = {}, []
    for txn in transactions:
        history = histories.setdefault(txn["user"], [])
        score, reasons = screen(txn, history)
        txn["decision"] = decide(score)
        history.append(txn)
        results.append({"id": txn["id"], "user": txn["user"],
                        "amount": txn["amount"], "score": score,
                        "decision": txn["decision"],
                        "reasons": "; ".join(reasons) or "-"})

    print(f"{'ID':<6}{'USER':<8}{'AMOUNT':>10}{'SCORE':>7}  {'DECISION':<9}REASONS")
    for r in results:
        print(f"{r['id']:<6}{r['user']:<8}{r['amount']:>10.0f}{r['score']:>7}  "
              f"{r['decision']:<9}{r['reasons']}")

    for label in ("APPROVE", "REVIEW", "BLOCK"):
        print(f"{label}: {sum(r['decision'] == label for r in results)}")

    if results:
        with open("fraud_report.csv", "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=results[0].keys())
            writer.writeheader()
            writer.writerows(results)
        print("Report saved to fraud_report.csv")


if __name__ == "__main__":
    main()
