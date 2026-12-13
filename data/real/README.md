# Real applicants: Statlog (German Credit Data)

`german.data` is the original file of the Statlog (German Credit Data) set:
1,000 credit applications, 20 attributes and the realised outcome (1 = good, 2 = bad).

- Source: Hofmann, H. (1994). *Statlog (German Credit Data)* [Dataset]. UCI Machine
  Learning Repository. https://doi.org/10.24432/C5NC77
- Licence: CC BY 4.0. Redistributed here unchanged.
- SHA-256: `b21f3d81db8071257d5ff1deaeba1fd4303b62712e6fcc9715c7a86202cb5871`
  (79,793 bytes; checked by `evolve_real.py` at load time).

Attributes used by `evolve_real.py`: 2 (duration), 4 (purpose), 5 (credit amount),
6 (savings), 9 (literal code groups only), 10 (other debtors/guarantors),
13 (age), 21 (outcome, reported only).

## Correction to v0.7.0 · 13 December 2026

The ninth field in the original Statlog file combines personal status and sex.
One category combines single men with non-single women. Sex cannot be recovered
from this field. See [Grömping (2019), Report 4/2019](https://www1.bht-berlin.de/FB_II/reports/Report-2019-004.pdf)
and the [UCI South German Credit documentation](https://archive.ics.uci.edu/dataset/573/south%2Bgerman%2Bcredit%2Bupdate).
We keep the original Statlog rows and use literal code groups throughout.

| Legacy key in archived cells | Current key | Definition | Applications |
|---|---|---|---:|
| `female` | `a9_eq_92` | A9 equals A92 | 310 |
| `male` | `a9_other` | A9 equals A91, A93 or A94 in this file | 690 |

The two legacy keys are withdrawn as demographic labels. The reported +2.3 pp
is the mean excess false-positive gap for A92 minus other codes relative to the
oracle, for the gated dual loop in the ten scope-high runs. The corresponding
under-25 versus 25+ gap is +4.2 pp. Neither estimate identifies a sex disparity.
Age comes from attribute 13. These are descriptive comparisons within the simulation.
Repeated draws and runs reuse applicants, so pooled Wilson intervals do not
capture uncertainty across independent populations.

The archived `cell-*.json.gz` files retain their original keys for reproducibility.
The table and LaTeX generators translate them on read. New runs write the current
keys directly. Group membership, numerical results, gate decisions and raw data
are unchanged. To update LaTeX sources, replace `\rfemale` with `\rANineEq`
and the `fem` stem in `\rshfemfpmean`, `\rshfemfpmax` and `\rngfemmissmax`
with `ANine`. Label these columns “A92 vs other A9 codes”.
