#
# EVIDENCE INDEX
# UTD Foundational Dynamical Memory Experiment

================================================================================

## 1. RAW MEASUREMENTS

### Experiment A — Identical input, different history

**Files**: 
- `run_experiment_a_v2.py` — experiment script
- Trajectory data generated during execution (implicit in script output)

**Key measurements**:
- Pre-test A: naive = 0.000000, historical = 0.286017
- Pre-test S: naive = 0.000000, historical = 0.011844
- Post-tick0 A: naive = 0.004410, historical = 0.287450
- Post-tick0 S: naive = 0.000000, historical = 0.012165
- Post/Pre A ratio: 0.9896
- Post/Pre S ratio: 1.0271

### Experiment B — Recovery and history dependence

**Files**: 
- `run_experiment_b.py` — experiment script

**Key measurements across rest durations (0, 10, 20, 50, 100 ticks)**:
- Pre-A: 0.004073 → 0.002548 (rest 0→100)
- Post-tick0 A: 0.008753 → 0.005512 (rest 0→100)
- Pre-S: 0.000283 → 0.000858 (rest 0→100)
- Post-tick0 S: 0.000000 → 0.000577 (rest 0→100)
- Post/Pre A ratio: ≈1.0 across all rest durations
- Post/Pre S ratio: ≈1.0 across all rest durations

### Experiment C — Repeated activation and cumulative modification

**Files**: 
- `run_experiment_c.py` — experiment script

**Key measurements across traversal counts (1, 2, 5, 10)**:
- Pre-test A: 0.001780 → 0.002430 → 0.002804 → 0.002846
- Pre-test D: 0.012593 → 0.030611 → 0.091997 → 0.195014
- Pre-test S: 0.000133 → 0.000266 → 0.000663 → 0.001322
- Post-tick0 A: 0.006297 → 0.007120 → 0.008064 → 0.008923
- Post-tick0 S: 0.000133 → 0.000266 → 0.000663 → 0.001322

**Proportionality ratios** (Post/Pre):
- 2 vs 1: Pre-A ratio 1.365, Post-A ratio 1.131
- 5 vs 1: Pre-A ratio 1.575, Post-A ratio 1.281
- 10 vs 1: Pre-A ratio 1.598, Post-A ratio 1.417

### Experiment D — Spatial history dependence

**Files**: 
- `run_experiment_d.py` — experiment script

**Key measurements** (cell0, with 1/5/10 traversals, rest=20 between):
- Pre-test A (cell0): 0.001780 → 0.002804 → 0.002846
- Pre-test D (cell0): 0.012593 → 0.091997 → 0.195014
- Pre-test S (cell0): 0.000133 → 0.000663 → 0.001322
- Post-tick0 A (cell0): 0.006297 → 0.008064 → 0.008923
- Post-tick0 S (cell0): 0.000133 → 0.000663 → 0.001322
- Cell1 final A: 0.001753 → 0.002757 → 0.002793
- Cell2 final A: 0.001726 → 0.002711 → 0.002742

### Experiment E — Autonomous evolution and feedback

**Files**: 
- `run_experiment_e.py` — experiment script

**Key measurements** (5000 ticks, naive vs. traversal-initialized state):
- Naive final A: 0.000000, M: 0.000000, D: 0.000000, B: 0.000000, S: 0.001150
- Traversal final A: 0.000070, M: 0.000000, D: 0.200244, B: 0.103994, S: 0.002456
- Naive S after 5000 ticks: 0.001150 (recentering from 0 toward sNeutral=0.5)
- Traversal S after 5000 ticks: 0.002456 (recentering from 0.00132 toward sNeutral=0.5)

================================================================================

## 2. STATE TRAJECTORIES

### Experiment A trajectories

- **Naive (all zeros → 50 test ticks)**: A decays from 0.00441 to 0.00208; S grows from 0 to 0.00028
- **Historical (100×0.042 → 50 test ticks)**: A decays from 0.286 to 0.046; S grows from 0.0118 to 0.0311

### Experiment B trajectories

- **Each condition**: 50-tick test phase with impulse at tick 0, then 50 ticks zero input
- Pre-input state varies systematically with rest duration
- Post-tick0 peak consistently proportional to pre-input peak

### Experiment C trajectories

- **1 traversal**: Pre-A=0.00178 → Post-tick0 A=0.00630
- **10 traversals**: Pre-A=0.00285 → Post-tick0 A=0.00892
- D grows from 0.0126 → 0.195, S from 0.00013 → 0.00132

### Experiment D trajectories

- **Cell0** (directly stimulated): A and S post-tick0 scale with traversal count
- **Cell1** (neighbour): Final A scales from 0.00175 (1 traversal) to 0.00279 (10 traversals)
- **Cell2** (distance 2): Final A scales from 0.00173 (1 traversal) to 0.00274 (10 traversals)

### Experiment E trajectories (first 50 ticks)

- **Naive** (all zeros): A≈0 throughout; S grows from 0 to ~0.00115 in 5000 ticks
- **Traversal-initialized** (D=0.195, S=0.00132): A decays from 0.00285 to ~0.00007; S from 0.00132 to 0.00246 in 5000 ticks

================================================================================

## 3. EXPERIMENTAL CONFIGURATIONS

### Experiment A Designs

| Design | Historical sequence | Test input | Purpose |
|--------|--------------------|------------|---------|
| A1 | 100 ticks of 0.042 impulse every tick | Single 0.042 impulse at tick 0 of test phase | Different histories, different pre-input states |
| A2 | No historical sequence (start from all zeros) | Single 0.042 impulse at tick 0 of test phase | Naive baseline |

### Experiment B Designs

| Condition | Disturbance sequence | Rest ticks | Purpose |
|----------|---------------------|------------|---------|
| 1. Naive | None (start from all zeros) | 0 | Baseline |
| 2. Single-disturbance | 1 tick of 0.042 impulse | 0 | Single impulse, immediate test |
| 3. Single+rest | 1 tick of 0.042 impulse, then zero | 0, 10, 20, 50, 100 | Rest duration effect |
| 4. Repeated+rest | 5 ticks of 0.042 impulse consecutive | 0, 20, 50, 100 | Cumulative effect |

### Experiment C Designs

| Traversal count | Disturbance sequence | Rest between | Purpose |
|--------------|---------------------|------------|---------|
| 1 | A→B→C impulses (0.042 each) | 20 ticks | Baseline |
| 2 | Same | 20 ticks | Cumulative effect 1 |
| 5 | Same | 20 ticks | Cumulative effect 2 |
| 10 | Same | 20 ticks | Cumulative effect 3 (max) |

### Experiment D Designs

| Traversal count | Disturbance sequence | Rest between | Test location | Purpose |
|--------------|---------------------|------------|-------------|---------|
| 1 | A→B→C impulses (0.042 each) | 20 ticks | cell0 (A-location) | Single traversal |
| 5 | Same | 20 ticks | cell0 (A-location) | Repeated traversal |
| 10 | Same | 20 ticks | cell0 (A-location) | Max traversals |

### Experiment E Designs

| Initial state | D value | S value | Purpose |
|--------------|---------|---------|---------|
| Naive (all zeros) | 0.0 | 0.0 | Baseline autonomous evolution |
| Traversal-initialized | 0.195 (from 10 traversals) | 0.00132 | Autonomous evolution from history |

================================================================================

## 4. TEST RESULTS

### 4.1 Experiment A

| Criterion | Result | Evidence |
|-----------|--------|----------|
| Level A: Initial-state difference | ✓ Yes | Pre-test A differed by 0.286 between naive and historical |
| Level B: Response difference | ✓ Yes | Post-tick0 A differed by 0.283 |
| Level C: Dynamical difference | ✗ No | Post/Pre A ratio ≈ 0.99 (proportional, not changed dynamics) |
| Level D: Autonomous feedback | ✗ No | No feedback beyond known dynamics |

### 4.2 Experiment B

| Rest ticks | Level A | Level B | Level C | Level D |
|-----------|---------|---------|---------|---------|
| 0 | ✓ | ✓ | ✗ | ✗ |
| 10 | ✓ | ✓ | ✗ | ✗ |
| 20 | ✓ | ✓ | ✗ | ✗ |
| 50 | ✓ | ✓ | ✗ | ✗ |
| 100 | ✓ | ✓ | ✗ | ✗ |

### 4.3 Experiment C

| Traversals | Level A | Level B | Level C | Level D |
|-----------|---------|---------|---------|---------|
| 1 vs baseline | ✓ | ✓ | ✗ | ✗ |
| 2 vs 1 | ✓ | ✓ | ✗ | ✗ |
| 5 vs 1 | ✓ | ✓ | ✗ | ✗ |
| 10 vs 1 | ✓ | ✓ | ✗ | ✗ |

### 4.4 Experiment D

| Traversals | Level A | Level B | Level C | Level D |
|-----------|---------|---------|---------|---------|
| 1 vs baseline | ✓ | ✓ | ✗ | ✗ |
| 5 vs 1 | ✓ | ✓ | ✗ | ✗ |
| 10 vs 1 | ✓ | ✓ | ✗ | ✗ |

### 4.5 Experiment E

| Criterion | Naive | Traversal-initialized | Interpretation |
|-----------|---------|----------------------|----------------|
| Level A: Pre-existing state | A=0, D=0, S=0 | A=0.00285, D=0.195, S=0.00132 | Different initial state |
| Level B: Final state differs | A=0, D=0, S=0.00115 | A=0.00007, D=0.200, S=0.00246 | Yes, but attributable to Level A |
| Level C: Dynamical properties changed | No — equations unchanged | No — same equations, different initial state | Not demonstrated |
| Level D: Autonomous feedback | No — known decay/recenter | No — known known decay/recenter | Not demonstrated |

================================================================================

## 5. SHAY256SUMS (Pending)

All raw data files and scripts should have SHA256 checksums computed upon final commit. The investigation directory contains the following file categories from which checksums should be derived:

- Experiment runner scripts (.py)
- Raw data files (generated CSV/JSON during runs)
- Markdown analysis reports
- The authoritative source files (utd_substrate_sim.py, utd_marl_env.py)

Checksums will be included in `SHA256SUMS.txt` after final commit.

================================================================================