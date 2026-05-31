# Sybil Attack Detection in VANETs

A Python simulation of a **Vehicular Ad-hoc Network (VANET)** that detects Sybil attacks using two complementary defences:

1. **Proof-of-Work (PoW)** — every node must solve a computational puzzle tied to its identity before peers will trust it. A single attacker device that tries to maintain N fake identities must solve N puzzles simultaneously, making large-scale Sybil attacks computationally expensive.
2. **Location Verification** — a node's claimed GPS position is cross-checked against RSS (Received Signal Strength) distance estimates from its neighbours. Multiple neighbours that disagree with a claimed position, or multiple identities clustered at the same physical location, trigger a Sybil flag.

---

## Table of Contents

- [Background](#background)
- [Architecture](#architecture)
- [Project Structure](#project-structure)
- [Installation](#installation)
- [Usage](#usage)
- [Configuration](#configuration)
- [How It Works](#how-it-works)
- [Detection Performance](#detection-performance)
- [Running Tests](#running-tests)
- [Contributing](#contributing)
- [License](#license)

---

## Background

A **Sybil attack** occurs when a malicious entity creates multiple fake identities (Sybil nodes) to gain disproportionate influence in a distributed network. In VANETs, where vehicles exchange safety-critical messages (collision warnings, traffic alerts), Sybil nodes can:

- Falsify traffic conditions to cause congestion or accidents.
- Overwhelm legitimate nodes with false messages.
- Manipulate cooperative decision-making protocols.

This project implements and evaluates a hybrid detection scheme combining cryptographic identity anchoring (PoW) with physical-layer position validation (RSS-based location verification).

---

## Architecture

```
┌──────────────────────────────────────────────────────┐
│                   VANETSimulation                    │
│                                                      │
│  ┌─────────────┐   ┌─────────────┐   ┌───────────┐  │
│  │ VANETNode   │   │ VANETNode   │   │ VANETNode │  │
│  │ (legitimate)│   │ (legitimate)│   │  (Sybil)  │  │
│  └──────┬──────┘   └──────┬──────┘   └─────┬─────┘  │
│         │                 │                │         │
│         └────────beacon───┴────────────────┘         │
│                           │                          │
│              ┌────────────▼──────────────┐           │
│              │       SybilDetector       │           │
│              │                           │           │
│              │  ┌──────────────────────┐ │           │
│              │  │   ProofOfWork check  │ │           │
│              │  └──────────────────────┘ │           │
│              │  ┌──────────────────────┐ │           │
│              │  │ LocationVerifier     │ │           │
│              │  │  - RSS estimation    │ │           │
│              │  │  - Colocation check  │ │           │
│              │  └──────────────────────┘ │           │
│              └───────────────────────────┘           │
└──────────────────────────────────────────────────────┘
```

---

## Project Structure

```
Sybil-Attack-Detection-VANETs/
├── main.py                      # CLI entry point
├── requirements.txt             # Python dependencies
│
├── src/
│   ├── __init__.py
│   ├── vanet_node.py            # Vehicle node model (position, movement, beacons)
│   ├── proof_of_work.py         # SHA-256 based PoW puzzle
│   ├── location_verification.py # RSS distance estimation + co-location clustering
│   ├── sybil_detector.py        # Combined detection pipeline + metrics
│   └── simulation.py            # VANET orchestration and reporting
│
├── tests/
│   ├── __init__.py
│   ├── test_pow.py              # Unit tests for ProofOfWork
│   ├── test_location.py         # Unit tests for LocationVerifier
│   └── test_detection.py        # Integration tests for SybilDetector & Simulation
│
├── results/                     # Output directory for simulation reports
│
└── Documentation/
    └── report.md                # Detailed technical report
```

---

## Installation

**Requirements:** Python 3.9+

```bash
# Clone the repository
git clone https://github.com/your-username/Sybil-Attack-Detection-VANETs.git
cd Sybil-Attack-Detection-VANETs

# (Optional) create and activate a virtual environment
python -m venv venv
# Windows:
venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

---

## Usage

### Run with defaults

```bash
python main.py
```

### Custom parameters

```bash
python main.py --legitimate 30 --attackers 5 --identities 4 --steps 20 --difficulty 3 --seed 42
```

### Example output

```
============================================================
  VANET Sybil Attack Detection Simulation
============================================================
  Nodes: 29 total
    Legitimate : 20
    Sybil      : 9
  Steps: 10  |  dt: 1s
============================================================

  Step   1/10 — nodes simulated.
  ...
  Step  10/10 — nodes simulated.

  Running Sybil detection...

============================================================
  Detection Results
============================================================
  [LEGIT] Node a1b2c3d4 => TRUSTED  | PoW:OK  | Loc:OK  | Cluster:N
  [SYBIL] Node e5f6g7h8 => DETECTED | PoW:OK  | Loc:FAIL | Cluster:Y
  ...
============================================================
  Performance Metrics
============================================================
  True  Positives  : 9
  False Positives  : 0
  False Negatives  : 0
  Precision        : 100.00%
  Recall           : 100.00%
  F1 Score         : 100.00%
  Detection time   : 0.0031s
============================================================
```

---

## Configuration

| Argument | Default | Description |
|---|---|---|
| `--legitimate` | 20 | Number of legitimate vehicle nodes |
| `--attackers` | 3 | Number of Sybil attacker devices |
| `--identities` | 3 | Fake identities per attacker |
| `--steps` | 10 | Simulation time steps |
| `--difficulty` | 3 | PoW difficulty (leading zero bits: 1–8) |
| `--seed` | None | Random seed for reproducibility |

---

## How It Works

### 1. Network Initialisation

The simulation creates a 1000 × 1000 m² area populated with:
- **Legitimate nodes** — random positions, random speed (10–30 m/s), random heading.
- **Sybil nodes** — clustered within 5 m of the attacker's hardware position, each with a forged identity.

All nodes solve a PoW puzzle at join time (`pow_nonce`, `pow_hash` are stored on the node object).

### 2. Movement Model

Each time step, nodes advance using a simplified waypoint model:

```
x += speed * cos(direction) * dt
y += speed * sin(direction) * dt
```

Positions are clamped to the simulation area. Neighbour lists are refreshed each step based on a 150 m transmission range.

### 3. Proof-of-Work Verification

The detector calls `ProofOfWork.verify(node_id, nonce, hash)` for every beacon. The expected condition is:

```
SHA256(node_id + str(nonce)).startswith("0" * difficulty)
```

A missing or invalid PoW immediately flags the node as Sybil.

### 4. RSS-Based Location Verification

For each node, a set of neighbours act as verifiers. Each verifier:
1. Measures the RSS from the node (simulated using the log-distance path loss model with Gaussian noise).
2. Converts RSS → estimated distance.
3. Compares the estimated distance to the claimed distance derived from the node's beacon position.

If the majority of verifiers (≥50%) find the error exceeds `distance_tolerance` (default 40 m), the node's position is rejected.

### 5. Co-location Clustering

`LocationVerifier.detect_colocation` scans all active nodes and groups those whose claimed positions fall within `colocation_radius` (default 20 m). Any group of size > 1 is flagged — a physical device cannot occupy multiple distinct network identities from the same location.

### 6. Final Verdict

A node is flagged as Sybil if **any** of the following is true:
- PoW invalid
- Location rejected by neighbours
- Member of a co-location cluster

---

## Detection Performance

Metrics computed after each run:

| Metric | Formula |
|---|---|
| **Precision** | TP / (TP + FP) |
| **Recall** | TP / (TP + FN) |
| **F1 Score** | 2 × Precision × Recall / (Precision + Recall) |

Where TP = correctly detected Sybil, FP = legitimate node wrongly flagged, FN = Sybil node missed.

> **Typical results** (difficulty=3, 20 legitimate + 9 Sybil nodes, seed=42):
> Precision ~100%, Recall ~100%, F1 ~100%

The co-location check is the strongest signal: Sybil identities always cluster together because they share hardware. PoW and RSS checks provide defence-in-depth for edge cases where Sybil nodes are spread across a wider simulated area.

---

## Running Tests

```bash
# Run all tests
pytest

# With coverage report
pytest --cov=src --cov-report=term-missing

# Run a specific test file
pytest tests/test_pow.py -v
```

---

## Contributing

1. Fork the repository.
2. Create a feature branch: `git checkout -b feature/my-feature`
3. Commit your changes: `git commit -m "Add my feature"`
4. Push to the branch: `git push origin feature/my-feature`
5. Open a pull request.

Please ensure all tests pass and add new tests for any new functionality.

---

## License

This project is released under the [MIT License](LICENSE).
