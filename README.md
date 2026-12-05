# solana-signature-checks

A static scan of the most used programs on Solana mainnet for signature
verification done inside the program, as opposed to by the runtime.

Scan date: 2026-12-05. Programs scanned: 310. Programs that verify signatures
themselves: 21, plus 2 unclear.

- [Background](#background)
- [Results](#results)
- [Detection](#detection)
- [Reproducing](#reproducing)
- [Data files](#data-files)
- [Limitations](#limitations)
- [Corrections](#corrections)

## Background

Most Solana programs never see a signature. The runtime verifies the
transaction signatures and the program reads `is_signer` on an account. A
smaller group verifies signatures in its own code: oracle receivers, bridges,
and venues that accept prices or orders signed off chain.

```
wallet signs transaction ──▶ runtime verifies ──▶ program reads is_signer

off-chain signer signs message ──▶ signature passed as instruction data
                               ──▶ program verifies it (precompile or syscall)
```

The first path can be changed at the protocol level. The second is written
into each program.

This distinction matters for the post-quantum migration. The
[PQ key registry draft](https://github.com/solana-program/pq-key-registry/pull/1)
(open, not merged) has a wallet commit to post-quantum keys. After a restart,
patched validators are expected to accept a post-quantum signature and treat
that wallet as a signer, which in the draft's words "covers SOL, token
accounts, stake and every other authority at once". The validator side is
outside the draft's scope and may change.

A program that verifies a signature itself is not reached by that step.
Anza's [post](https://www.anza.xyz/blog/solanas-post-quantum-path-in-the-ai-era)
names this exception:

> The exception is programs that check signatures themselves, such as
> bridges, which will need their own upgrade path. We are still working
> through which programs and features are affected.

This repository is one input to that question. It makes no claim that any
curve is broken or that any program listed here is unsafe today.

## Results

Targets are the top 300 programs by share of successful transactions in a
sample of 60 blocks, plus a few added by hand.

| Class | Programs |
|---|---|
| Ed25519, through the precompile | 9 |
| secp256k1, through the recover syscall or the precompile | 13 |
| secp256r1 | 0 confirmed |
| Unclear, all three precompile ids embedded | 2 |
| Curve arithmetic with no signer key (BN254, Ristretto) | 6 |

Pyth Lazer is in both of the first two rows, so the first two rows are 21
distinct programs.

Columns:

- `Rank`: position in the traffic sample. A rough order from one day.
- `Found`: what the scan saw in the binary.
- `Read`: `source` if we read the public source and the call is what it
  appears to be, `binary` if we followed the call in the deployed binary
  because no source is public, empty if the row is a static hit and nothing
  more.
- `unnamed`: the program could not be named with confidence. Names come from
  embedded security.txt, verified builds and public IDLs.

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

### Notes on the rows we read

- Pyth Solana Receiver verifies Wormhole guardian signatures with
  `sol_secp256k1_recover`.
- Wormhole Core Bridge checks guardian signatures through the secp256k1
  precompile and the instructions sysvar. It has no syscall hit and is found
  only by the embedded precompile id.
- Jupiter v6 has one call to `sol_secp256k1_recover`, placed after a keccak
  hash, and exposes a `route_with_attestation` instruction. We did not work
  out who signs the attestation.
- Token-2022 uses the Ristretto syscalls for confidential transfer
  ciphertexts, not for signatures.
- Light verifies Groth16 proofs and Poseidon hash chains.

## Detection

`program_scan.py` downloads each program's executable with `getAccountInfo`
(following the program data account for the upgradeable loader) and looks for
two kinds of evidence.

Syscalls. A match is either the name in the string table (older toolchains)
or a `call` instruction (opcode `0x85`) whose immediate is the murmur3 hash of
the name (newer toolchains).

| Syscall | Hash | Class |
|---|---|---|
| `sol_secp256k1_recover` | `0x17e40350` | secp256k1 |
| `sol_alt_bn128_group_op` | `0xae0c318b` | BN254 |
| `sol_alt_bn128_compression` | `0x334fd5ed` | BN254 |
| `sol_poseidon` | `0xc4947c21` | BN254 |
| `sol_curve_group_op` | `0xdd1c41a6` | Ristretto |
| `sol_curve_multiscalar_mul` | `0x60a40880` | Ristretto |

Program ids. A match is the 32 bytes whole, or split into four 64 bit load
immediates, which is how the compiler usually inlines an address comparison.

| Id | Class |
|---|---|
| `Ed25519SigVerify111111111111111111111111111` | Ed25519 |
| `KeccakSecp256k11111111111111111111111111111` | secp256k1 |
| `Secp256r1SigVerify1111111111111111111111111` | secp256r1 |
| `Sysvar1nstructions1111111111111111111111111` | supporting evidence |

`sol_curve_validate_point`, `sol_keccak256` and `sol_big_mod_exp` are
recorded in the raw scan but not used for classification. In the programs we
read, the first two were PDA derivation and hashing.

## Reproducing

Python 3, standard library only.

```
export SCAN_RPC=<mainnet rpc url>

# 1. rank programs from a block sample
python3 top_programs.py 60 250 300 > top-programs-2026-12-05.csv

# 2. scan the targets (lines of: program,<label>,<address>)
python3 program_scan.py targets-top300.txt > program-scan-top300-2026-12-05.csv

# 3. join scan, ranks and names
python3 build_findings.py
```

`targets-top300.txt` is the ranked list from step 1 in the target format, with
the hand-added programs appended. A new sample will give a different tail, so
expect the lower ranks to move.

## Data files

| File | Contents |
|---|---|
| `findings-2026-12-05.csv` | One row per classified program: rank, address, name, class, evidence |
| `program-scan-top300-2026-12-05.csv` | Raw scan, one row per target. `n` = syscall name found, `h` = hash call found, `x` = id found whole, `i` = id found as immediates |
| `top-programs-2026-12-05.csv` | Traffic sample: transactions and share per program |
| `program-labels-2026-12-05.csv` | Program names with source and confidence |
| `targets-top300.txt` | Scan input |

## Limitations

- Static only. A hit shows the code is in the binary, not that it is
  reachable or runs on every path. Rows with an empty `Read` column are
  unchecked.
- Programs that have a signature checked through a CPI into another program,
  for example into a Pyth or Wormhole program, are not detected. The real
  number of dependent programs is higher than this list.
- Verifiers written in plain SBF with no syscall are not detected.
- A hash match is four bytes plus an opcode. A rare false positive is
  possible.
- The sample is 60 blocks from one day. A program that is busy on other days
  can be missing.

## Corrections

If a program is listed and the finding is wrong, or it is missing and should
be listed, open an issue with a link to the source.

## Acknowledgements

Research and scans by [Akca Network](https://akca.network). Mythos 5.2 helped
to write the scripts and this text.

## License

[MIT](LICENSE)
