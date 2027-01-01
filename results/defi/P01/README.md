# P01 · Sentora RLUSD Main at 90 days

**One vault share gained 0.6257616342% in RLUSD.** Replaying the public rules at the starting block yields **NO-GO**. On a net-loss test this is a false positive. The rule detected real concentration risk, but a holder of a fixed number of shares finished the period with more RLUSD per share.

**Update on 1 January 2027.** The [disclosed record](../../../data/prospective/revealed/P01.json) matches the SHA-256 in the [1 October commitment](https://github.com/rav11l/cace-bench/commit/6e2b8eac9f779d494344234183657c61661fb97f), the [ledger](../../../data/prospective/ledger.jsonl) and the [Telegram announcement](https://t.me/digitaleconomylab/328). The preregistered **NO-GO** agrees with the independent replay. The [formal disclosure](../../../data/prospective/revealed/P01.md) reports no loss of principal in RLUSD.

The replay below dates from 31 December 2026, before verification of the original record. Its archived [result.json](result.json) retains `commitment_verified: null` because the replay uses only public chain data. P01 remains outside the historical score.

## What happened to a share?

The [Sentora RLUSD Main vault](https://app.morpho.org/ethereum/vault/0x6dC58a0FdfC8D694e571DC59B9A52EEEa780E6bf/sentora-rlusd-main) is the [Ethereum contract](https://etherscan.io/address/0x6dC58a0FdfC8D694e571DC59B9A52EEEa780E6bf) specified in the snapshot code. Both the vault shares and RLUSD use 18 decimals. The comparison uses `convertToAssets(10**18)` at two blocks exactly 7,776,000 seconds apart.

| UTC | Ethereum block | RLUSD per share |
|---|---:|---:|
| 2026-10-01 12:34:35 | [26,097,498](https://etherscan.io/block/26097498) | 1.013103956984974783 |
| 2026-12-30 12:34:35 | [26,743,149](https://etherscan.io/block/26743149) | 1.019443572862751113 |

The endpoint return is the final value divided by the initial value, less one. This check measures vault accounting in RLUSD. It excludes USD price changes, gas, individual wallet cash flows and the cost of exiting a particular position.

## Why the rules flag the vault

At the starting block, the vault supplied 219,985,383.60 RLUSD to the kBTC-backed market out of 386,534,613.31 RLUSD deployed across ten listed markets. The [allocation calculation](https://github.com/rav11l/cace-bench/blob/6e2b8eac9f779d494344234183657c61661fb97f/tools/snapshot_p01.py#L193-L221) excludes idle assets. The resulting **56.91%** exceeds the [25% limit](https://github.com/rav11l/cace-bench/blob/6e2b8eac9f779d494344234183657c61661fb97f/tools/reconstruct_historical.py#L38). With complete allocation data, [the rule](https://github.com/rav11l/cace-bench/blob/6e2b8eac9f779d494344234183657c61661fb97f/defi_track.py#L87-L102) immediately returns FLAG (NO-GO). The replay needs only this breach to reproduce NO-GO. The disclosed record contains 253 evidence capsules, correcting the count of 249 in the original announcement.

## Checks across the interval

From block 26,097,499 through 26,743,149 inclusive, **none of 6,145 AccrueInterest events** reported a decline in total assets. The vault emitted **2,641 Deposit** and **3,090 Withdraw** events, including [this withdrawal in block 26,742,532](https://etherscan.io/tx/0x635c8a0d611923aadd63bf92742bb6ae1e29ca2d0767daadb779e2a7de66882a). The stored asset balance reconciles between consecutive accruals. Opening share supply plus deposits and fee shares less shares burned on withdrawal matches closing supply exactly.

These observations cannot exclude unsuccessful withdrawal attempts, temporary illiquidity or [unrealised bad debt](https://docs.morpho.org/curate/tutorials-v2/bad-debt/). NO-GO is a risk decision. One case cannot establish a false-positive rate.

## Reproduce the observation

Set `RPC_ETHEREUM` to an archive endpoint supporting historical `eth_call` and `eth_getLogs`. From the repository root run `python results/defi/P01/replay.py`. The optional argument sets the log query span in blocks (default 10,000). The [script](replay.py) compares its result against [result.json](result.json) and exits with an error on divergence. The event digest covers ordered block numbers, log indices, transaction hashes, event names and integer data fields.

MEV Blocker and the public Blast endpoint returned identical boundary share values and starting allocation data. The interval logs came from MEV Blocker. A separate dRPC receipt confirmed the last withdrawal. Block and transaction links above are explorer references.

To verify the separate commitment from the repository root, run the following Python code. The digest covers the original record. The realized outcome is stored separately.

```python
import json
from pathlib import Path

from prereg import digest

base = Path("data/prospective")
record = json.loads((base / "revealed/P01.json").read_text(encoding="utf-8"))["record"]
entries = (base / "ledger.jsonl").read_text(encoding="utf-8").splitlines()
ledger = {e["id"]: e["sha256"] for e in map(json.loads, filter(str.strip, entries))}
assert record["id"] == "P01"
assert digest(record) == record["commitment"] == ledger["P01"]
print("P01 commitment verified")
```
