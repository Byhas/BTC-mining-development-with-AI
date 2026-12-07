"""Offline held-out nonce-ranking experiment; no network or mining pool.

Run: python nonce_experiment.py --trials 100 --budget 256
Tests: python -m unittest nonce_experiment
The model is a smoothed categorical estimator trained on synthetic headers.
Each held-out header gets equal unique hash budgets for model and random.
"""
import argparse
import hashlib
import math
import random
import statistics
import time
import unittest

from header_bench import prepared

DOMAIN = 65536
BINS = 16
WIDTH = DOMAIN // BINS

def prefix(seed, index):
    return hashlib.shake_256(f"{seed}:{index}".encode()).digest(76)

def hit(digest):
    # Toy target, interpreted in Bitcoin's little-endian convention.
    return int.from_bytes(digest, "little") < 2**248

def train(seed, headers, budget):
    rng = random.Random(seed)
    successes = [1] * BINS
    counts = [2] * BINS
    for i in range(headers):
        digest = prepared(prefix(seed, i))
        for n in rng.sample(range(DOMAIN), budget):
            b = n // WIDTH
            counts[b] += 1
            successes[b] += hit(digest(n))
    return [s / c for s, c in zip(successes, counts)]

def ranked_sample(scores, budget, rng):
    # Rank bins, randomize within bins, never repeat a nonce.
    order = sorted(range(BINS), key=lambda b: (-scores[b], rng.random()))
    result = []
    for b in order:
        k = min(WIDTH, budget - len(result))
        result.extend(rng.sample(range(b * WIDTH, (b + 1) * WIDTH), k))
        if len(result) == budget:
            break
    return result

def experiment(seed, trials, budget):
    scores = train(seed, trials, budget)
    rng = random.Random(seed + 1)
    pairs = []
    start = time.perf_counter()
    for i in range(trials):
        digest = prepared(prefix(seed, trials + i))
        model = ranked_sample(scores, budget, rng)
        control = rng.sample(range(DOMAIN), budget)
        pairs.append((sum(hit(digest(n)) for n in model),
                      sum(hit(digest(n)) for n in control)))
    elapsed = time.perf_counter() - start
    differences = [a-b for a,b in pairs]
    mean = statistics.mean(differences)
    se = statistics.stdev(differences) / math.sqrt(trials)
    # Approximate paired normal interval; descriptive, not proof.
    return dict(model_hits=sum(a for a,b in pairs),
                random_hits=sum(b for a,b in pairs),
                hashes_per_arm=trials*budget,
                paired_difference_per_header=mean,
                approximate_95_interval=[mean-1.96*se, mean+1.96*se],
                evaluation_seconds=elapsed)

class Tests(unittest.TestCase):
    def test_unique(self):
        for budget in (1, 4097, DOMAIN):
            sample = ranked_sample(list(range(BINS)), budget, random.Random(1))
            self.assertEqual(len(set(sample)), budget)
            self.assertTrue(all(0 <= n < DOMAIN for n in sample))
    def test_target(self):
        self.assertTrue(hit(bytes(32)))
        self.assertFalse(hit(bytes([255])*32))
    def test_split(self):
        self.assertNotEqual(prefix(1, 0), prefix(1, 10))
    def test_budget(self):
        result = experiment(7, 4, 32)
        self.assertEqual(result["hashes_per_arm"], 128)
        self.assertTrue(0 <= result["model_hits"] <= 128)

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--trials", type=int, default=100)
    p.add_argument("--budget", type=int, default=256)
    args = p.parse_args()
    if args.trials < 2 or not 1 <= args.budget <= DOMAIN:
        p.error("require trials >= 2 and budget in 1..65536")
    print(experiment(args.seed, args.trials, args.budget))
