# Which Solana programs check signatures themselves?

Most Solana programs never look at a signature. They ask the runtime whether an account signed and trust the answer. A smaller group verifies signatures in its own code: oracle receivers, bridges, venues that accept orders or prices signed off chain.

This repo lists the programs in that group among the 300 most used on mainnet. We found 21, and 2 more that might be. Scan date: 2026-12-05.

```mermaid
flowchart LR
    W[Wallet signs the transaction] --> R[Runtime verifies the signature]
    R -->|"is_signer = true"| A[Most programs]
    O[Oracle, guardian set or market maker signs a message off chain] -->|"signature arrives as instruction data"| B[Program verifies it in its own code]
```

The top path is what a protocol level change to signatures can replace. The bottom path is written into each program, and it is what this scan looks for.

[Result](#result) · [How to read the tables](#reading-the-tables) · [How the scan works](#how-the-scan-works) · [Limits](#limits) · [Corrections](#corrections)

## Why it matters now

Solana's post-quantum plan starts with a key registry ([draft spec](https://github.com/solana-program/pq-key-registry/pull/1), not merged yet). A wallet commits to post-quantum keys today. After a restart, patched validators are expected to accept a post-quantum signature and treat that wallet as a signer. In the draft's words this "covers SOL, token accounts, stake and every other authority at once". The validator side is outside the draft's scope, so details may change.

A program that verifies a signature itself is not covered by that step. Its check stays the same when a wallet registers. Anza's [post](https://www.anza.xyz/blog/solanas-post-quantum-path-in-the-ai-era) names the exception ("programs that check signatures themselves, such as bridges, which will need their own upgrade path") and adds: "We are still working through which programs and features are affected."

This list is one input to that question. It does not claim that any curve is broken or that any program below is unsafe today.

## Result

310 programs scanned: the top 300 by share of successful transactions in a 60 block sample, plus a few added by hand.

| | Programs |
|---|---|
| Verify Ed25519 signatures through the precompile | 9 |
| Verify secp256k1 signatures (recover syscall or precompile) | 13 |
| Verify secp256r1 signatures | 0 confirmed |
| Unclear: embed all three precompile ids | 2 |
| Curve maths with no signer key (BN254, Ristretto) | 6 |

One program is in both of the first two rows, so 21 distinct programs check signatures themselves, and 2 more might.

### secp256k1

Signatures from keys that live outside Solana, such as Wormhole guardians or EVM style signers. These keys cannot register in a Solana key registry at all.

| Rank | Program | Address | Found | Read |
|---|---|---|---|---|
| 12 | BisonFi | [`BiSoNHVpsVZW2F7rx2eQ59yQwKxzU5NvBcmKshCSUypi`](https://explorer.solana.com/address/BiSoNHVpsVZW2F7rx2eQ59yQwKxzU5NvBcmKshCSUypi) | recover syscall | |
| 15 | Jupiter Aggregator v6 | [`JUP6LkbZbjS1jKKwapdHNy74zcZ3tLUZoi5QNyVTaV4`](https://explorer.solana.com/address/JUP6LkbZbjS1jKKwapdHNy74zcZ3tLUZoi5QNyVTaV4) | recover syscall | binary |
| 59 | Pyth Lazer | [`pytd2yyk641x7ak7mkaasSJVXh6YYZnC7wTmtgAyxPt`](https://explorer.solana.com/address/pytd2yyk641x7ak7mkaasSJVXh6YYZnC7wTmtgAyxPt) | recover syscall | |
| 77 | Chainlink Data Streams Verifier | [`Gt9S41PtjR58CbG9JhJ3J6vxesqrNAswbWYbLNTMZA3c`](https://explorer.solana.com/address/Gt9S41PtjR58CbG9JhJ3J6vxesqrNAswbWYbLNTMZA3c) | recover syscall | |
| 82 | SolFi V2 | [`SV2EYYJyRz2YhfXwXnhNAevDEui5Q6yrfyo13WtupPF`](https://explorer.solana.com/address/SV2EYYJyRz2YhfXwXnhNAevDEui5Q6yrfyo13WtupPF) | recover syscall | |
| 107 | Wormhole receiver (Pyth deployment) | [`HDw2E7P8X1SkCyjvoGsfBGAVUutKcj874bXjHrpVYrVL`](https://explorer.solana.com/address/HDw2E7P8X1SkCyjvoGsfBGAVUutKcj874bXjHrpVYrVL) | recover syscall, precompile id | |
| 114 | Doves oracle | [`DoVEsk76QybCEHQGzkvYPWLQu9gzNoZZZt3TPiL597e`](https://explorer.solana.com/address/DoVEsk76QybCEHQGzkvYPWLQu9gzNoZZZt3TPiL597e) | recover syscall | |
| 152 | Pyth Solana Receiver | [`rec2HHDDnjLfj4kE7VyEtFA1HPGQLK33259532cRyHp`](https://explorer.solana.com/address/rec2HHDDnjLfj4kE7VyEtFA1HPGQLK33259532cRyHp) | recover syscall | |
| 170 | Wormhole receiver (Pyth deployment) | [`HDwcJBJXjL9FpJ7UBsYBtaDjsBUhuLCUYoz3zr8SWWaQ`](https://explorer.solana.com/address/HDwcJBJXjL9FpJ7UBsYBtaDjsBUhuLCUYoz3zr8SWWaQ) | recover syscall, precompile id | |
| 193 | Wormhole Core Bridge | [`worm2ZoG2kUd4vFXhvjh93UUH596ayRfgQ2MgjNMTth`](https://explorer.solana.com/address/worm2ZoG2kUd4vFXhvjh93UUH596ayRfgQ2MgjNMTth) | precompile id | source |
| 194 | unnamed | [`dahPEoZGXfyV58JqqH85okdHmpN8U2q8owgPUXSCPxe`](https://explorer.solana.com/address/dahPEoZGXfyV58JqqH85okdHmpN8U2q8owgPUXSCPxe) | recover syscall | |
| 206 | Pyth Solana Receiver | [`rec5EKMGg6MxZYaMdyBfgwp4d5rB9T1VQH5pJv5LtFJ`](https://explorer.solana.com/address/rec5EKMGg6MxZYaMdyBfgwp4d5rB9T1VQH5pJv5LtFJ) | recover syscall | source |
| 248 | Mayan Swift | [`mayan34VedncxdK2XobtvWFDXQASUTBXhUVzt2kKgny`](https://explorer.solana.com/address/mayan34VedncxdK2XobtvWFDXQASUTBXhUVzt2kKgny) | recover syscall | |

### Ed25519

The program reads an Ed25519 verification from the instructions sysvar. Typical uses are oracle price updates and orders or quotes signed off chain. If the signing key later registers a post-quantum key, this check still verifies Ed25519.

| Rank | Program | Address | Found | Read |
|---|---|---|---|---|
| 59 | Pyth Lazer | [`pytd2yyk641x7ak7mkaasSJVXh6YYZnC7wTmtgAyxPt`](https://explorer.solana.com/address/pytd2yyk641x7ak7mkaasSJVXh6YYZnC7wTmtgAyxPt) | precompile id, sysvar id | |
| 72 | Kipseli | [`3TK9D8aoBFYjYZtKCjciPrVrRStsnvo7KmpcJqDavpaU`](https://explorer.solana.com/address/3TK9D8aoBFYjYZtKCjciPrVrRStsnvo7KmpcJqDavpaU) | precompile id, sysvar id | |
| 127 | Imperial Armada | [`ARmavNtb6xs7SpH3geahw434fwTrVw5BSvJf36CAbWKB`](https://explorer.solana.com/address/ARmavNtb6xs7SpH3geahw434fwTrVw5BSvJf36CAbWKB) | precompile id, sysvar id | |
| 142 | velocity (IDL name) | [`vELoC1audYbSYVRXn1vPaV8Axoa9oU6BYmNGZZBDZ1P`](https://explorer.solana.com/address/vELoC1audYbSYVRXn1vPaV8Axoa9oU6BYmNGZZBDZ1P) | precompile id, sysvar id | |
| 175 | Relay Depository | [`99vQwtBwYtrqqD9YSXbdum3KBdxPAVxYTaQ3cfnJSrN2`](https://explorer.solana.com/address/99vQwtBwYtrqqD9YSXbdum3KBdxPAVxYTaQ3cfnJSrN2) | precompile id, sysvar id | |
| 198 | unnamed | [`3vyr9DRfMZb2KvUQdnps7YG3PY38XdguLBQaJ2DFkSxk`](https://explorer.solana.com/address/3vyr9DRfMZb2KvUQdnps7YG3PY38XdguLBQaJ2DFkSxk) | precompile id, sysvar id | |
| 228 | tail.trade | [`J51H4gevuj9sLwp2qvRQMs4fBvZHWebEVeNhdUdPNR1K`](https://explorer.solana.com/address/J51H4gevuj9sLwp2qvRQMs4fBvZHWebEVeNhdUdPNR1K) | precompile id, sysvar id | |
| 235 | unnamed | [`Eeb1VmcMeYEfjaDsnbqdnVK4NKvwTafm2EKfx3hJVF6N`](https://explorer.solana.com/address/Eeb1VmcMeYEfjaDsnbqdnVK4NKvwTafm2EKfx3hJVF6N) | precompile id, sysvar id | |
| 282 | Fermi v1 | [`FRMiX94PWHbndvySq8xyRx185GvPeggUeKaLmZgVdd4`](https://explorer.solana.com/address/FRMiX94PWHbndvySq8xyRx185GvPeggUeKaLmZgVdd4) | precompile id, sysvar id | |

### Unclear

These two embed the ids of all three signature precompiles as whole 32 byte constants. That pattern looks like a table of known program ids, so they may not verify anything. They are the only secp256r1 hits in the sample.

| Rank | Program | Address |
|---|---|---|
| 31 | Obsidian AMM | [`HBVw6bZtcCaezhcBrmfyXBSBRWCdv72271xQ4GPvms2z`](https://explorer.solana.com/address/HBVw6bZtcCaezhcBrmfyXBSBRWCdv72271xQ4GPvms2z) |
| 292 | unnamed | [`DGorC5Qec95tSBse4iLjdwi99tNHgCqsNPv5zJJdNZ5v`](https://explorer.solana.com/address/DGorC5Qec95tSBse4iLjdwi99tNHgCqsNPv5zJJdNZ5v) |

### Curve maths with no signer key

Proof verification or ciphertext arithmetic. There is no key to register, so the registry does not apply either way. Listed because the hardness assumption is in the same family.

| Rank | Program | Address | Found | Read |
|---|---|---|---|---|
| 4 | SPL Token-2022 | [`TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb`](https://explorer.solana.com/address/TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb) | Ristretto group ops | source |
| 32 | DFlow Aggregator | [`DF1ow4tspfHX9JwWJsAb9epbkA8hmpSEAtxXy1V27QBH`](https://explorer.solana.com/address/DF1ow4tspfHX9JwWJsAb9epbkA8hmpSEAtxXy1V27QBH) | Ristretto group ops | |
| 100 | ZeroFi | [`ZERor4xhbUycZ6gb9ntrhqscUcZmAbQDjEAtCf4hbZY`](https://explorer.solana.com/address/ZERor4xhbUycZ6gb9ntrhqscUcZmAbQDjEAtCf4hbZY) | Ristretto multiscalar mul | |
| 132 | unnamed | [`T1TANpTeScyeqVzzgNViGDNrkQ6qHz9KrSBS4aNXvGT`](https://explorer.solana.com/address/T1TANpTeScyeqVzzgNViGDNrkQ6qHz9KrSBS4aNXvGT) | Ristretto multiscalar mul | |
| | Light System Program | [`SySTEM1eSU2p4BGQfQpimFEWWSC1XDFeun3Nqzz3rT7`](https://explorer.solana.com/address/SySTEM1eSU2p4BGQfQpimFEWWSC1XDFeun3Nqzz3rT7) | BN254 group ops, Poseidon | source |
| | Light Compressed Token | [`cTokenmWW8bLPjZEBAUgYy3zKxQZW6VKi7bqNFEVv3m`](https://explorer.solana.com/address/cTokenmWW8bLPjZEBAUgYy3zKxQZW6VKi7bqNFEVv3m) | Poseidon | |

The two Light programs were added by hand and have no rank.

## Reading the tables

- **Rank** is the position in the traffic sample. It is a rough order from one day, not a measurement.
- **Found** is what the scan saw in the binary.
- **Read** says whether someone looked further. "source" means we read the public source and the call is what it appears to be. "binary" means we followed the call in the deployed binary because no source is public. Empty means the row is a static hit and nothing more.
- **unnamed** means we could not name the program with confidence. Names come from embedded security.txt, verified builds and public IDLs, and are listed with their source in `program-labels-2026-12-05.csv`.

What we saw in the rows we read:

- Pyth Solana Receiver verifies Wormhole guardian signatures with the recover syscall.
- Wormhole Core Bridge checks guardian signatures through the secp256k1 precompile and the instructions sysvar.
- Jupiter v6 has one call to the recover syscall, placed after a keccak hash, and exposes a `route_with_attestation` instruction. We did not work out who signs the attestation.
- Token-2022 uses the Ristretto syscalls for confidential transfer ciphertexts, not for signatures.
- Light verifies Groth16 proofs and Poseidon hash chains.

## How the scan works

`top_programs.py` samples recent blocks and counts which programs appear in successful transactions, at the top level and in inner instructions.

`program_scan.py` downloads each program's executable over RPC and looks for two things:

1. Syscalls. By name in the string table (older toolchains), and by the murmur3 hash of the name used as the target of a call instruction (newer toolchains).
2. The 32 byte ids of the three signature precompiles and of the instructions sysvar, either whole or split into four 64 bit immediates, which is how a compiler usually inlines an address comparison.

`build_findings.py` joins the scan, the ranks and the names into `findings-2026-12-05.csv`.

Python standard library only. Nothing to install.

```
export SCAN_RPC=<your mainnet rpc>
python3 top_programs.py > top-programs.csv
python3 program_scan.py targets-top300.txt > program-scan.csv
python3 build_findings.py
```

## Limits

- Static only. A hit shows the code is in the binary, not that it runs on every path. Rows with an empty Read column are unchecked.
- It misses programs that have a signature checked through a CPI into another program, for example into Pyth or Wormhole. The real number of affected programs is higher than this list.
- It misses verifiers written in plain SBF with no syscall.
- `sol_curve_validate_point` and keccak on its own are left out on purpose. In the programs we read they were PDA derivation and hashing.
- A hash match is four bytes plus an opcode, so a rare false positive is possible.
- 60 blocks from one day. A program that is busy on other days can be missing.

## Corrections

If your program is listed and the finding is wrong, or it is missing and should be here, open an issue with a link to the source. We will fix the table.

## Credits

Research and scans by [Akca Network](https://akca.network). Mythos 5.2 helped to write the scripts and this text. Every number above comes from the CSV files in this repo.

MIT licence.
