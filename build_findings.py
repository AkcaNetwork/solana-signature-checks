#!/usr/bin/env python3
"""Join the static scan, the traffic sample and the labels into one findings table.

Reads the three CSVs in this folder and writes findings-<date>.csv plus a
markdown table on stdout. No network.

Classes (a program can be in more than one):
  ed25519    embeds the Ed25519 precompile id: checks Ed25519 signatures itself
  secp256k1  calls sol_secp256k1_recover or embeds the secp256k1 precompile id
  secp256r1  embeds the secp256r1 precompile id
  bn254      calls the alt_bn128 or Poseidon syscalls (proof system, no signer key)
  ristretto  calls the curve25519 group syscalls (ciphertext maths, no signer key)

Left out on purpose: sol_curve_validate_point (PDA derivation) and keccak on
its own (hashing). Neither says anything about signatures.
"""
import csv, sys

DATE = "2026-12-05"


def rows(name):
    return list(csv.DictReader(open(name)))


def main():
    scan = rows("program-scan-top300-%s.csv" % DATE)
    rank = {r["program"]: r for r in rows("top-programs-%s.csv" % DATE)}
    label = {r["address"]: r for r in rows("program-labels-%s.csv" % DATE)}
    out = []
    for r in scan:
        if r["loader"].startswith("native") or not r["elf_bytes"].isdigit():
            continue
        cls = []
        if r["ed25519_precompile"]:
            cls.append("ed25519")
        if r["secp256k1_recover"] or r["secp256k1_precompile"]:
            cls.append("secp256k1")
        if r["secp256r1_precompile"]:
            cls.append("secp256r1")
        if r["bn254_group"] or r["bn254_compress"] or r["poseidon"]:
            cls.append("bn254")
        if r["curve25519_ops"] or r["curve25519_msm"]:
            cls.append("ristretto")
        if not cls:
            continue
        ids = [r["ed25519_precompile"], r["secp256k1_precompile"], r["secp256r1_precompile"]]
        note = []
        if all(ids):
            note.append("all three precompile ids embedded, may be an id table")
        if (r["ed25519_precompile"] or r["secp256k1_precompile"] or r["secp256r1_precompile"]) \
                and not r["instructions_sysvar"] and not r["secp256k1_recover"]:
            note.append("no instructions sysvar id found")
        lb, rk = label.get(r["address"], {}), rank.get(r["address"], {})
        name = lb.get("name") or "unnamed"
        out.append({
            "rank": rk.get("rank", ""), "share_pct": rk.get("share_pct", ""),
            "address": r["address"], "name": name, "category": lb.get("category", ""),
            "name_confidence": lb.get("confidence", ""),
            "signature_checks": " ".join(c for c in cls if c in ("ed25519", "secp256k1", "secp256r1")),
            "no_key_crypto": " ".join(c for c in cls if c in ("bn254", "ristretto")),
            "evidence": " ".join("%s=%s" % (k, r[k]) for k in (
                "secp256k1_recover", "ed25519_precompile", "secp256k1_precompile",
                "secp256r1_precompile", "instructions_sysvar", "bn254_group", "poseidon",
                "curve25519_ops", "curve25519_msm") if r[k]),
            "note": "; ".join(note),
        })
    out.sort(key=lambda x: int(x["rank"] or 9999))
    with open("findings-%s.csv" % DATE, "w", newline="") as f:
        w = csv.DictWriter(f, list(out[0]))
        w.writeheader()
        w.writerows(out)

    def table(key, title):
        print("\n### %s\n" % title)
        print("| Rank | Program | Address | Finding | Note |")
        print("|---|---|---|---|---|")
        for o in out:
            if o[key]:
                print("| %s | %s | `%s` | %s | %s |" % (o["rank"], o["name"], o["address"], o[key], o["note"]))

    table("signature_checks", "Programs that check signatures themselves")
    table("no_key_crypto", "Programs that use curve maths with no signer key")
    n = lambda c: sum(1 for o in out if c in o["signature_checks"].split())
    print("\ncounts: ed25519 %d, secp256k1 %d, secp256r1 %d, no-key %d, scanned %d" % (
        n("ed25519"), n("secp256k1"), n("secp256r1"),
        sum(1 for o in out if o["no_key_crypto"]), len(scan)), file=sys.stderr)


if __name__ == "__main__":
    main()
