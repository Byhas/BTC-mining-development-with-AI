# Bitcoin SHA-256d research results

## Correctness and throughput

The CPU search recovered the Bitcoin genesis block's nonce and hash. On an RTX
3060 Laptop GPU, the CUDA kernel matched the CPU digest and target decision for
both an accepted and a rejected nonce. Three runs of 419,430,400 headers
measured 1,048.68, 1,156.89 and 1,153.54 MH/s. The median was 1,153.54 MH/s.
Timing included CUDA launches and synchronization after warm-up.

## Nonce range experiment

Each run divided the full 32-bit nonce space into equal contiguous ranges and
sampled each range on 12 synthetic Bitcoin-format headers. On 16 fresh headers,
the eight training leaders faced eight random ranges drawn from the remaining
ranges, with equal attempt counts. The easier synthetic target gave an
expected hit rate of roughly 1 in 256.

| Seed | Ranges | Samples per range per header | Holdout attempts per arm | Selected hits | Control hits | Rate ratio (approx. 95% CI) |
|---|---:|---:|---:|---:|---:|---:|
| 20261204 | 128 | 4,096 | 524,288 | 2,099 | 2,013 | 1.043 (0.981–1.108) |
| 20261206 | 128 | 4,096 | 524,288 | 2,022 | 2,046 | 0.988 (0.929–1.051) |
| 20261208 | 32 | 8,192 | 1,048,576 | 4,072 | 4,175 | 0.975 (0.934–1.018) |
| 20261210 | 512 | 2,048 | 262,144 | 1,009 | 1,015 | 0.994 (0.911–1.084) |
| 20261212 | 128 | 8,192 | 1,048,576 | 4,047 | 4,125 | 0.981 (0.940–1.024) |

All five holdout confidence intervals included equal hit rates. The
experiment samples the nonce space and tests this particular range-ranking
rule at the synthetic target.

## Mining economics snapshot

Using difficulty 145.09 trillion on 4 December 2026, a 3.125 BTC block subsidy,
a BTC price of USD 50,593 and continuous operation at the measured median,
the modeled gross subsidy is about 0.05 satoshis per day, or USD 0.000025 per
day. The calculation divides daily hashes times the subsidy by difficulty
times 2³². It excludes transaction fees, pool fees and payout minimums.
[Difficulty snapshot](https://www.coinwarz.com/bitcoin-difficulty)
· [Price snapshot](https://www.simplemining.io/stats)

At an illustrative 25–75 W of incremental power, the electricity-only
break-even price would be about USD 0.000014–0.000042 per kWh. Power at the wall
was not measured. These figures model gross expected value, not actual payouts
or an estimate of hardware resale value.
