typedef unsigned int u32;
typedef unsigned long long u64;

__device__ __constant__ u32 K[64] = {
    0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,
    0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,
    0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,
    0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,
    0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,
    0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,
    0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,
    0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2
};

__device__ __forceinline__ u32 rotate(u32 x, int n) {
    return __funnelshift_r(x, x, n);
}

__device__ __forceinline__ u32 swap_bytes(u32 x) {
    return __byte_perm(x, 0, 0x0123);
}

__device__ void compress(u32 *state, u32 *words) {
    u32 a = state[0], b = state[1], c = state[2], d = state[3];
    u32 e = state[4], f = state[5], g = state[6], h = state[7];
    #pragma unroll 64
    for (int i = 0; i < 64; ++i) {
        int j = i & 15;
        if (i >= 16) {
            u32 x = words[(i - 15) & 15], y = words[(i - 2) & 15];
            u32 s0 = rotate(x, 7) ^ rotate(x, 18) ^ (x >> 3);
            u32 s1 = rotate(y, 17) ^ rotate(y, 19) ^ (y >> 10);
            words[j] += s0 + words[(i - 7) & 15] + s1;
        }
        u32 sum1 = rotate(e, 6) ^ rotate(e, 11) ^ rotate(e, 25);
        u32 sum0 = rotate(a, 2) ^ rotate(a, 13) ^ rotate(a, 22);
        u32 t1 = h + sum1 + ((e & f) ^ (~e & g)) + K[i] + words[j];
        u32 t2 = sum0 + ((a & b) ^ (a & c) ^ (b & c));
        h = g; g = f; f = e; e = d + t1;
        d = c; c = b; b = a; a = t1 + t2;
    }
    state[0] += a; state[1] += b; state[2] += c; state[3] += d;
    state[4] += e; state[5] += f; state[6] += g; state[7] += h;
}

__device__ __constant__ u32 INITIAL[8] = {
    0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,
    0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19
};

struct Job {
    u32 prefix[19];
    u32 target[8];
};

extern "C" __global__ void benchmark(Job job, u32 start, u32 count,
                                     u64 *winner, u32 *first_digest) {
    u32 index = blockIdx.x * blockDim.x + threadIdx.x;
    if (index >= count) return;
    u32 nonce = start + index;
    u32 state[8], words[16];
    #pragma unroll
    for (int i = 0; i < 8; ++i) state[i] = INITIAL[i];
    #pragma unroll
    for (int i = 0; i < 16; ++i) words[i] = job.prefix[i];
    compress(state, words);

    words[0] = job.prefix[16];
    words[1] = job.prefix[17];
    words[2] = job.prefix[18];
    words[3] = swap_bytes(nonce);
    words[4] = 0x80000000;
    #pragma unroll
    for (int i = 5; i < 15; ++i) words[i] = 0;
    words[15] = 640;
    compress(state, words);

    #pragma unroll
    for (int i = 0; i < 8; ++i) {
        words[i] = state[i];
        state[i] = INITIAL[i];
    }
    words[8] = 0x80000000;
    #pragma unroll
    for (int i = 9; i < 15; ++i) words[i] = 0;
    words[15] = 256;
    compress(state, words);

    if (index == 0) {
        for (int i = 0; i < 8; ++i) first_digest[i] = swap_bytes(state[i]);
    }
    for (int i = 7; i >= 0; --i) {
        u32 value = swap_bytes(state[i]);
        if (value > job.target[i]) return;
        if (value < job.target[i]) break;
    }
    atomicMin(winner, static_cast<u64>(nonce));
}
