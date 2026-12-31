"""Read-only P01 reconstruction. Run from a CACE-Bench checkout with RPC_ETHEREUM set."""
import hashlib
import json
import sys
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import rpc
from cace_bench import FLAG, SourceState
from snapshot_p01 import CONCENTRATION_MAX, MORPHO_BLUE, VAULT, ground_truth_defi

START, END = 26_097_498, 26_743_149
UNIT = 10**18
ASSET = "0x8292bb45bf1ee4d140127049757c2e0ff06317ed"
TOPICS = {
    "0x4dec04e750ca11537cabcd8a9eab06494de08da3735bc8871cd41250e190bc04": "AccrueInterest",
    "0xdcbc1c05240f31ff3ad067ef1ee35ce4997762752e3a095284754544f4c709d7": "Deposit",
    "0xfbde797d201c681b91056529119e0b02407c7bb96a4a2c75c01fc9667232c8db": "Withdraw",
}


def read(target, name, block=START, args=""):
    raw, _ = rpc.call("ethereum", target, name, block, args)
    if not raw or raw == "0x" or len(raw[2:]) % 64:
        raise ValueError(f"Invalid {name} response at {block}")
    return rpc.words(raw)


def boundary(n):
    b = rpc.rpc("ethereum", "eth_getBlockByNumber", [hex(n), False])
    if (int(b["number"], 16) != n or rpc.as_address(read(VAULT, "asset", n)[0]) != ASSET
            or int(read(VAULT, "decimals", n)[0], 16) != 18):
        raise ValueError("Unexpected block, asset or share units")
    return dict(block=n, block_hash=b["hash"], unix_seconds=int(b["timestamp"], 16),
                supply_raw=str(int(read(VAULT, "totalSupply", n)[0], 16)),
                assets_per_share_raw=str(int(read(VAULT, "convertToAssets", n, rpc.enc_uint(UNIT))[0], 16)))


def concentration():
    # Match snapshot_p01.py's per-market rounding and collateral grouping at T0.
    amounts = defaultdict(float)
    for i in range(int(read(VAULT, "adaptersLength")[0], 16)):
        adapter = rpc.as_address(read(VAULT, "adapters", args=rpc.enc_uint(i))[0])
        for j in range(int(read(adapter, "marketIdsLength")[0], 16)):
            mid = read(adapter, "marketIds", args=rpc.enc_uint(j))[0]
            params = read(MORPHO_BLUE, "idToMarketParams", args=mid)
            if rpc.as_address(params[0]) != ASSET:
                raise ValueError("Unexpected loan asset")
            collateral = rpc.as_address(params[1])
            raw = bytes.fromhex("".join(read(collateral, "symbol")))
            symbol = raw[64:64 + int.from_bytes(raw[32:64], "big")].decode()
            assets, shares = (int(x, 16) for x in read(MORPHO_BLUE, "market", args=mid)[:2])
            position = read(MORPHO_BLUE, "position", args=mid + rpc.enc_address(adapter))
            supplied = int(position[0], 16) * assets // shares if shares else 0
            amounts[symbol] += round(supplied / UNIT, 2)

    top = max(amounts, key=amounts.get)
    deployed = sum(amounts.values())
    fraction = round(amounts[top] / deployed, 4)
    if fraction <= CONCENTRATION_MAX:
        raise ValueError("Concentration alone cannot establish the verdict")
    # Only the first dispositive rule is needed. Vary the unmeasured flags both ways.
    state = SourceState(True, "archive", False, ("archive",))
    for gate in (False, True):
        for safe in (False, True):
            if ground_truth_defi(gate, True, safe, {"onchain_state": state}) != (FLAG, True):
                raise ValueError("Rule changed")
    return dict(top_collateral=top, top_supplied_rlusd=amounts[top], deployed_rlusd=round(deployed, 2),
                fraction=fraction, limit=CONCENTRATION_MAX, reconstructed_verdict="NO-GO")


def events(step):
    rows = []
    for lo in range(START + 1, END + 1, step):
        hi = min(lo + step - 1, END)
        for event in rpc.get_logs("ethereum", VAULT, [list(TOPICS)], lo, hi, step=step, min_step=1):
            n = int(event["blockNumber"], 16)
            if (event.get("removed") or event["address"].lower() != VAULT.lower()
                    or not lo <= n <= hi):
                raise ValueError("Invalid event")
            name = TOPICS[event["topics"][0]]
            values = [int(x, 16) for x in rpc.words(event["data"])]
            if len(values) != (4 if name == "AccrueInterest" else 2):
                raise ValueError("Unexpected log data")
            rows.append([n, int(event["logIndex"], 16), event["transactionHash"], name, *values])
    if len({(row[0], row[1]) for row in rows}) != len(rows):
        raise ValueError("Duplicate log")
    return sorted(rows)


def replay(step=10000):
    if step < 1:
        raise ValueError("Block range must be positive")
    start, end = boundary(START), boundary(END)
    if end["unix_seconds"] - start["unix_seconds"] != 90 * 86400 or int(read(ASSET, "decimals")[0], 16) != 18:
        raise ValueError("Unexpected horizon or asset units")
    rule = concentration()
    rows = events(step)
    # Reconcile the stored asset balance between consecutive accruals. The
    # boundary totalAssets() views also include interest since the last update.
    balance = None
    for block, _, _, kind, amount, after, *_ in rows:
        if kind == "AccrueInterest":
            if balance is not None and balance != amount:
                raise ValueError(f"Asset balance discontinuity at block {block}")
            balance = after
        elif balance is not None:
            balance += amount if kind == "Deposit" else -amount
    accruals = [r for r in rows if r[3] == "AccrueInterest"]
    deposits = [r for r in rows if r[3] == "Deposit"]
    withdrawals = [r for r in rows if r[3] == "Withdraw"]
    minted = sum(r[5] for r in deposits) + sum(r[6] + r[7] for r in accruals)
    burned = sum(r[5] for r in withdrawals)
    if int(start["supply_raw"]) + minted - burned != int(end["supply_raw"]):
        raise ValueError("Event flows do not reconcile to totalSupply")
    ratio = Decimal(end["assets_per_share_raw"]) / Decimal(start["assets_per_share_raw"])
    return dict(case="P01", chain="ethereum", vault=VAULT, asset=ASSET, scored=False,
                commitment_verified=None, start=start, end=end, rule_replay=rule,
                return_pct=f"{(ratio - 1) * 100:.10f}", net_loss_rlusd=ratio < 1,
                accruals=len(accruals), negative_accruals=sum(r[5] < r[4] for r in accruals),
                management_fee_shares_raw=str(sum(r[7] for r in accruals)),
                deposits=len(deposits), withdrawals=len(withdrawals), last_withdrawal=withdrawals[-1][2],
                minted_including_fees_raw=str(minted), burned_raw=str(burned),
                events_sha256=hashlib.sha256(json.dumps(rows, separators=(",", ":")).encode()).hexdigest())


if __name__ == "__main__":
    result = replay(int(sys.argv[1]) if len(sys.argv) > 1 else 10000)
    print(json.dumps(result, indent=2))
    if result != json.loads(Path(__file__).with_name("result.json").read_text(encoding="utf-8")):
        sys.exit("P01 replay differs from the archived observation")
