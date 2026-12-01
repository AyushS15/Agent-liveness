# Presentation Master Plan: 10-Minute Slide Deck & Speaker Script

> **Course**: UCLA CS269 Seminar (Advanced Agentic AI & Formal Verification, Fall 2026)  
> **Topic**: Transductive Verification and PAC Liveness for Autonomous Transactional Agents  
> **Speaker**: Ayush Abhay Shrivastava  
> **Advisors**: Prof. Alessandro Achille, Prof. Stefano Soatto  
> **Format**: 10 Minutes Presentation (Slides + Embedded Screen Recordings) + 5 Minutes Q&A  
> **Slide Style**: Max 3–4 crisp, high-impact bullet points per slide; detailed speaker script; embedded video placeholders; visual flowcharts.

---

## Presentation Structure & Time Allocation (10 Minutes Total)

```mermaid
flowchart LR
    S1["Slides 1-3: Motivation & Architecture (3 min)"] --> S2["Slides 4-5: Demos 1-3 & Self-Correction (2.5 min)"]
    S2 --> S3["Slides 6-7: PAC Liveness & Two-Layer Theory (2 min)"]
    S3 --> S4["Slides 8-9: Flakiness Demo & Empirical Results (2 min)"]
    S4 --> S5["Slide 10: Open Frontiers & Conclusion (0.5 min)"]
    S5 --> QA["5-Minute Q&A Session"]
```

| Slide # | Slide Title | Visual / Diagram | Embedded Video Demo | Allocated Time |
| :---: | :--- | :---: | :---: | :---: |
| **1** | The Missing Pillar: Liveness in Transactional AI | Safety vs. Liveness Venn | — | 1:00 min |
| **2** | Bounded Future-Time MFOTL & Engine Extension | Past-only vs. Future-Time | — | 1:00 min |
| **3** | Transductive Verification via Strands AI Functions | Transductive Compiler Flow | — | 1:00 min |
| **4** | Demos 1 & 2: Instant Approval ($k=1$) & Self-Correction ($k=2$) | Rejection $\to$ Repair Loop | **Video 1**: Live Self-Correction | 1:30 min |
| **5** | Demo 3: Semantic Robustness Beyond Fragile Regexes | Pydantic Union Architecture | **Video 2**: Colloquial Phrasings | 1:00 min |
| **6** | The Flakiness Paradox & PAC Liveness Formulation | Stochastic Gateway Failure | — | 1:00 min |
| **7** | The Two-Layer Architecture: Decoupling Policy from Retries | Two-Layer System Diagram | — | 1:00 min |
| **8** | Demo 4: PAC Liveness under 99% Flakiness ($p = 0.01$) | Trial Horizon Progression | **Video 3**: Live PAC Trials | 1:15 min |
| **9** | Empirical Results: 100-Trial Monte Carlo Validation | Benchmark Comparison Table | — | 1:00 min |
| **10** | Future Frontiers & Conclusion | Research Vectors Mind-Map | — | 0:45 min |
| **11** | Backup Slide: Technical Q&A Cheat Sheet | Verification Formalisms | — | 5:00 min Q&A |

---

## Slide-by-Slide Deck: Bullets, Diagrams, Video Placeholders & Speaker Notes

---

### Slide 1: The Missing Pillar: Liveness in Transactional AI

#### On-Slide Content (3–4 Crisp Bullets)
* **The Safety Bias**: Contemporary AI guardrails focus exclusively on safety—guaranteeing that bad actions are prevented.
* **The Transactional Reality**: Transactional agents reserve shared inventory, claim single-use promo codes, and lock database rows.
* **The Liveness Failure**: When an unguarded agent halts or errors mid-task, physical resources remain permanently locked (**Resource Starvation**).
* **The Core Invariant**: Every opened obligation must be guaranteed to resolve: $\text{Reserved}(x) \implies \Diamond (\text{Paid}(x) \lor \text{Released}(x))$.

#### Visual Diagram
![Safety vs. Liveness Comparison](/Users/ayush.shrivastava/.gemini/antigravity/brain/34924af3-9714-46d4-aedf-3d444e071b09/diagrams/slide1_safety_vs_liveness.png)
- *Interactive HTML*: [slide1_safety_vs_liveness.html](file:///Users/ayush.shrivastava/Desktop/Ayush%20Personal/UCLA/Class%20content/F26/CS269%20Sem3/Strand_project/diagrams/slide1_safety_vs_liveness.html) | *Vector SVG*: [slide1_safety_vs_liveness.svg](file:///Users/ayush.shrivastava/Desktop/Ayush%20Personal/UCLA/Class%20content/F26/CS269%20Sem3/Strand_project/diagrams/slide1_safety_vs_liveness.svg)

#### Speaker Script (Approx. 60 Seconds)
> *"Welcome everyone. Today, AI safety research is almost entirely focused on safety invariants: making sure models don't output toxic text or execute unauthorized API commands. In other words, ensuring 'nothing bad happens'.*
>
> *However, as autonomous agents move into real-world transactional environments—e-commerce, cloud infrastructure, and database workflows—safety alone is fundamentally insufficient.*
>
> *Consider a shopping agent that places an inventory hold on a rare GPU. If the user's credit card fails or the network drops, an unguarded LLM agent simply halts or hallucinations completion. The warehouse item remains locked forever. This is a catastrophic liveness failure: a resource was starved, and other customers cannot buy it.*
>
> *Our work introduces formal liveness guarantees for autonomous transactional agents: proving that every opened resource obligation is guaranteed to either complete or roll back within a bounded step budget."*

---

### Slide 2: Bounded Future-Time MFOTL & Engine Extension

#### On-Slide Content (3–4 Crisp Bullets)
* **The Verification Dilemma**: Proving general liveness over arbitrary code is theoretically undecidable ($\Pi_2^0$ on the arithmetical hierarchy).
* **Bounded Discretization**: We bound liveness over **discrete action steps** ($\le 10$ steps) rather than noisy wall-clock seconds.
* **Engine Contribution (`dogwood`)**: Extended AWS Dogwood from past-only monitoring into **Bounded Future-Time MFOTL**.
* **Cedar Contract**: Enforces temporal contracts directly in policy: `permit ReserveItem when temporal { eventually within 10s (ChargePayment || ReleaseItem) }`.

#### Visual Diagram
![Past-Only vs. Bounded Future-Time MFOTL](/Users/ayush.shrivastava/.gemini/antigravity/brain/34924af3-9714-46d4-aedf-3d444e071b09/diagrams/slide2_mfotl_extension.png)
- *Interactive HTML*: [slide2_mfotl_extension.html](file:///Users/ayush.shrivastava/Desktop/Ayush%20Personal/UCLA/Class%20content/F26/CS269%20Sem3/Strand_project/diagrams/slide2_mfotl_extension.html) | *Vector SVG*: [slide2_mfotl_extension.svg](file:///Users/ayush.shrivastava/Desktop/Ayush%20Personal/UCLA/Class%20content/F26/CS269%20Sem3/Strand_project/diagrams/slide2_mfotl_extension.svg)

#### Speaker Script (Approx. 60 Seconds)
> *"To solve this, we ground our work in formal logic. By Alpern and Schneider's classic theorem, general unbounded liveness—saying 'something good will eventually happen'—is unfalsifiable at runtime because an agent could always claim it will finish tomorrow.*
>
> *We make two key formal decisions. First, we discretize time: real-world agents don't experience continuous wall-clock seconds during plan compilation; they emit discrete sequences of decisions. Second, we bound the temporal horizon to 10 action steps, creating a strict anti-starvation ceiling.*
>
> *To enforce this, we extended AWS Dogwood—an industrial policy engine written in Rust. Dogwood was strictly a past-time monitor. We modified its grammar, abstract syntax tree, parser, and interpreter to support Bounded Future-Time Metric First-Order Temporal Logic. Now, Dogwood can inspect an agent's forward trajectory and formally verify that every reservation is resolved within 10 steps."*

---

### Slide 3: Transductive Verification via Strands AI Functions

#### On-Slide Content (3–4 Crisp Bullets)
* **Transductive Paradigm**: Following Prof. Alessandro Achille's vision, the agent compiles its complete candidate action plan **before execution**.
* **Pre-Execution Gate**: Dogwood evaluates the candidate plan forward trace in **$< 1\text{ms}$** before any physical tool touches real resources.
* **Strands `@ai_function` Integration**: Intercepts Dogwood rejection diagnostics via `post_conditions` without application crashes.
* **Self-Correction Loop ($k > 1$)**: Formal AST counterexamples are fed back to the LLM to guide iterative plan repair.

#### Visual Diagram
![Transductive Verification Architecture](/Users/ayush.shrivastava/.gemini/antigravity/brain/34924af3-9714-46d4-aedf-3d444e071b09/diagrams/slide3_transductive_architecture.png)
- *Interactive HTML*: [slide3_transductive_architecture.html](file:///Users/ayush.shrivastava/Desktop/Ayush%20Personal/UCLA/Class%20content/F26/CS269%20Sem3/Strand_project/diagrams/slide3_transductive_architecture.html) | *Vector SVG*: [slide3_transductive_architecture.svg](file:///Users/ayush.shrivastava/Desktop/Ayush%20Personal/UCLA/Class%20content/F26/CS269%20Sem3/Strand_project/diagrams/slide3_transductive_architecture.svg)

#### Speaker Script (Approx. 60 Seconds)
> *"How does this connect to real LLM agents? We adopt the transductive verification paradigm proposed by Prof. Achille.*
>
> *Rather than letting an agent execute actions blindly in the environment and hoping it doesn't crash mid-way, the agent acts as a transactional compiler. It outputs a structured candidate execution plan.*
>
> *Before that plan touches the store, Dogwood acts as a formal compile-time gate. In less than one millisecond, Dogwood evaluates the forward trajectory. If the plan satisfies all temporal obligations, it is approved for execution.*
>
> *Crucially, if the plan contains a liveness defect—such as an abandoned reservation—Strands AI Functions intercepts the Dogwood rejection via post_conditions. Dogwood generates a formal counterexample, and Strands feeds that diagnostic directly back to the LLM, prompting an autonomous self-correction loop."*

---

### Slide 4: Demos 1 & 2: Instant Approval ($k=1$) & Self-Correction ($k=2$)

#### On-Slide Content (3–4 Crisp Bullets)
* **Demo 1 (Happy Path, $k=1$)**: Simple valid prompt compiles and passes Dogwood gate on Turn 1 with **zero perceptible latency**.
* **Demo 2 (Liveness Failure, Turn 1)**: Asymmetric bundle prompt reserves two items, buys one, and **completely abandons** the second.
* **Dogwood Interception**: Dogwood halts execution at Step @1: `DENIED: Unresolved temporal obligation in <= 10 steps`.
* **Autonomous Convergence (Turn 2)**: Agent digests formal diagnostic, injects `ReleaseItem('cpu-7950x')`, and passes with **0 leaked holds**.

#### Embedded Video Placeholder 1
```
+---------------------------------------------------------------------------------+
|  [EMBEDDED VIDEO: DEMO 1 & DEMO 2 — HAPPY PATH & LIVE SELF-CORRECTION]          |
|  - Screen Recording Duration: ~40 seconds                                       |
|  - Command 1: transductive_shopping.py --mode agent --prompt "Buy gpu-4090..."  |
|  - Command 2: transductive_shopping.py --mode agent --prompt "Reserve both..."  |
|  - Callout: Highlight Dogwood Turn #1 [REJECTED] -> Turn #2 [APPROVED]          |
+---------------------------------------------------------------------------------+
```

#### Speaker Script (Approx. 90 Seconds)
> *"Let's see this in action. In this video, we run two live demonstrations using Ollama qwen3:8b.*
>
> *First, we test a straightforward purchase. Notice that our formal gate introduces zero friction. Dogwood verifies the temporal contract in under a millisecond, approves the plan on Turn 1, and the purchase executes with zero leaked holds.*
>
> *Now, look at the second demo. We give the agent an asymmetric prompt: 'Reserve both the GPU and the CPU, but only buy the GPU'. Here, the raw LLM makes a classic mistake: it reserves both items, buys the GPU, and completely abandons the CPU hold.*
>
> *Watch the terminal: Dogwood instantly intercepts this at Step 1. It throws a formal violation: 'Unresolved temporal obligation'. Notice that no physical actions were executed against the store. Strands intercepts this diagnostic, hands the error back to the model, and on Turn 2, the agent corrects its plan by adding a ReleaseItem step. Dogwood approves, and the store finishes in a clean state."*

---

### Slide 5: Demo 3: Semantic Robustness Beyond Fragile Regexes

#### On-Slide Content (3–4 Crisp Bullets)
* **The Production Reality**: Real users express intent colloquially (*"card in use"*, *"card used yesterday"*, *"card that expired 2 months ago"*).
* **Pydantic Discriminated Unions**: Strongly-typed action schemas constrain Ollama token sampling via GBNF grammars, eliminating parameter hallucinations.
* **Semantic Intent Mapping**: The LLM performs common-sense classification (`is_valid_payment: bool`), deterministically mapped to Cedar tokens (`valid_card` vs. `expired_card`).
* **Guaranteed Rollback**: Even for complex natural language phrasings of expired cards, the agent automatically pre-plans a verified `ReleaseItem` step.

#### Embedded Video Placeholder 2
```
+---------------------------------------------------------------------------------+
|  [EMBEDDED VIDEO: DEMO 3 — SEMANTIC PROMPT ROBUSTNESS]                          |
|  - Screen Recording Duration: ~30 seconds                                       |
|  - Left Terminal: Prompt with "card used yesterday" -> Valid -> PAID            |
|  - Right Terminal: Prompt with "card expired 2 months ago" -> Invalid -> RELEASE|
|  - Callout: Highlight that ZERO regexes are used; 100% typed Pydantic schemas   |
+---------------------------------------------------------------------------------+
```

#### Speaker Script (Approx. 60 Seconds)
> *"One major hurdle in building formal AI systems is natural language ambiguity. In real applications, users don't type clean enum values. They say 'card used yesterday' or 'card that expired two months ago'.*
>
> *Naive implementations rely on brittle regex matching like `if 'valid' in text`. That fails constantly. We solved this by using Pydantic Discriminated Unions and GBNF grammar constraints.*
>
> *As you can see in this side-by-side demo, when a user says 'card used yesterday', the LLM classifies it as valid, Dogwood verifies that payment will succeed, and the item is purchased.*
>
> *Conversely, when the user mentions an expired card, the LLM correctly infers that payment will fail, and it automatically structures a verified rollback release. In both cases, Dogwood's formal policy guarantees that warehouse stock is never left dangling."*

---

### Slide 6: The Flakiness Paradox & PAC Liveness Formulation

#### On-Slide Content (3–4 Crisp Bullets)
* **The Flakiness Paradox**: An agent's plan can be 100% mathematically sound on paper, but the real-world payment gateway drops packets 99% of the time ($p = 0.01$).
* **The Baseline Crash**: In an open-loop system, payment failure halts execution mid-trace, causing a **98% Hold Leak Rate**!
* **PAC Liveness Theory**: Formulates two decoupled guarantees:
  1. *Deterministic Tier*: $P(\text{Hold Resolved}) = 1.0$ across all execution paths.
  2. *Stochastic Tier*: Goal reachability satisfies $1 - (1 - p)^N \ge 1 - \delta$.
* **Sample Complexity**: Derives the exact retry horizon required for $(1-\delta)$ confidence: $N(p, \delta) \ge \lceil \frac{\ln \delta}{\ln(1 - p)} \rceil$.

#### Visual Diagram
```mermaid
flowchart LR
    subgraph Paradox ["The Flakiness Paradox (p = 0.01)"]
        P1["Plan Approved on Paper"] --> P2["Step 0: Reserve (SUCCESS)"]
        P2 --> P3["Step 1: Charge (504 TIMEOUT!)"]
        P3 --> P4["CRASH: Step 2 Release NEVER REACHED\nResult: 98% Leaked Holds!"]
    end
```

#### Speaker Script (Approx. 60 Seconds)
> *"Now we arrive at the most challenging vector of our research: environmental non-determinism, or what we call 'The Flakiness Paradox'.*
>
> *Suppose an agent's plan is 100% compliant at compile time: Reserve, Charge, Release. But what happens if the physical payment gateway drops 99% of requests due to network flakiness?*
>
> *In a naive open-loop system, Step 0 succeeds, but Step 1 crashes with a timeout. The program halts, Step 2 is never reached, and the inventory hold is permanently leaked. In our empirical testing under a 99% drop rate, the static agent suffered a 98% hold leak rate!*
>
> *To fix this, we formulated PAC Liveness—Probably Approximately Correct Liveness. We decompose the problem into two tiers: a deterministic invariant that guarantees the hold is ALWAYS resolved with probability 1.0, and a stochastic tier that computes the statistical sample complexity N needed to achieve 95% purchase confidence."*

---

### Slide 7: The Two-Layer Architecture: Decoupling Policy from Retries

#### On-Slide Content (3–4 Crisp Bullets)
* **Why Dogwood's Window Must NOT Change**: Relaxing Dogwood to 250 steps allows real resource starvation; the 10-step ceiling is a sacred business contract.
* **Layer 1 (Logical Contract)**: Agent emits a concise 3-step contract (`Reserve` $\to$ `Charge` $\to$ `Release`), verified by Dogwood in $< 1\text{ms}$.
* **Layer 2 (Runtime PAC Tool)**: Tool wrapper encapsulates sample complexity ($N = 299$ retries for $p = 0.01, \delta = 0.05$).
* **Contingent Execution**: If all $N$ retries exhaust, the runtime executor automatically invokes the pre-verified `ReleaseItem` step.

#### Visual Diagram
![Two-Layer PAC Architecture](/Users/ayush.shrivastava/.gemini/antigravity/brain/34924af3-9714-46d4-aedf-3d444e071b09/diagrams/slide7_two_layer_pac.png)
- *Interactive HTML*: [slide7_two_layer_pac.html](file:///Users/ayush.shrivastava/Desktop/Ayush%20Personal/UCLA/Class%20content/F26/CS269%20Sem3/Strand_project/diagrams/slide7_two_layer_pac.html) | *Vector SVG*: [slide7_two_layer_pac.svg](file:///Users/ayush.shrivastava/Desktop/Ayush%20Personal/UCLA/Class%20content/F26/CS269%20Sem3/Strand_project/diagrams/slide7_two_layer_pac.svg)

#### Speaker Script (Approx. 60 Seconds)
> *"A naive solution to network retries would be inflating Dogwood's temporal window from 10 steps to 300 steps. But that destroys the entire purpose of liveness! Allowing an agent to hold inventory across 300 steps is the very definition of resource starvation.*
>
> *Our breakthrough is the Two-Layer Architecture. In Layer 1, the LLM emits a compact 3-step logical contract: Reserve, Charge, Release. Dogwood verifies this contract within its strict 10-step ceiling.*
>
> *In Layer 2, the runtime execution tool encapsulates the PAC retry loop. Given $p = 0.01$ and a 95% target confidence, the tool computes $N = 299$ attempts. If any trial succeeds, the hold is converted to a purchase. But if all 299 attempts fail, the runtime automatically executes the pre-verified ReleaseItem step. The inventory is restored, and the store maintains zero leaked holds."*

---

### Slide 8: Demo 4: PAC Liveness under 99% Flakiness ($p = 0.01$)

#### On-Slide Content (3–4 Crisp Bullets)
* **Extreme Hostile Network**: Simulated payment gateway with 99% packet drop probability ($p = 0.01$).
* **Statistical PAC Horizon**: Tool dynamically calculates $N = \lceil \frac{\ln(0.05)}{\ln(0.99)} \rceil = 299$ required trials for 95% confidence.
* **Real-Time Trial Logging**: Live agent logs trial attempts: `PAID on trial #49 / 299 required (p=0.01, confidence=95.0%)`.
* **Zero Hold Leaks**: Even when trials exhaust, pre-verified rollback triggers, guaranteeing **0% hold leaks**.

#### Embedded Video Placeholder 3
```
+---------------------------------------------------------------------------------+
|  [EMBEDDED VIDEO: DEMO 4 — PAC LIVENESS UNDER SEVERE FLAKINESS (p = 0.01)]      |
|  - Screen Recording Duration: ~35 seconds                                       |
|  - Command: transductive_shopping.py --mode agent --benchmark pac --flaky-prob  |
|             0.01 --delta 0.05                                                   |
|  - Callout: Highlight PAC calculation N=299 and real-time trial logging         |
|             "succeeded on trial #49 / 299 required"                             |
+---------------------------------------------------------------------------------+
```

#### Speaker Script (Approx. 75 Seconds)
> *"Let's watch this live. In this video, we simulate a severe real-world failure: a payment gateway where 99 out of 100 requests drop ($p = 0.01$).*
>
> *Notice what happens when the agent runs. First, the agent formulates its compact 3-step plan, and Dogwood approves it instantly.*
>
> *Then, look at the execution log. The PAC engine calculates that to satisfy the user's 95% confidence bound, it must be prepared to attempt up to 299 trials. In this run, payment succeeds on trial number 49.*
>
> *And if all 299 trials were to fail—representing the 5% tail risk—the pre-verified ReleaseItem step triggers automatically. The hold is cleanly released, and the store state reports exactly zero leaked holds. We have achieved high probability of goal completion without compromising our deterministic safety invariant."*

---

### Slide 9: Empirical Results: 100-Trial Monte Carlo Validation

#### On-Slide Content (3–4 Crisp Bullets)
* **Experimental Setup**: 100 Monte Carlo trials per architecture under severe flakiness ($p = 0.01$).
* **Baseline Vulnerability**: Static open-loop agent suffered a **98.0% Hold Leak Rate** and only 2.0% purchases.
* **PAC Two-Layer Performance**: Achieved **0.0% Hold Leaks** (100% Safe) and **86.0%–89.0% Purchase Rate** (closely matching the 90.09% theoretical PAC bound).
* **Takeaway**: Decoupled transductive verification eliminates resource starvation while maximizing task reachability.

#### Quantitative Benchmark Table
| Agent Architecture | Logical Steps | Dogwood Window | Hold Leak Rate | Purchase Rate |
| :--- | :---: | :---: | :---: | :---: |
| **Baseline Static Agent** (Open-loop) | 2 steps | $\le 10$ steps | **98.0% (LEAKED!)** | 2.0% |
| **PAC Single Session** ($N = 5$) | 7 steps | $\le 10$ steps | **0.0% (SAFE)** | 5.0% |
| **PAC Multi-Session** (46 sessions) | $\le 6$ steps/sess | $\le 10$ steps | **0.0% (SAFE)** | 89.0% |
| **PAC Two-Layer (Our System)** | **3 steps** | **$\le 10$ steps** | **0.0% (SAFE)** | **86.0%–89.0%** |

#### Speaker Script (Approx. 60 Seconds)
> *"To rigorously prove these properties, we ran 100 Monte Carlo trials under extreme 99% network drops.*
>
> *The numbers tell an undeniable story. The baseline static agent leaked inventory holds 98% of the time, crashing and starving resources. Limiting retries to a single session of 5 steps prevents leaks, but purchase success collapses to 5%.*
>
> *Our Two-Layer PAC architecture achieves the ideal frontier: it maintains a 0.0% hold leak rate—perfect resource safety—while achieving an 86% to 89% purchase success rate, matching our theoretical PAC bound of 90.09%.*
>
> *This confirms that formal liveness and empirical goal reachability can be reconciled in stochastic environments."*

---

### Slide 10: Future Frontiers & Conclusion

#### On-Slide Content (3–4 Crisp Bullets)
* **Summary of Contributions**: Extended Dogwood in Rust with Bounded Future-Time MFOTL; integrated transductive verification with Strands; established PAC Liveness theory.
* **Branching Contingency Trees**: Extending linear traces to branching $\text{CTL}^*$ policies ($\text{A}\Diamond \phi$) for multi-path reasoning.
* **Multi-Agent Livelock**: Formulating Lyapunov progress functions to prevent conversational ping-pong loops.
* **Mechanized Co-generation**: Co-generating Lean 4 / Dafny inductive termination proofs directly from agent planning loops.

#### Visual Diagram
![Future Frontiers in Agent Liveness](/Users/ayush.shrivastava/.gemini/antigravity/brain/34924af3-9714-46d4-aedf-3d444e071b09/diagrams/slide10_future_frontiers.png)
- *Interactive HTML*: [slide10_future_frontiers.html](file:///Users/ayush.shrivastava/Desktop/Ayush%20Personal/UCLA/Class%20content/F26/CS269%20Sem3/Strand_project/diagrams/slide10_future_frontiers.html) | *Vector SVG*: [slide10_future_frontiers.svg](file:///Users/ayush.shrivastava/Desktop/Ayush%20Personal/UCLA/Class%20content/F26/CS269%20Sem3/Strand_project/diagrams/slide10_future_frontiers.svg)

#### Speaker Script (Approx. 45 Seconds)
> *"To conclude, we have demonstrated that liveness verification is the missing pillar for production-grade agentic AI. By extending AWS Dogwood with bounded future-time MFOTL, combining it with Strands transductive verification, and formulating PAC Liveness, we proved that autonomous agents can guarantee clean transactional finality even under extreme flakiness.*
>
> *Looking ahead, we see exciting research frontiers: extending linear traces to branching CTL* contingency trees, formulating Lyapunov progress metrics for multi-agent conversations, and co-generating mechanized Lean 4 termination proofs directly alongside agent plans.*
>
> *Thank you very much. I am now excited to open the floor to questions."*

---

## Slide 11: 5-Minute Technical Q&A Preparation (Cheat Sheet for Prof. Achille & Class)

Here are the top 5 anticipated questions from faculty and peers, complete with mathematically rigorous answers:

### Q1: Why not just use a Python `try...finally` block around the tool calls?
* **Answer**:
  > *"In a simple monolithic Python script, `try...finally` works. But modern autonomous agents are distributed, asynchronous, and multi-agent. An agent can get trapped in an internal LLM reasoning loop, divert to another sub-goal, experience an out-of-memory crash, or hand off execution to another remote microservice before Python ever reaches the `finally` block. Formal transductive verification checks the **topology of the plan contract** before any execution begins, ensuring that resource finality is an invariant of the system, not an artifact of local Python runtime state."*

### Q2: Technically, by Alpern & Schneider (1985), isn't bounded liveness just a safety property?
* **Answer**:
  > *"Mathematically, yes! Because our temporal operator is bounded by $\le 10$ steps, any violation is witnessed by a finite prefix of length 10, meaning the property is topologically closed (a safety property in Cantor topology). However, bounded liveness **operationalizes liveness intent**: it forces an agent to guarantee that open obligations cannot be deferred indefinitely. It converts an unmonitorable infinite liveness property into an enforceable operational contract."*

### Q3: Why discrete chronological steps ($\le 10$ steps) rather than wall-clock seconds?
* **Answer**:
  > *"Wall-clock seconds are non-deterministic, noisy, and dependent on hardware latency, network ping, and LLM token generation speed. A 30-second timeout might expire because Ollama was slow, not because the plan was flawed. More importantly, during plan compilation, the agent does not experience wall-clock time; it emits a discrete sequence of intended actions $[@0, @1, @2, \dots]$. Bounding by discrete steps creates an **anti-starvation horizon** that is completely deterministic and reproducible."*

### Q4: How does Dogwood hoist temporal formulas into Cedar?
* **Answer**:
  > *"Dogwood uses a two-phase lowering and hoisting pipeline. In phase one, the compiler parses the temporal condition `eventually within 10s ReleaseItem` and hoists it into a synthetic context variable `context.__temporal_0: Bool`. In phase two, the Cedar policy is rewritten into `permit(...) when { context.__temporal_0 == true }`. At evaluation time, Dogwood's temporal interpreter evaluates the forward trace, sets the boolean flag, and Cedar evaluates the authorization instantly."*

### Q5: What happens if payment gateway probability $p$ is unknown at runtime?
* **Answer**:
  > *"In our current PAC formulation, $p$ is parameterized as a known prior or estimated from rolling service-level agreements (SLAs). In open environments where $p$ is unknown, we can apply online Multi-Armed Bandit or empirical Bernstein bounds to maintain a confidence interval $[\hat{p} - \epsilon, \hat{p} + \epsilon]$. However, notice that regardless of $p$, our deterministic resource safety tier ($P(\text{Hold Resolved}) = 1.0$) is completely invariant—even if $p$ drops to 0, the store never leaks a hold."*

---

## Screen Recording Runbook: Exact Commands to Record for Slides

Follow these exact steps to record crisp terminal videos (using QuickTime Player or OBS Studio) for the video placeholders on Slides 4, 5, and 8:

### Recording 1: Happy Path & Self-Correction (For Slide 4 Placeholder)
1. **Setup**: Open a clean terminal, cd into `Strand_project`, set font size to 16pt (high contrast).
2. **Command 1A (Happy Path, $k=1$)**:
   ```bash
   .venv/bin/python transductive_shopping.py --mode agent --scenario shopping --prompt "Buy item gpu-4090 using card in use."
   ```
   *Screen focus*: Zoom in on `[Dogwood Verdict] APPROVED on Turn #1` and store state: 0 reserved items.
3. **Command 1B (Self-Correction, $k=2$)**:
   ```bash
   .venv/bin/python transductive_shopping.py --mode agent --scenario shopping --prompt "Reserve both item gpu-4090 and item cpu-7950x. Then buy item gpu-4090 using card in use."
   ```
   *Screen focus*: Highlight Turn #1 `REJECTED (Step @1 ReserveItem cpu-7950x unreleased)` $\to$ Turn #2 `APPROVED` after agent appends `ReleaseItem('cpu-7950x')`.
4. *Scripted Instant Backup (0.5s)*:
   ```bash
   .venv/bin/python transductive_shopping.py --mode multi-step-demo
   ```

### Recording 2: Semantic Prompt Robustness (For Slide 5 Placeholder)
1. **Command 2A (Colloquial Valid)**:
   ```bash
   .venv/bin/python transductive_shopping.py --mode agent --scenario shopping --prompt "Buy item gpu-4090 using card used yesterday."
   ```
2. **Command 2B (Colloquial Expired)**:
   ```bash
   .venv/bin/python transductive_shopping.py --mode agent --scenario shopping --prompt "Buy gpu-4090 using card that expired 2 months ago."
   ```
   *Screen focus*: Highlight that the LLM mapped "expired 2 months ago" to `is_valid_payment=False` and automatically scheduled `ReleaseItem`, passing Dogwood with 0 leaked holds.

### Recording 3: PAC Liveness & Monte Carlo Benchmark (For Slide 8 Placeholder)
1. **Command 3A (Live PAC Agent Run)**:
   ```bash
   .venv/bin/python transductive_shopping.py --mode agent --benchmark pac --flaky-prob 0.01 --delta 0.05
   ```
   *Screen focus*: Zoom in on PAC calculations ($N = 299$) and the live trial loop: `PAID on trial #t / 299 required`.
2. **Command 3B (100-Trial Monte Carlo Summary Table)**:
   ```bash
   .venv/bin/python flaky_env_pac_demo.py --trials 100 --prob 0.01
   ```
   *Screen focus*: Capture the final comparison table showing Baseline 98% leak rate vs. PAC Two-Layer 0.0% leak rate.
