# Offline SHA-256d GPU scaling study

## Research questions

1. How does end-to-end throughput change when a fixed-size SHA-256d workload is split across one, two, and four GPUs?
2. How much does reusing the SHA-256 state after the first 64 header bytes change single-GPU throughput?

## Baseline and variants

The existing CUDA benchmark on one RTX 3060 Laptop GPU and the CPU reference
are the starting point. Compare the existing full-header kernel with a kernel
that reuses the state after the first compression block. Test both on the
same Bitcoin-format headers and nonce ranges. Use historical headers for
correctness checks and fixed synthetic headers for controlled timing.
Keep the workload offline, with no pool connection or block submission.

## Validation and timing

- Check sampled digests and target decisions against the Python reference,
  including a known passing nonce and a failing nonce. Verify range coverage
  for multiple workers so each nonce in the workload is hashed once.
- Use identical GPU models and a fixed total workload for the primary
  one-, two-, and four-GPU comparison. Run a fixed workload per GPU as a
  secondary comparison. Record any unavailable hardware configuration.
- Warm up before timing. Use at least ten paired measurements per
  configuration, alternating kernel order. Include dispatch and completion
  in host wall time and report device timing separately when available.
- Publish per-run measurements alongside median throughput, dispersion,
  speedup relative to one GPU, and speedup divided by GPU count. Report energy
  efficiency only when power measurement and its scope can be documented.

## Reproducibility and publication

Archive the exact code revision, commands, input fixtures, raw results,
environment and driver versions, GPU models, and any clock or power settings.
Record hardware access and acknowledgements based on what was actually used
and supplied. Report the historical nonce-range study as an exploratory
result with its easier target and held-out comparisons. The scaling study
measures computational throughput under stated conditions.

Draft the report around the research questions, related work, implementation,
methodology, results, limitations, and a reproducibility appendix. The
multi-GPU configurations and midstate comparison are planned measurements.

## Repeat the single-GPU baseline

On Windows, set the toolkit bin directory and pass the NVRTC DLL as described
in the README. From the repository root, run:

```powershell
python -m unittest -v
1..10 | ForEach-Object {
    python benchmark_cuda.py (Join-Path $cudaBin 'nvrtc64_120_0.dll') --count 4194304 --repeats 100
}
```

Record each observation with these CSV columns:

```text
revision,variant,gpu_model,gpu_count,driver,cuda_version,trial,headers,seconds,hashes_per_second
```

For the fixed-size scaling comparison, divide the single-GPU wall time by
the wall time at each GPU count. Report parallel efficiency as that ratio
divided by the GPU count. Record power measurements with their source and
sampling interval if collected.
