import hashlib
import time

def sha256d(data):
    return hashlib.sha256(hashlib.sha256(data).digest()).digest()

def search(prefix, zeros=4, limit=1000000):
    if not 0 <= zeros <= 64:
        raise ValueError('invalid difficulty')
    for nonce in range(limit):
        digest = sha256d(prefix + nonce.to_bytes(8, 'little')).hex()
        if digest.startswith('0' * zeros):
            return nonce, digest, nonce + 1
    return None, None, limit

if __name__ == '__main__':
    start = time.perf_counter()
    result = search(b'btc-research')
    print(result, 'hashes/s:', result[2] / (time.perf_counter() - start))
