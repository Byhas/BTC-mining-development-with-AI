"""Benchmark the CUDA SHA-256d kernel with NVRTC and the CUDA driver."""

import argparse
import ctypes as c
from pathlib import Path
import struct
import time

from miner import GENESIS_HEADER, header_target, sha256d


def checked(function, *args):
    status = function(*args)
    if status:
        raise RuntimeError(f"{function.__name__} failed with status {status}")


def compile_kernel(nvrtc, architecture):
    source = Path(__file__).with_name("sha256d.cu").read_bytes()
    program = c.c_void_p()
    checked(nvrtc.nvrtcCreateProgram, c.byref(program), source, b"sha256d.cu", 0, None, None)
    try:
        options = (c.c_char_p * 1)(f"--gpu-architecture=sm_{architecture}".encode())
        status = nvrtc.nvrtcCompileProgram(program, len(options), options)
        if status:
            size = c.c_size_t()
            checked(nvrtc.nvrtcGetProgramLogSize, program, c.byref(size))
            log = c.create_string_buffer(size.value)
            checked(nvrtc.nvrtcGetProgramLog, program, log)
            raise RuntimeError(log.value.decode())
        size = c.c_size_t()
        checked(nvrtc.nvrtcGetCUBINSize, program, c.byref(size))
        cubin = c.create_string_buffer(size.value)
        checked(nvrtc.nvrtcGetCUBIN, program, cubin)
        return cubin
    finally:
        checked(nvrtc.nvrtcDestroyProgram, c.byref(program))


def benchmark(nvrtc_path, count, repeats):
    driver = c.WinDLL("nvcuda.dll")
    nvrtc = c.CDLL(str(nvrtc_path.resolve()))
    checked(driver.cuInit, 0)
    device = c.c_int()
    checked(driver.cuDeviceGet, c.byref(device), 0)
    name = c.create_string_buffer(128)
    checked(driver.cuDeviceGetName, name, len(name), device)
    major, minor = c.c_int(), c.c_int()
    checked(driver.cuDeviceGetAttribute, c.byref(major), 75, device)
    checked(driver.cuDeviceGetAttribute, c.byref(minor), 76, device)
    cubin = compile_kernel(nvrtc, f"{major.value}{minor.value}")
    context = c.c_void_p()
    checked(driver.cuCtxCreate_v2, c.byref(context), 0, device)
    try:
        module, kernel = c.c_void_p(), c.c_void_p()
        checked(driver.cuModuleLoadData, c.byref(module), cubin)
        checked(driver.cuModuleGetFunction, c.byref(kernel), module, b"benchmark")
        winner, digest = c.c_uint64(), c.c_uint64()
        checked(driver.cuMemAlloc_v2, c.byref(winner), c.c_size_t(8))
        checked(driver.cuMemAlloc_v2, c.byref(digest), c.c_size_t(32))
        header = GENESIS_HEADER
        job = c.create_string_buffer(
            struct.pack("<19I", *struct.unpack(">19I", header[:76]))
            + header_target(header).to_bytes(32, "little")
        )
        sentinel = c.c_uint64(1 << 32)

        def launch(start, size):
            arguments = (c.c_void_p * 5)(
                c.addressof(job), c.addressof(start), c.addressof(size),
                c.addressof(winner), c.addressof(digest),
            )
            checked(driver.cuLaunchKernel, kernel, (size.value + 127) // 128, 1, 1,
                    128, 1, 1, 0, None, arguments, None)

        checked(driver.cuMemcpyHtoD_v2, winner, c.byref(sentinel), c.c_size_t(8))
        known_nonce = int.from_bytes(header[76:], "little")
        result = c.c_uint64()
        actual = c.create_string_buffer(32)
        for nonce in (0, known_nonce):
            launch(c.c_uint32(nonce), c.c_uint32(1))
            checked(driver.cuCtxSynchronize)
            checked(driver.cuMemcpyDtoH_v2, actual, digest, c.c_size_t(32))
            checked(driver.cuMemcpyDtoH_v2, c.byref(result), winner, c.c_size_t(8))
            expected = sha256d(header[:76] + nonce.to_bytes(4, "little"))
            expected_winner = known_nonce if nonce == known_nonce else sentinel.value
            if actual.raw != expected or result.value != expected_winner:
                raise RuntimeError(f"CUDA verification failed for nonce {nonce}")
        print(f"{name.value.decode()}: GPU digest and target verified")

        size = c.c_uint32(count)
        launch(c.c_uint32(0), size)
        checked(driver.cuCtxSynchronize)
        checked(driver.cuMemcpyHtoD_v2, winner, c.byref(sentinel), c.c_size_t(8))
        start_time = time.perf_counter()
        for batch in range(repeats):
            launch(c.c_uint32(batch * count), size)
            checked(driver.cuCtxSynchronize)
        elapsed = time.perf_counter() - start_time
        hashes = count * repeats
        print(f"{hashes:,} headers in {elapsed:.3f} s ({hashes / elapsed / 1e6:.2f} MH/s)")
    finally:
        checked(driver.cuCtxDestroy_v2, context)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("nvrtc", type=Path, help="path to the CUDA NVRTC DLL")
    parser.add_argument("--count", type=int, default=2**20, help="headers per launch")
    parser.add_argument("--repeats", type=int, default=10)
    args = parser.parse_args()
    if not (0 < args.count <= 2**32 - 128 and 0 < args.repeats
            and args.count * args.repeats <= 2**32):
        parser.error("use positive counts within the 32-bit nonce space")
    benchmark(args.nvrtc, args.count, args.repeats)
