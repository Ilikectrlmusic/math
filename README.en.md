# Networked control and discrete mathematics

[中文](README.md) · [Manuscripts](PAPERS.md) · [Replication](REPRODUCE.md) · [Checks performed](VERIFICATION.md#english-summary) · [Data](DATA.md) · [BibTeX](CITATION.bib) · [Release v2026.12.18](https://github.com/Ilikectrlmusic/math/releases/tag/v2026.12.18)

**Seven projects, fourteen manuscripts.** How much information must devices exchange to stay synchronized? How frequently must a controller act? What happens to transient amplification as the intervention rate approaches its minimum?

- [Download the papers · 10.2 MiB](https://github.com/Ilikectrlmusic/math/releases/download/v2026.12.18/math-papers.zip) and open `index.html` after extraction. The offline collection contains 26 PDFs (322 pages), citations and an interactive example. The order theory and the two switching papers are available in English. The other manuscripts are in Chinese with English abstracts.
- [Download the source ZIP](https://github.com/Ilikectrlmusic/math/archive/refs/tags/v2026.12.18.zip) for code, proofs, checks and reference tables. Pick [individual datasets](DATA.md#english-quick-start) if you need trajectories or a second proof format. Neither download requires Git history.

## Can every link use its smallest alphabet?

Six three-axis units calibrate in sequence. A unit has a shared unknown gain and three independently variable loads. Each link may carry one noiseless symbol. We ask when this reduces the worst adjacent velocity difference over the entire calibration window below the no-communication infimum.

![The five individual minima cannot be used together. Two feasible allocations cost 14 fixed-length bits each.](relay/budgets.svg)

Five links are the first case where the individual optima conflict. Raising the fifth budget from 7 to 8 gives the unique minimum total alphabet size of 32. Keeping the fifth at 7 is possible if the first three budgets are 4, 8 and 8. Both choices use 14 fixed-length bits in total. The [six minimal vectors](relay/README.md) decide feasibility for all five-link budgets.

The result assumes $3<L\leq5$ for the mass ratio, exact local readings and arbitrarily short positive transmission times. The protocol cannot signal through timing or silence. At $L=4$, the guaranteed improvement in the first feasible construction is only about $1.30\times10^{-10}$. The offline reader lets you change all five budgets.

[Brief](relay/brief.pdf) · [Manuscript](relay/path.pdf) · [Proof audit](relay/audit.pdf) · [141 formulas](relay/results/proofs.csv) · [Replication](relay/REPRODUCE.md)

## Results and evidence

| Project | Result within the stated model | Start here |
|---|---|---|
| [Three-axis calibration](relay/) | The individual minima are compatible up to four links. Six minimal allocations describe the first five. Each further link needs at least eight symbols. | [PDF](relay/path.pdf) · [Checks](relay/REPRODUCE.md) |
| [Communication and synchronization graphs](networks/) | On a scalar five-cycle with path communication and a binary entry link, more precision downstream gives no further peak reduction once each remaining link has four symbols. | [PDF](networks/networks.pdf) · [Checks](networks/REPRODUCE.md) |
| [Minimum dwell time](dwell/) | At depth 1 and mass ratio 4, one bit per downward link changes the peak infimum from 24/11 to 27/13. [140 rational certificates](dwell/results/certificates.csv) cover a wider grid. | [PDF](dwell/dwell.pdf) · [Checks](dwell/REPRODUCE.md) |
| [Synchronized identification](motion/) | Staged re-estimation passed all 64 held-out sampled checks for five arms. The pooled 140 ns design passed 63. See [seven related studies](motion/README.md#七项配套研究) on timing, graphs and feedback. | [PDF](motion/motion.pdf) · [Checks](motion/REPRODUCE.md) |
| [Linear orders](orders/) | For $m$ objects and $p$ linear orders, the maximum number of comparison profiles is $\min\lbrace m(m-1),2^p\rbrace$. A [worked example](orders/results/profiles.svg) fills eight missing profiles by adding one object. | [PDF](orders/profiles.pdf) · [Checks](orders/REPRODUCE.md) |
| [Switched systems](universal/) | In a family with $2k$ phases, restricting the choice to two phases raises the leading cost coefficient from $1/6$ to $k/6$. | [PDF](universal/deliverables/00_IEEE_Manuscript.pdf) · [Checks](universal/REPRODUCE.md) |
| [Inertial networks](inertial/) | On the specified spectral band, the log of the minimum gain scales inversely with excess intervention budget. An [interval certificate](inertial/results/certified.json) bounds the coefficient. | [PDF](inertial/deliverables/00_IEEE_Manuscript.pdf) · [Checks](inertial/REPRODUCE.md) |

## Run an offline check

On Linux or WSL, start at the extracted source root with Python 3.12, Bash, GNU Coreutils and diffutils. These commands use the Python standard library. The first budget is infeasible and the second is feasible. The last command checks the distribution and runs selected independent tests.

~~~bash
python3 relay/region.py 4 6 7 7 7
python3 relay/region.py 4 6 7 7 8 --L 4
bash tools/check.sh
~~~

Look for `Offline checks passed.`. The [replication index](REPRODUCE.md) covers complete enumerations, numerical reruns, Lean and typesetting. For citation, include the release, assumptions and the table row that supports the claim.

## Scope

These AI-assisted drafts have had no independent peer review or hardware validation. Journal templates imply no publication status. Simulations use mathematical models and synthetic data. A worst-case guarantee can coexist with [worse average performance](dwell/research_notes/failures.md). The [Lean project](orders/formal/README.md) and the [local relay lemmas](relay/REPRODUCE.md) specify the scope of formal checking.

The [pressure trajectories](motion/pressure/REPRODUCE.md#数据恢复与清洁复跑) were rerun from saved seeds after 184 archives were found unreadable. The [F8 note](motion/chain/notes/finite.md) on the fifteen-unit schedule was reconstructed from surviving code and data. Its original text was lost.
