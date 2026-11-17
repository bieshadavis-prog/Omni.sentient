"""Bounded educational tools. No delivery, money movement, or lab controls."""
import math
import random
import re
from collections import Counter


def messenger_draft(recipient_psid: str, text: str) -> dict:
    recipient_psid, text = recipient_psid.strip(), text.strip()
    if not re.fullmatch(r"[0-9]{1,64}", recipient_psid):
        raise ValueError("Use a Facebook Page-scoped recipient ID, not a phone number or display name.")
    if not text or len(text) > 2000:
        raise ValueError("A message must contain between 1 and 2000 characters.")
    return {
        "status": "draft_only", "sent": False,
        "provider": "facebook_messenger",
        "payload": {"recipient": {"id": recipient_psid}, "message": {"text": text}, "messaging_type": "RESPONSE"},
        "delivery_blocker": "Connect a Facebook Page, verify recipient eligibility, and implement authenticated send confirmation first.",
    }


def game_economy(starting_balance: float, income: float, cost: float,
                 volatility: float, turns: int, trials: int, seed: int) -> dict:
    values = (starting_balance, income, cost, volatility)
    if not all(math.isfinite(x) and 0 <= x <= 1000000 for x in values):
        raise ValueError("Resource amounts must be finite numbers between 0 and 1000000.")
    if not 1 <= turns <= 200 or not 1 <= trials <= 1000:
        raise ValueError("Use 1–200 turns and 1–1000 trials.")
    rng = random.Random(seed)
    balances, depleted = [], 0
    for _ in range(trials):
        balance, hit_zero = starting_balance, starting_balance <= 0
        for _ in range(turns):
            # A toy game economy: random income per turn, fixed expense.
            balance = max(0, balance + max(0, income + rng.uniform(-volatility, volatility)) - cost)
            hit_zero = hit_zero or balance == 0
        balances.append(balance)
        depleted += int(hit_zero)
    return {
        "kind": "toy_game_economy", "advisory_only": True,
        "mean_final_resources": round(sum(balances) / trials, 2),
        "min_final_resources": round(min(balances), 2),
        "max_final_resources": round(max(balances), 2),
        "depletion_percent": round(100 * depleted / trials, 2),
        "turns": turns, "trials": trials, "seed": seed,
        "assumptions": "Independent uniform income variation, fixed cost each turn, resources floored at zero; reaching zero does not stop a trial. Not a real-world financial prediction.",
    }


def dna_learning(sequence: str) -> dict:
    sequence = "".join(sequence.upper().split())
    if not sequence or len(sequence) > 2000 or set(sequence) - set("ACGT"):
        raise ValueError("Use 1–2000 A, C, G, or T letters for this educational exercise.")
    counts = Counter(sequence)
    return {
        "kind": "educational_sequence_composition", "length": len(sequence),
        "base_counts": {base: counts[base] for base in "ACGT"},
        "gc_percent": round(100 * (counts["G"] + counts["C"]) / len(sequence), 2),
        "scope": "Composition only. This does not synthesize DNA, predict function, validate safety, or provide a laboratory protocol.",
    }
