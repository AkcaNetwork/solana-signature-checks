#!/usr/bin/env python3
"""First pass of a post-quantum exposure scan for deployed Solana programs.

Read-only. Downloads each program's executable from a public RPC and looks for
static evidence that the program depends on a specific curve or proof system,
independent of how transactions are signed:

  - syscall names in the ELF string tables (secp256k1 recover, BN254, Poseidon,
    Curve25519 group ops, big mod exp)
  - the 32-byte addresses of the signature-verify precompiles (Ed25519,
    secp256k1, secp256r1) and of the instructions sysvar, embedded as constants

Syscalls are found two ways: by name in the string tables (older toolchains,
marked n) and by the 32-bit murmur3 hash of the name used as the immediate of a
call instruction (newer toolchains, marked h). A cell can hold both.

Limits: a hash match is 4 bytes plus an opcode, so a rare false positive is possible. An embedded address shows the program knows about
a precompile, not how it uses it. Curve choice for the curve syscalls is a
runtime argument and is not visible here. This is a triage signal, not an audit.

usage: program_scan.py targets.txt > out.csv     (kind,label,address; only "program" rows are used)
"""
import base64, csv, json, os, sys, time, urllib.request

RPC = os.environ.get("SCAN_RPC", "https://api.mainnet-beta.solana.com")
PAUSE = float(os.environ.get("SCAN_PAUSE", "1.0"))
B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"

SYSCALLS = {
    "secp256k1_recover": b"sol_secp256k1_recover",
    "bn254_group": b"sol_alt_bn128_group_op",
    "bn254_compress": b"sol_alt_bn128_compression",
    "poseidon": b"sol_poseidon",
    "curve25519_ops": b"sol_curve_group_op",
    "curve25519_msm": b"sol_curve_multiscalar_mul",
    "curve_validate": b"sol_curve_validate_point",
    "big_mod_exp": b"sol_big_mod_exp",
    "keccak": b"sol_keccak256",
}
IDS = {
    "ed25519_precompile": "Ed25519SigVerify111111111111111111111111111",
    "secp256k1_precompile": "KeccakSecp256k11111111111111111111111111111",
    "secp256r1_precompile": "Secp256r1SigVerify1111111111111111111111111",
    "instructions_sysvar": "Sysvar1nstructions1111111111111111111111111",
}


LOADERS = {
    "BPFLoaderUpgradeab1e11111111111111111111111": "upgradeable",
    "BPFLoader2111111111111111111111111111111111": "loader-v2 (immutable)",
    "BPFLoader1111111111111111111111111111111111": "loader-v1 (immutable)",
    "LoaderV411111111111111111111111111111111111": "loader-v4",
    "NativeLoader1111111111111111111111111111111": "native (built in)",
}


def b58d(s):
    n = 0
    for c in s:
        n = n * 58 + B58.index(c)
    return n.to_bytes(32, "big")


def b58e(b):
    n = int.from_bytes(b, "big")
    s = ""
    while n:
        n, r = divmod(n, 58)
        s = B58[r] + s
    return "1" * (len(b) - len(b.lstrip(b"\0"))) + s


CACHE = os.environ.get("SCAN_CACHE")


def account(addr):
    if CACHE and os.path.exists(os.path.join(CACHE, addr)):
        raw = open(os.path.join(CACHE, addr), "rb").read()
        return raw[44:], open(os.path.join(CACHE, addr + ".owner")).read()
    data, owner = fetch(addr)
    if CACHE and data is not None:
        open(os.path.join(CACHE, addr), "wb").write(b"\0" * 44 + data)
        open(os.path.join(CACHE, addr + ".owner"), "w").write(owner)
    return data, owner


def fetch(addr):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "getAccountInfo",
                       "params": [addr, {"encoding": "base64"}]}).encode()
    for attempt in range(4):
        try:
            req = urllib.request.Request(RPC, body, {"Content-Type": "application/json", "User-Agent": "program-scan"})
            with urllib.request.urlopen(req, timeout=90) as r:
                v = (json.load(r).get("result") or {}).get("value")
            time.sleep(PAUSE)
            return (base64.b64decode(v["data"][0]), v["owner"]) if v else (None, None)
        except Exception:
            time.sleep(4 * (attempt + 1))
    return None, None


def murmur3_32(data, seed=0):
    """The hash the SBF loader uses to turn a syscall name into a call target."""
    c1, c2, h, n = 0xcc9e2d51, 0x1b873593, seed, len(data)
    for i in range(0, n - n % 4, 4):
        k = int.from_bytes(data[i:i + 4], "little")
        k = (k * c1) & 0xffffffff
        k = ((k << 15) | (k >> 17)) & 0xffffffff
        h ^= (k * c2) & 0xffffffff
        h = ((h << 13) | (h >> 19)) & 0xffffffff
        h = (h * 5 + 0xe6546b64) & 0xffffffff
    k, tail = 0, data[n - n % 4:]
    for j, b in enumerate(tail):
        k |= b << (8 * j)
    if tail:
        k = (k * c1) & 0xffffffff
        k = ((k << 15) | (k >> 17)) & 0xffffffff
        h ^= (k * c2) & 0xffffffff
    h ^= n
    h ^= h >> 16
    h = (h * 0x85ebca6b) & 0xffffffff
    h ^= h >> 13
    h = (h * 0xc2b2ae35) & 0xffffffff
    return h ^ (h >> 16)


assert murmur3_32(b"sol_log_") == 0x207559bd and murmur3_32(b"abort") == 0xb6fc1a11


def call_sites(elf, name):
    """Number of `call <hash(name)>` instructions: opcode 0x85, any register byte, zero offset, imm = hash."""
    imm, n, at = murmur3_32(name).to_bytes(4, "little"), 0, elf.find(murmur3_32(name).to_bytes(4, "little"))
    while at != -1:
        if at >= 4 and elf[at - 4] == 0x85 and elf[at - 2:at] == b"\0\0":
            n += 1
        at = elf.find(imm, at + 1)
    return n


def has_syscall(elf, name):
    return ("n" if name in elf else "") + ("h" if call_sites(elf, name) else "")


def has_id(elf, key):
    """'x' if the 32 bytes appear whole; 'i' if they appear as four 64-bit load
    immediates (how the compiler usually inlines an address comparison)."""
    if key in elf:
        return "x"
    for i in range(0, 32, 8):
        c = key[i:i + 8]
        if c[0:4] + b"\0\0\0\0" + c[4:8] not in elf:
            return ""
    return "i"


def main():
    cols = list(SYSCALLS) + list(IDS)
    idb = {k: b58d(v) for k, v in IDS.items()}
    w = csv.writer(sys.stdout)
    w.writerow(["label", "address", "loader", "elf_bytes"] + cols)
    for line in open(sys.argv[1]):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        kind, label, addr = [x.strip() for x in line.split(",")][:3]
        if kind != "program":
            continue
        data, owner = account(addr)
        if data is None:
            w.writerow([label, addr, "", "not found"])
            continue
        if owner == "BPFLoaderUpgradeab1e11111111111111111111111" and len(data) >= 36:
            pd, _ = account(b58e(data[4:36]))
            elf = pd[45:] if pd else b""
        else:
            elf = data
        if not elf:
            w.writerow([label, addr, owner, "no executable data"])
            continue
        row = [has_syscall(elf, s) for s in SYSCALLS.values()] + [has_id(elf, idb[k]) for k in IDS]
        w.writerow([label, addr, LOADERS.get(owner, owner), len(elf)] + row)
        sys.stdout.flush()


if __name__ == "__main__":
    main()
