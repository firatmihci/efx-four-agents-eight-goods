# EFX allocations exist for four agents and eight additive goods: an independent computer-assisted verification

**Fırat Mıhcı** · Mihci AI Studios LLC  
**AI co-author of the repository** · Anthropic Claude

[Read the paper (PDF)](Mihci-EFX-Four-Agents-Eight-Goods.pdf) · [LaTeX source](main.tex) · [Search code](code/cegar_par.py) · [Final constraint lists](data-lists.zip) · [Search log](logs/par_n4m8.out) · [Re-check log](logs/recheck_n4m8.out)

This repository contains a computer-assisted verification that every instance with **4 agents, 8 indivisible goods and additive nonnegative valuations** has a complete EFX allocation, in the strong form where removing *any* good from another agent's bundle, zero-valued goods included, must remove envy. The question is [ProofAtlas 411](https://www.proofatlas.ai/open-problems/) (Open Problem 2 of [Amanatidis et al.](https://arxiv.org/abs/2208.08782)). This is a research preprint for review. It has not been refereed and no human expert has checked it. No claim of priority is made.

**Priority.** The case (4, 8), and also (4, 9), was proved earlier by [Alkassar, Fouz and Mehlhorn, arXiv:2608.08590](https://arxiv.org/abs/2608.08590) (9 August 2026) with a different certificate method. Our verification was developed before we knew of their work and shares no code with it. Two preprints of December 2026 also contain this case: [Cui, Wang and Wei, arXiv:2612.20620](https://arxiv.org/abs/2612.20620) (n agents, monotone valuations, at most n + 4 goods) and [Li, arXiv:2612.36871](https://arxiv.org/abs/2612.36871) (four additive agents, at most ten goods). Ours is an independent check of (4, 8), not a new theorem. The general additive question stays open.

## What the statement means

Each of four agents values each of eight goods by a nonnegative number; a bundle is worth the sum of its goods. An allocation is EFX if, for all agents i and j and every good g in j's bundle, agent i values its own bundle at least as much as j's bundle without g. Before this size, EFX was known for three additive agents ([Chaudhury, Garg and Mehlhorn](https://arxiv.org/abs/2002.05119)) and for at most n + 3 goods ([Mahara](https://arxiv.org/abs/2107.09901)). A submodular counterexample with three agents and eight goods exists ([Akrami et al.](https://arxiv.org/abs/2604.18216)); no additive one is known.

## How the proof works

1. **Reduction** (written proof, Section 3 of the note). Rows can be scaled to sum 1 (an all-zero row is replaced by a uniform row and then reverted), goods sorted by agent 0's values, and agents 1 to 3 sorted by their value of good 0.
2. **Cubes.** The space splits into 64 cubes by the favourite goods c1 of agent 1 and c2 of agent 2 (ties allowed).
3. **Certificate per cube.** For each cube there is a list S of allocations such that "the profile lies in the cube and no allocation of S is EFX" is unsatisfiable in linear real arithmetic. Then every profile in the cube has an EFX allocation in S.
4. **Finding the lists.** A counterexample-guided loop: z3 proposes a profile that defeats every allocation in S; a C program enumerates all 4^8 = 65,536 allocations under it; the EFX ones are added to S. Floating point only chooses which allocations to add; an exact integer enumeration takes over when the float pass finds nothing new. The loop ends with UNSAT or with an exactly verified counterexample. None arose.

The search is not part of the proof. The proof is the 64 lists in [data-lists.zip](data-lists.zip) (unpack with `unzip data-lists.zip -d data`) and the 64 UNSAT verdicts on the formulas built from them.

## Results

| n | m | cubes | allocations in lists | largest list | rounds | wall time |
|---|---|---|---|---|---|---|
| 2 | 5 | 1 | 15 | 15 | 3 | under 1 s |
| 3 | 6 | 36 | 2,622 | 124 | 64 | 1 s |
| 4 | 7 | 49 | 41,419 | 1,217 | 573 | 36 s |
| **4** | **8** | **64** | **173,736** | **4,782** | **2,642** | **16,242 s** |

Every cube ended UNSAT. The three smaller sizes have known answers and serve as validation. z3 5.5.0, ten workers, batch 256, Apple M4 Pro (12 cores), macOS 26.4. The slowest (4, 8) cube is (0, 0), where agents 0, 1 and 2 share their top good.

| Check | Size | Outcome | Log |
|---|---|---|---|
| Re-solve each final list from scratch with z3's default solver (`recheck.py`) | (4, 8) | 64/64 unsat, 131 to 5,014 s per cube, about 84 min wall | [recheck_n4m8.out](logs/recheck_n4m8.out) |
| Same | (4, 7) | 49/49 unsat | [recheck_n4m7.out](logs/recheck_n4m7.out) |
| Separately written SMT-LIB encoder, z3 4.16.0 binary, with negative controls (`smt2_check.py`) | (4, 7) | 49/49 unsat, 98/98 controls sat | [smt2_n4m7.out](logs/smt2_n4m7.out) |
| Solver-free spot check: random profiles must find an EFX allocation in their cube's list (`spotcheck.py`) | (4, 8) | 60,000 profiles, 0 failures; control with lists cut to 20 entries: 2,799 of 3,000 fail | [spotcheck_n4m8.out](logs/spotcheck_n4m8.out), [spotcheck_control.out](logs/spotcheck_control.out) |
| C checker against exact Python count (`xcheck.py`) | (4, 8) | 20/20 random matrices agree | [efxcheck_crosscheck.out](logs/efxcheck_crosscheck.out) |
| Fresh re-run of the search | (3, 6), (4, 7) | all cubes UNSAT, lists differ slightly (z3 timing) | [rerun_n3m6.out](logs/rerun_n3m6.out), [rerun_n4m7.out](logs/rerun_n4m7.out) |

The SMT-LIB pass was not run on (4, 8) because of its cost (hours); the command is below.

## Reproduction

Needs Python 3 and a C compiler. From the repository root:

```sh
python3 -m venv .venv
. .venv/bin/activate
pip install z3-solver
cd code
cc -O2 -o efxcheck efxcheck.c
```

**Re-solve the published lists** (about 85 minutes on 10 workers, set by the slowest cube (0, 0)):

```sh
python recheck.py 4 8 10 ../data
```

Expected: 64 lines such as `n4m8_c3_5 unsat constraints=2103 t=131s`, every one with `unsat`, then `RECHECK DONE`. The constraint counts must match [logs/recheck_n4m8.out](logs/recheck_n4m8.out); times vary.

**Run the full search from scratch** (about 4.5 hours on 10 workers; writes resumable state to `code/state/`):

```sh
python cegar_par.py 4 8 10 256
python recheck.py 4 8 10
```

Expected: 64 lines such as `[619s] 1/64 n4m8_c0_4: UNSAT constraints=3138 iters=58 t=619s`, then `ALL DONE`. A cube that ends in `CANDIDATE` would mean a counterexample, written to `candidate_n4m8_c*.json` and checkable with `python verify_exact.py <file>` (prints the exact number of EFX allocations; 0 means a genuine counterexample). The lists and counts will differ from ours because z3's models depend on timing; the verdicts should not. The second command re-checks the new lists in `code/state/`.

**Short checks** (seconds to a few minutes):

```sh
python cegar_par.py 3 6 10 256                       # 36 cubes UNSAT, about 1 s
python cegar_par.py 4 7 10 256                       # 49 cubes UNSAT, under a minute
python recheck.py 4 7 10 ../data                     # 49 x unsat
python smt2_check.py 4 7 ../data "$(which z3)" --controls   # needs a z3 binary on PATH; 49 x unsat, about 20 min in one process
python spotcheck.py 4 8 ../data 60000 7              # profiles=60000 ... failures=0, about 35 s
python xcheck.py                                     # mismatches 0
```

`smt2_check.py` takes an optional list of cubes (`3,5 5,3`), so it can be split over processes, for example with `xargs -P`; the (4, 7) log was produced that way in about 4 minutes. It writes temporary `.smt2` files to the folder in `SMT2_TMP` (default: the current folder) and deletes them. The (4, 8) version of this pass is `python smt2_check.py 4 8 ../data "$(which z3)"` and was not run here.

Note that `cegar_par.py` resumes from `code/state/`; delete that folder to search again from scratch.

## Files

| Path | Content |
|---|---|
| [main.tex](main.tex) | The note (compile with `tectonic main.tex`) |
| [code/efxcheck.c](code/efxcheck.c) | Enumerates all n^m allocations in double precision and prints EFX ones (with a 1e-12 tolerance that can only over-report) |
| [code/cegar_par.py](code/cegar_par.py) | The complete counterexample-guided search: normalization, symmetry breaking, 64 cubes, exact fallback, resumable state |
| [code/recheck.py](code/recheck.py) | Re-solves each cube's final list once with z3's default solver |
| [code/smt2_check.py](code/smt2_check.py) | Separately written SMT-LIB 2 encoder for an external z3 binary, with negative controls |
| [code/spotcheck.py](code/spotcheck.py) | Solver-free random check of the lists in exact integer arithmetic |
| [code/verify_exact.py](code/verify_exact.py) | Exact rational count of EFX allocations for a candidate counterexample |
| [code/xcheck.py](code/xcheck.py) | Cross-check of `efxcheck` against an exact count (run from `code/` after compiling) |
| [code/earlier/](code/earlier/) | Earlier single-solver versions (`cegar.py`, `cegar_lra.py`), the first local search (`efxsearch.c`) and its checker (`verify.py`); kept as a record. `cegar.py` and `cegar_lra.py` append to a `logs/` folder beside them and need `efxcheck` there |
| [data-lists.zip](data-lists.zip) | Final lists (unpack with `unzip data-lists.zip -d data`): `n4m8_c<c1>_<c2>.allocs` (one allocation per line, digit g = owner of good g) and `.status` (verdict, list size, rounds, time) for all 64 cubes; also the (3, 6) and (4, 7) lists |
| [logs/](logs/) | Search, re-check and validation logs listed above |

**Changes to the original scripts.** `recheck.py` gained an optional fourth argument, the folder of lists (default `state/` beside the script, as before), so that it can read `../data`. No other script was changed. `smt2_check.py`, `spotcheck.py` and `xcheck.py` were written for this repository.

## Limitations

- The verdicts come from z3 (5.5.0, and 4.16.0 for the (4, 7) SMT-LIB pass). No second independent solver was run and no proof object was produced; a bug shared by both z3 versions could invalidate the result.
- The Python code that turns lists into formulas is trusted. The reduction lemmas have short written proofs, not formalised.
- The result covers (4, 8) only, which is already contained in Alkassar, Fouz and Mehlhorn. It does not resolve ProofAtlas 411.

## Contributions

Fırat Mıhcı selected the problem, set the direction of the work and its mathematical architecture, and directed the verification, which was carried out with the SMT solver z3 and by AI checks. Anthropic Claude developed the reduction argument, designed and ran the search, checked it, did the literature search and drafted the note. The AI credit here records the development process. The manuscript credits the tool in a disclosure and identifies the human author separately.
