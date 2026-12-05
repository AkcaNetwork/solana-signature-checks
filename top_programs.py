#!/usr/bin/env python3
"""Most-invoked programs on Solana mainnet, from a sample of recent blocks.

Read-only. Counts every program invoked by a successful transaction, top-level
and inner (CPI), once per transaction. A sample of blocks, not a census: the
ranking is stable at the top and noisy at the bottom.

usage: SCAN_RPC=<url> top_programs.py [blocks=60] [step=250] [keep=250] > programs.csv
"""
import collections, csv, json, os, sys, time, urllib.request

RPC = os.environ.get("SCAN_RPC", "https://api.mainnet-beta.solana.com")
PAUSE = float(os.environ.get("SCAN_PAUSE", "0.25"))


def rpc(method, params):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    for attempt in range(5):
        try:
            req = urllib.request.Request(RPC, body, {"Content-Type": "application/json", "User-Agent": "program-scan"})
            with urllib.request.urlopen(req, timeout=90) as r:
                return json.load(r)
        except Exception:
            time.sleep(2 * (attempt + 1))
    return {}


def main():
    blocks = int(sys.argv[1]) if len(sys.argv) > 1 else 60
    step = int(sys.argv[2]) if len(sys.argv) > 2 else 250
    keep = int(sys.argv[3]) if len(sys.argv) > 3 else 250
    tip = rpc("getSlot", [{"commitment": "finalized"}]).get("result")
    txs_with, top_level = collections.Counter(), collections.Counter()
    got = txs = 0
    for i in range(blocks):
        res = rpc("getBlock", [tip - i * step, {"encoding": "json", "transactionDetails": "full",
                                                "rewards": False, "maxSupportedTransactionVersion": 1}])
        time.sleep(PAUSE)
        blk = res.get("result")
        if not blk:
            continue
        got += 1
        for tx in blk.get("transactions", []):
            meta = tx.get("meta") or {}
            if meta.get("err") is not None:
                continue
            txs += 1
            msg = tx["transaction"]["message"]
            keys = list(msg["accountKeys"])
            la = meta.get("loadedAddresses") or {}
            keys += la.get("writable", []) + la.get("readonly", [])
            seen = set()
            for ix in msg["instructions"]:
                if ix["programIdIndex"] < len(keys):
                    seen.add(keys[ix["programIdIndex"]])
                    top_level[keys[ix["programIdIndex"]]] += 1
            for group in meta.get("innerInstructions") or []:
                for ix in group.get("instructions", []):
                    if ix["programIdIndex"] < len(keys):
                        seen.add(keys[ix["programIdIndex"]])
            for p in seen:
                txs_with[p] += 1
    sys.stderr.write("tip %s, blocks %d, successful txs %d, distinct programs %d\n" % (tip, got, txs, len(txs_with)))
    w = csv.writer(sys.stdout)
    w.writerow(["rank", "program", "txs_in_sample", "share_pct", "top_level_calls"])
    for n, (p, c) in enumerate(txs_with.most_common(keep), 1):
        w.writerow([n, p, c, "%.3f" % (100.0 * c / max(txs, 1)), top_level[p]])


if __name__ == "__main__":
    main()
