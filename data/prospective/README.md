# Prospective split

Verdicts issued **before** the outcome exists. The cleanest split in the DeFi track: no
model can have seen how these cases end (METHODOLOGY-DeFi.md §5a).

- `ledger.jsonl` — one public commitment per case: id, chain, T0, horizon, model cutoff,
  SHA-256 of the private record. Appended by `prereg.py commit`; never edited.
- `revealed/<id>.json` — the full record plus the realised outcome, written by
  `prereg.py reveal` after `resolves_on`.
- Private records live **outside the repository** (`--private-dir`). Do not commit them
  before reveal.

The private record carries a random salt, so a short verdict ("NO-GO") cannot be
recovered by hashing candidate answers.

Third-party agents can be registered without disclosing their output or their client's
position until the horizon. Early reveal is possible with `--early` and is flagged in the
revealed file.

## P01 at 90 days

The [original record and outcome](revealed/P01.json) were disclosed on 1 January
2027. The record matches the 1 October ledger entry. The preregistered verdict
was **NO-GO**. A holder of a fixed number of shares gained **0.6258%** in RLUSD
over the 90 days ending on 30 December 2026.

See the [disclosure and liquidity analysis](revealed/P01.md) and the
[independent on-chain replay](../../results/defi/P01/). P01 remains outside
the historical score.
