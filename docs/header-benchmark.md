# Bitcoin header benchmark

Run `python -m unittest -v header_bench` and `python header_bench.py --count 100000 --repeats 5` with Python 3.8+.

The original miner uses a synthetic prefix and an eight-byte nonce. This independent experiment uses the real 80-byte Bitcoin header format, a four-byte little-endian nonce, and a known genesis hash (display byte order is reversed). It reuses the SHA-256 state after the first 64 bytes, leaving the remaining first-hash block and second hash to be computed per nonce. This is a known optimization, not a cryptographic break.

Both paths hash identical nonces, warm up, alternate execution order, and report median and individual rates. A local CPU-only run on 2026-12-06 passed three tests and measured 860504 reference versus 978297 midstate hashes/s (five trials of 100000 each). Shared runtime variability and Python overhead limit generalization. No RTX 3060 measurements were performed.

For a future CUDA implementation, validate every returned digest against the CPU reference before timing; separate kernel and end-to-end timings. For AI comparisons use held-out headers, equal unique nonce budgets, seeded uniform sampling without replacement, and report hit counts and uncertainty at a predeclared synthetic target. Do not interpret CPU throughput improvements as predictive advantage. No AI experiment or live mining was performed in this run.
