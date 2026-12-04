"""Explore whether high-scoring nonce ranges generalize to unseen headers."""

import argparse
import math
import random

from miner import GENESIS_HEADER, NONCE_SPACE, header_target, sha256d


SELECTED_COUNT = 8
TRAIN_HEADERS = 12
HOLDOUT_HEADERS = 16
EXPERIMENT_BITS = 0x20010000


def new_header(rng):
    """Keep the Bitcoin header layout and vary the Merkle root independently."""
    return (
        GENESIS_HEADER[:36] + rng.randbytes(32) + GENESIS_HEADER[68:72]
        + EXPERIMENT_BITS.to_bytes(4, "little") + bytes(4)
    )


def count_hits(header, range_index, range_size, samples, rng):
    prefix = header[:76]
    target = header_target(header)
    base = range_index * range_size
    hits = 0
    for offset in rng.sample(range(range_size), samples):
        digest = sha256d(prefix + (base + offset).to_bytes(4, "little"))
        hits += int.from_bytes(digest, "little") <= target
    return hits


def run(seed, range_count, samples):
    range_size = NONCE_SPACE // range_count
    training = random.Random(seed)
    training_hits = [0] * range_count
    for _ in range(TRAIN_HEADERS):
        header = new_header(training)
        for index in range(range_count):
            training_hits[index] += count_hits(header, index, range_size, samples, training)

    selected = sorted(range(range_count), key=lambda index: (-training_hits[index], index))
    selected = selected[:SELECTED_COUNT]
    control_pool = [index for index in range(range_count) if index not in selected]

    # Generate fresh headers and give each arm the same number of unique attempts.
    holdout = random.Random(seed + 1)
    selected_hits = control_hits = 0
    for _ in range(HOLDOUT_HEADERS):
        header = new_header(holdout)
        controls = holdout.sample(control_pool, SELECTED_COUNT)
        selected_hits += sum(count_hits(header, index, range_size, samples, holdout)
                             for index in selected)
        control_hits += sum(count_hits(header, index, range_size, samples, holdout)
                            for index in controls)

    attempts = HOLDOUT_HEADERS * SELECTED_COUNT * samples
    training_rate = sum(training_hits) / (TRAIN_HEADERS * range_count * samples)
    selected_rate = sum(training_hits[index] for index in selected) / (
        TRAIN_HEADERS * SELECTED_COUNT * samples
    )
    print(f"Seed: {seed}; ranges: {range_count}; samples per range: {samples}; "
          f"selected range indices: {selected}")
    print(f"Training: selected {selected_rate:.4%}, all ranges {training_rate:.4%}")
    print(f"Holdout selected: {selected_hits:,}/{attempts:,} ({selected_hits / attempts:.4%})")
    print(f"Holdout random controls: {control_hits:,}/{attempts:,} ({control_hits / attempts:.4%})")
    if selected_hits and control_hits:
        ratio = selected_hits / control_hits
        margin = 1.96 * math.sqrt(1 / selected_hits + 1 / control_hits - 2 / attempts)
        print(f"Rate ratio: {ratio:.3f}; approximate 95% CI "
              f"[{ratio * math.exp(-margin):.3f}, {ratio * math.exp(margin):.3f}]")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=20261204)
    parser.add_argument("--ranges", type=int, choices=(32, 128, 512), default=128)
    parser.add_argument("--samples", type=int, default=4096)
    args = parser.parse_args()
    if not 0 < args.samples <= NONCE_SPACE // args.ranges:
        parser.error("--samples must fit within one range")
    run(args.seed, args.ranges, args.samples)
