# Networked control and discrete mathematics

[中文](README.md) · [Research briefs (PDF, Chinese)](research-brief.pdf) · [Manuscripts](PAPERS.md) · [Replication](REPRODUCE.md) · [Checks performed](VERIFICATION.md#english-summary) · [Data](DATA.md) · [BibTeX](CITATION.bib)

This repository presents research on synchronized robot identification, coordination under communication constraints, switched systems and discrete mathematics. It studies fundamental trade-offs between control performance and the resources used for communication, torque updates and scheduling, with proofs, algorithms and reproducible computational evidence.

**7 research projects · 14 research manuscripts · 26 PDFs and 322 pages in the released manuscript collection**

## Research overview

### [Briefs for all seven projects (PDF)](research-brief.pdf)

An eight-page Chinese overview: one introductory page and one page per project, covering the research question, principal results, evidence, assumptions and limitations, with links to the manuscripts and replication guides.

[Read online](research-brief.pdf) · [Download PDF](https://github.com/Ilikectrlmusic/math/raw/refs/heads/main/research-brief.pdf) · [Browse all 14 manuscripts](PAPERS.md)

The overview is provided separately and summarizes research release [v2026.12.18](https://github.com/Ilikectrlmusic/math/releases/tag/v2026.12.18). It is not one of the 26 PDFs in that historical release.

### Projects and manuscripts

| Project | Research question | Principal results (within stated assumptions) | Manuscripts and evidence |
|---|---|---|---|
| **[Synchronized robot identification](motion/)** · motion | How can synchronized Euler–Lagrange arms learn parameters and limit torque updates while maintaining velocity and position agreement? | For five two-link arms with ±5% parameter uncertainty, the first 650 ns hold has a robust feasibility certificate; 660 ns cannot be guaranteed. Staged re-estimation passed 64/64 held-out sampled checks; the pooled 140 ns baseline passed 63/64. Seven related studies examine delays, graphs and feedback. | [Manuscript · 17 pp.](motion/motion.pdf) · [Related studies](motion/README.md#七项配套研究) · [Experiments and proofs](motion/) · [Replication](motion/REPRODUCE.md) |
| **[Short-horizon calibration](dwell/)** · dwell | How much can neighbor information reduce peak velocity mismatch under a minimum input dwell time? | At mass ratio 4 and tree depth 1, the no-communication, one-bit and real-valued downward services have peak infima 24/11, 27/13 and 2 respectively. Derives depth-dependent decay and a single-cone optimization reduction. | [Manuscript · 36 pp.](dwell/dwell.pdf) · [140 rational certificates](dwell/results/certificates.csv) · [Replication](dwell/REPRODUCE.md) |
| **[Communication and synchronization graphs](networks/)** · networks | When communication and synchronization graphs differ, which histories must be visible and what limits performance? | On a scalar five-cycle with path communication and a binary entry link, additional downstream precision does not lower the optimal peak once the remaining links reach four symbols. Includes reachability and rank criteria, a joint tree protocol and a five-axis zero-error channel counterexample. | [Manuscript · 37 pp.](networks/networks.pdf) · [Path certificates](networks/results/chain.csv) · [Replication](networks/REPRODUCE.md) |
| **[Three-axis calibration path](relay/)** · relay | Can per-link minimum alphabet sizes for strict improvement be achieved simultaneously? | Individual minima are compatible through four links, but not five. Exactly six coordinatewise minimal five-link allocations are characterized, and the minimum fixed-length cost for a finite path of length $d$ is $3d-1$ bits. The guaranteed improvement in the first construction at mass ratio 4 is extremely small. | [Manuscript · 14 pp.](relay/path.pdf) · [Brief](relay/brief.pdf) · [Proof audit](relay/audit.pdf) · [141 formula certificates](relay/results/proofs.csv) · [Replication](relay/REPRODUCE.md) |
| **[Switched inertial networks](inertial/)** · inertial | How much transient amplification is required when a scheduler approaches the minimum intervention budget? | For the specified second-order network and spectral band, $\log G_{\min}(\delta)=\kappa_G/\delta+O(1)$ as the excess weighted budget tends to zero. Provides an interval certificate for the leading coefficient and arithmetic conditions for finite-state controllers. | [English manuscript · 8 pp.](inertial/deliverables/00_IEEE_Manuscript.pdf) · [Chinese brief](inertial/deliverables/01_研究成果简报.pdf) · [Interval certificate](inertial/results/certified.json) · [Replication](inertial/REPRODUCE.md) |
| **[Minimal intervention in switched systems](universal/)** · universal | How are minimal interventions under transient constraints related to transitions between critical phases? | In the constructed $2k$-phase family, restricting optimization to two phases raises the leading coefficient from $1/6$ to $k/6$. Develops a variational law for ordered history dynamics, finite-budget bounds and a computational limit for general matrices. | [English manuscript · 10 pp.](universal/deliverables/00_IEEE_Manuscript.pdf) · [Chinese brief](universal/deliverables/01_研究成果简报.pdf) · [Integer checks](universal/results/oracle.csv) · [Replication](universal/REPRODUCE.md) |
| **[Comparison profiles of linear orders](orders/)** · orders | How many distinct pairwise comparison records can a family of linear orders produce? | For $m$ objects and $p$ linear orders the finite maximum is $\min\lbrace m(m-1),2^p\rbrace$. Also treats separation and topological density for infinite sets, addressing questions raised in [2021](https://arxiv.org/abs/2104.00292). Main finite and infinite statements have Lean 4 proofs; the further prescribed-order-type classification is not fully formalized. | [English manuscript · 7 pp.](orders/profiles.pdf) · [Lean 4 project](orders/formal/README.md) · [Axiom report](orders/formal/axioms.log) · [Replication](orders/REPRODUCE.md) |

The synchronized robot identification series has eight manuscripts. Its seven companion studies concern [neighbor communication](motion/network/), [one-way delay](motion/latency/), [round trips](motion/roundtrip/), [causal ordering](motion/causal/), [synchronization graphs](motion/topology/), [feedback batches](motion/pressure/) and [path schedules](motion/chain/). See the [manuscript catalog](PAPERS.md#机械臂同步辨识系列) for each paper and replication guide.

## Downloads and replication

| Resource | Contents |
|---|---|
| [Released manuscript collection · 10.2 MiB](https://github.com/Ilikectrlmusic/math/releases/download/v2026.12.18/math-papers.zip) | 26 PDFs (322 pages), citations, and an interactive five-link capacity example. Extract and open `index.html` for offline reading. |
| [Released source ZIP](https://github.com/Ilikectrlmusic/math/archive/refs/tags/v2026.12.18.zip) | Proofs, code, certificates and reference results; no Git history required. |
| [Data and individual downloads](DATA.md#english-quick-start) | Raw robot trajectories, additional LRAT proofs, checksums and known data gaps. |
| [Project-level replication guides](REPRODUCE.md) | Dependencies, commands, enumeration, numerical reruns, Lean and typesetting. |
| [Verification performed](VERIFICATION.md#english-summary) | Scope and results of reruns, consistency checks, and remaining limitations. |
| [BibTeX](CITATION.bib) · [Release v2026.12.18](https://github.com/Ilikectrlmusic/math/releases/tag/v2026.12.18) | Versioned manuscript citations. When citing results, include assumptions and the relevant table row. |

### Quick offline checks

From the extracted source root on Linux or WSL, run with Python 3.12, Bash, GNU Coreutils and diffutils. No additional data or third-party Python packages are needed for this step.

~~~bash
bash tools/check.sh
~~~

The command checks distribution files, the manuscript catalog, links and selected exact certificates and comparisons. Its final line should be `Offline checks passed.`. See the [replication index](REPRODUCE.md) for the full reruns and formal proof checks; a successful quick check is not an independent validation of every theorem.

## Research status and scope

All work is AI-assisted research in draft form, with no independent peer review or hardware validation. Journal templates imply no submission or acceptance. Mathematical and numerical claims apply only under their stated models and assumptions.

- **Theory and simulation:** A worst-case guarantee, improvement over no communication and a sample-average outcome are different quantities. See the [negative results](dwell/research_notes/failures.md) and [paired two-graph experiments](networks/results/refinement.csv).
- **Formal checking:** The [linear-order statements](orders/formal/README.md) and [local relay lemmas and proof replays](relay/REPRODUCE.md) document the formal scope; the reduction from physical models to discrete problems still needs independent review.
- **Data provenance:** The [pressure trajectories](motion/pressure/REPRODUCE.md#数据恢复与清洁复跑) were rerun from saved seeds after 184 archives were found unreadable. The [F8 note](motion/chain/notes/finite.md) was reconstructed from surviving code and data after its original text was lost.
