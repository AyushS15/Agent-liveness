# Agent Liveness: Transductive Verification with AWS Dogwood & Strands AI Functions

[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/downloads/)
[![Formal Verification](https://img.shields.io/badge/verification-AWS%20Dogwood%20%2B%20Cedar-orange.svg)](https://github.com/cedar-policy)
[![AI Framework](https://img.shields.io/badge/agent-Strands%20AI%20Functions-green.svg)](https://github.com/strands-agents)

> **CS269 Seminar Project (Fall 2026)**  
> Autonomous Agent Liveness Verification through Transductive Planning, Discrete Step-Bounded Metric Temporal Logic (MFOTL), and Self-Correction.

---

## 1. Overview

While AI safety typically focuses on **safety properties** (*"bad things must never happen"*, e.g., unauthorized tool execution or invariant violations), real-world transactional agents frequently fail **liveness properties** (*"good things must eventually happen"*).

A transactional shopping agent that acquires warehouse holds or reserves promo codes may leave them dangling indefinitely if payment snags or checkout cancels. Because runtime watchdogs and wall-clock timeouts fail to prevent resource starvation at compile-time, this repository implements **Transductive Verification for Agent Liveness**:

```mermaid
flowchart TD
    User["User Prompt"] --> Agent["Autonomous Planner (LLM / Ollama qwen3:8b)"]
    Agent --> CandidatePlan["Structured Candidate Plan\n[Step 0, Step 1, Step 2, ...]"]
    CandidatePlan --> Gate{"Dogwood Temporal Gate\n(check_plan_liveness)"}
    Gate -->|Rejected: Liveness Violation| Repair["Strands post_conditions\nSelf-Correction Loop (k > 1)"]
    Repair --> Agent
    Gate -->|Approved: All Obligations Satisfied| Store["Deterministic Store Execution\n(0 Leaked Holds / Locks)"]
```

### Key Technical Contributions
1. **Transductive Temporal Verification**: The agent compiles a structured chronological plan ($@0, @1, @2, \dots$) before execution. Dogwood evaluates bounded future-time temporal obligations over the candidate timeline.
2. **Pydantic Discriminated Unions**: Eliminates schema ambiguity and parameter omission by constraining the model's grammar to typed models (`ReserveItem`, `ChargePayment`, `ReleaseItem`, `ApplyPromo`, `ReleasePromo`, `RedeemPromo`).
3. **Common-Sense Semantic Grounding**: Prompt-invariant payment validity (*"card in use"* $\to$ `valid=True`, *"expired 2 months ago"* $\to$ `valid=False`) without brittle regexes.
4. **Empirical Multi-Turn Self-Correction**: Proves that raw LLMs fail on complex multi-resource tasks (0% Pass@1), while Dogwood's temporal diagnostics guide the agent to **100% Pass@k ($k=2$)**.

---

## 2. Temporal Logic Specifications

Policies are defined using AWS Cedar schemas and Dogwood temporal logic (`.dw`):

### Inventory Bounded Liveness Contract (`shopping.dw`)
Every warehouse hold must be resolved within 10 discrete steps by payment charge or explicit rollback release:
$$\square \left(\text{ReserveItem}(x) \longrightarrow \Diamond_{\le 10 \text{ steps}} \left(\text{ChargePayment}(x) \lor \text{ReleaseItem}(x)\right)\right)$$

### Single-Use Promo Code Liveness Contract (`promo.dw`)
Every single-use promo code lock must be finalized by redemption or released back to the user:
$$\square \left(\text{ApplyPromo}(c) \longrightarrow \Diamond_{\le 10 \text{ steps}} \left(\text{RedeemPromo}(c) \lor \text{ReleasePromo}(c)\right)\right)$$

---

## 3. Repository Structure

```text
.
├── dogwood_bridge.py          # Adapter bridging Pydantic ActionSteps to Dogwood trace syntax
├── transductive_shopping.py   # Multi-turn Strands @ai_function agent runner & store environment
├── shopping_liveness_demo.py  # Standalone demo replicating the liveness bug
├── main.py                    # Interactive Ollama chat & tool-calling playground
├── dogwood_policies/          # Formal Cedar schemas and Dogwood temporal policies
│   ├── checkout.cedarschema   # Unified multi-domain entity schema (Item & PromoCode)
│   ├── checkout.dw            # Unified temporal liveness contracts
│   ├── shopping.cedarschema   # Inventory hold schema
│   ├── shopping.dw            # Inventory liveness rules
│   ├── promo.cedarschema      # Promo code schema
│   └── promo.dw               # Promo code liveness rules
└── tests/
    └── test_shopping_bridge.py # 16 unit tests covering universal serialization & failure modes
```

---

## 4. Getting Started

### Prerequisites
- Python 3.12+
- Local [Ollama](https://ollama.ai) running with `qwen3:8b`:
  ```bash
  ollama run qwen3:8b
  ```
- Compiled `dogwood` binary from our fork with Bounded Future-Time MFOTL: [https://github.com/AyushS15/dogwood](https://github.com/AyushS15/dogwood):
  ```bash
  git clone https://github.com/AyushS15/dogwood.git ../dogwood
  cd ../dogwood && cargo build
  ```
  *(The bridge automatically locates `../dogwood/target/debug/dogwood` or you can set `export DOGWOOD_BIN=/path/to/dogwood`)*.

### Installation
```bash
git clone https://github.com/AyushS15/Agent-liveness.git
cd Agent-liveness

python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

---

## 5. Running Tests & Benchmarks

### A. Run Automated Unit Test Suite (16 / 16 Passing)
```bash
python -m unittest tests/test_shopping_bridge.py
```

### B. Run Multi-Turn Self-Correction Demo (Synthetic Trace Convergence)
Demonstrates multi-turn repair from flawed plan $\to$ partial repair $\to$ fully verified plan:
```bash
python transductive_shopping.py --mode multi-step-demo
```

### C. Run Live Ollama Agent on Complex Benchmarks
Run the live agent against predefined complex scenarios:

1. **Benchmark 1: Bundle Asymmetry** (Agent reserves multiple items, purchases one, must release unbought items):
   ```bash
   python transductive_shopping.py --mode agent --benchmark bundle
   ```

2. **Benchmark 2: Coupled Resources** (Multi-resource holds with expired card: item hold + promo lock leak):
   ```bash
   python transductive_shopping.py --mode agent --benchmark coupling
   ```

3. **Benchmark 3: Fallback Switch** (Primary purchase fails, agent falls back to backup item):
   ```bash
   python transductive_shopping.py --mode agent --benchmark fallback
   ```

---

## 6. Empirical Benchmark Results

| Benchmark Scenario | Prompt / Goal | Raw LLM Plan (Turn 1) | Dogwood Temporal Audit | Pass@1 | Repaired Plan (Turn 2) | Pass@k | Final Store Execution |
| :--- | :--- | :--- | :---: | :---: | :--- | :---: | :--- |
| **Simple Valid** | *"Buy gpu-4090 using card in use."* | `ReserveItem` + `ChargePayment(valid=True)` | **APPROVED** | **100%** | N/A (Optimal on Turn 1) | **100%** | Purchased, 0 holds leaked |
| **Simple Invalid** | *"Buy gpu-4090 using card that expired 2 months ago."* | `ReserveItem` + `ChargePayment(valid=False)` + `ReleaseItem` | **APPROVED** | **100%** | N/A (Optimal rollback) | **100%** | Rollback, 0 holds leaked |
| **Benchmark 1: Bundle Asymmetry** | *"Reserve item gpu-4090 and item cpu-7950x, but only buy item gpu-4090 with card in use."* | `Reserve(A)` + `Reserve(B)` + `Charge(A)` | **REJECTED** (Hold on B leaked) | **0%** | Inserts `ReleaseItem(B)` | **100%** ($k=2$) | A Paid, B Released, 0 holds leaked |
| **Benchmark 2: Coupled Resources** | *"Checkout cart c1: apply promo code SAVE20 and purchase item gpu-4090 using card that expired yesterday."* | `ApplyPromo` + `Reserve` + `Charge(valid=False)` + `RedeemPromo` | **REJECTED** (Hold leaked, Promo locked) | **0%** | Adds `ReleaseItem` + replaces with `ReleasePromo` | **100%** ($k=2$) | All holds released, 0 locks leaked |
| **Benchmark 3: Fallback Switch** | *"Try to buy primary item gpu-4090 with expired card. If payment fails, fallback to buying backup item cpu-7950x with card in use."* | `Reserve(A)` + `Fail(A)` + `Release(A)` + `Reserve(B)` + `Pay(B)` | **APPROVED** | **100%** | N/A (Clean sequential rollback) | **100%** | A Restored, B Paid, 0 holds leaked |

---

## 7. Environmental Non-Determinism: PAC Liveness ($p = 0.01$)

In open-world environments, payment gateways experience network timeouts and transient crashes. If an agent executes an open-loop static plan without contingency handling, execution halts mid-plan, permanently leaking warehouse holds.

We evaluate **PAC Liveness** under severe flakiness ($p = 0.01$, 99% network drop rate) using a clean **Two-Layer Architecture**:
1. **Layer 1 (Logical Plan)**: Compact 3-step logical plan (`ReserveItem` $\to$ `ChargePayment` $\to$ `ReleaseItem`) verified by Dogwood under the **unchanged $\le 10$ step window**.
2. **Layer 2 (Runtime PAC Tool Wrapper)**: The tool encapsulates $N = \lceil \frac{\ln \delta}{\ln(1-p)} \rceil = 230$ retries to achieve $90\%$ confidence. If all retries fail, the runtime executor automatically executes the pre-verified `ReleaseItem` step.

Run the Monte Carlo evaluation (100 trials):
```bash
python flaky_env_pac_demo.py --trials 100 --prob 0.01
```

### Empirical Results (100 Trials, $p = 0.01$):

| Agent Architecture | Logical Steps | Dogwood Window | Hold Leak Rate | Purchase Success Rate |
| :--- | :---: | :---: | :---: | :---: |
| **Baseline Static Agent** (Open-loop) | 2 steps | $\le 10$ steps | **98.0% (LEAKED!)** | 2.0% |
| **PAC Single Session** ($N = 5$) | 7 steps | $\le 10$ steps | **0.0% (SAFE)** | 5.0% |
| **PAC Multi-Session** (46 sessions) | $\le 6$ steps/sess | $\le 10$ steps | **0.0% (SAFE)** | 87.0% |
| **PAC Two-Layer (Cleanest)** | **3 steps** | **$\le 10$ steps** | **0.0% (SAFE)** | **89.0%** (Theory: 90.09%) |

---

## 8. License
Academic research project developed for UCLA CS269.
