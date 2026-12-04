# BTC Mining Development with AI
Research lab for SHA-256d proof of work, CPU/GPU benchmarking and statistical testing of AI heuristics. Educational prototype, not a mainnet miner or a promise of profit.

Run `python -m unittest -v` for the CPU tests and `python miner.py` to
search the 100,001 nonces ending at the Bitcoin genesis block's known nonce.
The search fills the last four bytes of the 80-byte header and compares each
double SHA-256 digest with the target encoded by the header's compact nBits field.
It reports the first match using Bitcoin's displayed block hash byte order.

On Windows with the CUDA Toolkit installed, add the toolkit's `bin` directory
to PATH so NVRTC can find its companion DLL. Pass the matching NVRTC DLL to the
benchmark. For example, with CUDA 12.1 in its default location in PowerShell:

```powershell
$cudaBin = 'C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v12.1\bin'
$env:Path = "$cudaBin;$env:Path"
python benchmark_cuda.py (Join-Path $cudaBin 'nvrtc64_120_0.dll') --count 4194304 --repeats 100
```

The benchmark verifies a passing and a failing genesis-header nonce against
the CPU, then measures full SHA-256d hashes per second, including kernel
launch and synchronization overhead. Compilation, verification and warm-up
are outside the timed interval.

Run `python nonce_experiment.py` to test whether contiguous nonce ranges
with high hit rates on training headers also score higher on fresh headers.
The experiment uses synthetic Bitcoin-format headers and an easier target
with a roughly 1-in-256 expected hit rate. It compares equal attempt budgets
against randomly chosen ranges outside the selected set. Use
`python nonce_experiment.py --seed 20261206` to repeat with fresh samples.
See [the experiment results](RESULTS.md) for all settings and outcomes.
