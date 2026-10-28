# Museum Heist: Project Plan

**Module:** MSc Big Data and AI, Artificial Intelligence (individual project, 50 marks)
**Project:** Adaptive Game AI: Reinforcement Learning for NPCs with Dynamic Difficulty Adjustment
**Budget:** about 70 hours over 4 weeks (Week 1 now ~16 h because of the redesign; then 18 + 18 + 18)
**Target:** 40–50 / 50 (Excellent to Outstanding)
**Deliverables:** (1) playable prototype + source code + saved Q-tables, (2) 3-page LaTeX report (Overleaf, Harvard referencing), (3) README

> **Version 2 (12 Oct 2026).** This replaces the earlier "Adaptive Maze Guard" plan. Section 0.1 explains why we changed the game. Everything that still applies from version 1 (code architecture, Q-learning, reward loophole fix, DDA controller, report plan) has been kept.

---

## 0. How to use this document

- Read Sections 0.1–4 once. They explain *what* we build and *why* each design choice earns marks.
- Then work through Section 5 one task at a time. Every task has a time budget, what you do, a "done when" test, and the rubric criterion it feeds.
- Commit to git at the end of every task.
- Keep `notes/design_diary.md` open the whole time. Every decision and every thing that *didn't* work goes in there. The report needs this (spec §5.3: "explain how you tuned the reward and what you tried that did not work").

The NPC is called **the guard**. The human or bot is called **the thief**.

### 0.1 Why we changed from a maze chase to a heist

Week 1 testing of the maze chase showed a structural problem: an expert player who avoids the guard escaped **100%** of games, even against a guard with a perfect map and shortest-path chasing. When both move at the same speed and the maze has loops, a careful evader can always slip away (a known result from pursuit-evasion games). The learning guard therefore had almost no room to beat the baselines against strong players, and the only way to make the game harder for them was a speed boost.

The heist fixes this by giving the thief **objectives it must visit** (treasures, then an exit). A smart guard can now *intercept* instead of only chasing, which is where learning pays off. A prototype confirmed this before we committed:

| Guard (average over 3 museums, bots) | Catches novice | Catches average | Catches expert |
|---|---|---|---|
| Chase guard (hand-written, map-aware) | 74% | 40% | 21% |
| Q-learning guard, prototype (2 seeds) | 94–97% | 71–72% | 30–32% |

It also gives: realistic partial observability (line of sight, hearing), richer interpretability (where the guard learns to wait), natural DDA settings, and a less common project.

**Design decisions found while building (write these in the diary):**
1. **Two gems and two exits.** With one gem, "stand on the gem forever" wins every game (degenerate strategy). With two of each, the guard can't block everything and must read the thief's intent.
2. **Three possible guard posts per museum, chosen at random.** With one fixed post, outcomes were all-or-nothing (one first draft of Gallery: 0% escapes; one draft of Vault: 99%), because the bots are mostly deterministic.
3. **Layouts were tuned by simulation** so each museum is fair on its own (Task 1.6 table).

### Deadline
The spec says **15 November 2025**, which looks like a typo for 2026. This plan assumes **15 November 2026**. Confirm with the module leader.

---

## 1. The project in one paragraph

A turn-based stealth game in PyGame on a 9×9 museum floor. The thief (a human, or a scripted bot) steals as many of five treasures as it dares (vases 100, paintings 300, crown jewels 500 points) and must escape through one of two exits before dawn (60 turns) to bank them. The guard sees only along unblocked lines within a vision radius, hears footsteps within a hearing radius (waiting is silent), remembers where it last sensed the thief, and is told by a silent alarm once any treasure is taken. Its behaviour is a Q-table learned from scratch with NumPy over tens of thousands of headless games against thief bots. During play, a DDA controller watches the thief's escape rate over the last 10 games and moves the guard up or down a difficulty ladder (vision, hearing, mistake rate, speed) to keep that rate between 40% and 60%. A live overlay, policy arrow maps and "where the guard waits" heat maps show what it learned and why it acts as it does.

---

## 2. Timeline (updated 25 Oct 2026: 5-day finish)

| Day | Date | What gets done | Your time |
|---|---|---|---|
| 1 | Mon 26 Oct | **The learning guard:** RL theory, train, ablation, prove it beats the baselines, learning curve | ~5 h |
| 2 | Tue 27 Oct | **DDA + new look:** difficulty ladder, new thief/guard/museum graphics, explanation overlay | ~5 h |
| 3 | Wed 28 Oct | **Experiments + figures:** all report figures and tables from scripts; 20 human games | ~4–5 h |
| 4 | Thu 29 Oct | **Report draft:** Methodology, Results, Background; diary and AI-use log written up | ~6 h |
| 5 | Fri 30 Oct | **Finish:** Discussion, Limitations, Ethics; 3-page cut; README; fresh-install test; submit | ~5–6 h |
| Buffer | 31 Oct – 15 Nov | Overruns only | – |

Week 1 (environment, bots, baselines) was completed on 12–25 Oct.

### Results (re-run 28 Oct after the multi-treasure rework; bot opponents)

Since 28 Oct each museum has 5 treasures (jewels 500, paintings 300, vases 100), plus statues and benches as obstacles. The thief escapes with at least one treasure and banks their points. The museums were re-tuned by simulation and every experiment was re-run; these numbers replace the earlier Day 1 and Day 2 ones.

| Guard (5 seeds, 300 games per cell) | Escapes: novice | average | expert | Thief points/game vs expert |
|---|---|---|---|---|
| Chase (best baseline) | 28.4 ± 2.4% | 59.0 ± 1.6% | 71.7 ± 1.7% | 367 |
| Q-learning (S2R2) | 19.2 ± 2.0% | 21.5 ± 2.0% | 49.1 ± 6.3% | 364 |

Ablation (expert / average escape %): S1R1 54±6 / 29±8 · S1R2 50±8 / 18±6 · S2R1 56±6 / 44±12 · S2R2 49±6 / 22±2 (most consistent).
Hyperparameter sweep: no α or γ beat the default beyond seed noise; the defaults were kept.
Timeouts (dawn): the default guard ends 28% of average-bot games at dawn (72% in The Vault), so **escape rate** stays the main measure.

DDA calibration (escape % per level 1–5): novice 60/20/19/15/8, average 91/48/29/25/2, expert 98/57/52/37/2.

| Thief | DDA off (Normal) | DDA on (games 51–200) | Level reached | Games in band |
|---|---|---|---|---|
| Novice | 19 ± 1 | 47 ± 1 | ~1.4 | 66% |
| Average | 31 ± 1 | 50 ± 2 | ~1.4 | 61% |
| Expert | 52 ± 2 | 48 ± 2 | ~3.6 | 58% |

---|---|---|---|---|
| 1 | Mon 12 Oct – Sun 18 Oct | ~16 | Setup, redesign, environment, controls, bots | Playable heist; bots play headless; baseline table printed |
| 2 | Mon 19 Oct – Sun 25 Oct | 18 | State, Q-learning, headless training | Trained Q-table beats baselines; first learning curve |
| 3 | Mon 26 Oct – Sun 1 Nov | 18 | DDA, overlay, logging, plots, maps | All report figures generated from scripts |
| 4 | Mon 2 Nov – Sun 8 Nov | 18 | Report, README, packaging | Submission-ready archive tested on a clean machine |
| Buffer | Mon 9 Nov – Sun 15 Nov | – | Overruns only | Submit early |

---

## 3. Rubric map: where every mark comes from

| Criterion (marks) | What the top band asks for | Our evidence | Built in |
|---|---|---|---|
| **C1** Playable prototype (10) | Runs first time from README on a clean machine; clear controls, rules, win/lose; adaptation visible in live play | `play.py` with 3 museums, keyboard controls, on-screen goal and guard status, guard's view shaded, bot watch mode, guard colour and view change with difficulty, README tested in a fresh virtual environment | W1, W3, W4 |
| **C2** RL formulation and implementation (15) | Formulation (6): justified, observable, no loopholes. Algorithm (6): correct, justified. Training set-up (3): hyperparameters and seeds documented, reproducible | Sensing rules in `env.py`, `state.py` (layout-independent features), reward table in `config.py`, `q_agent.py` (Bellman update from scratch), `train.py` with seeds, 5 seeds per configuration, memory and reward ablation | W2 |
| **C3** Adaptation and DDA (10) | DDA design (4): mechanism, indicator, target precisely defined. Evidence (4): learning curve and indicator reaching target band for different player types. Baseline (2): fair comparison | `dda.py`, `simulate_dda.py` with 3 thief bots × DDA on/off × 5 seeds; Random, Greedy and Chase baseline guards that use only what the guard senses | W1, W3 |
| **C4** Interpretability, critical thinking, ethics (5) | Interpretability (2): clear visual of what the NPC learned and why. Analysis (2): insight into design choices and failures. Ethics (1): two or more project-specific issues | Live overlay with state in words, Q-values and a "why" sentence; arrow maps and guard-position heat maps early vs late; design diary (degenerate camping, unbalanced layouts, Gallery weakness); ethics tied to this game | W3, W4 |
| **C5** Technical report (10) | Within 3 pages, template followed, sections balanced, figures discussed, Harvard referencing, insightful limitations | Overleaf report following Section 6 | W4 |

### Mandatory requirements checklist (spec §4.1)

- [ ] **M1** Working game environment with win/lose rules and a human-playable mode → `env.py`, `play.py`
- [ ] **M2** NPC trained with RL (not hand-written rules) → `q_agent.py`, `train.py`
- [ ] **M3** Documented state, action and reward, each justified → Section 4.4, report Methodology
- [ ] **M4** DDA: indicator, target range, mechanism → `dda.py`, Section 4.6
- [ ] **M5** At least one learning curve and one demonstration of adaptation → figures from `plots.py`
- [ ] **M6** Baseline comparison → `evaluate.py` (Random, Greedy, Chase guards)
- [ ] **M7** Interpretability element → overlay, `visualise_policy.py`
- [ ] **M8** 3-page technical report with ethics reflection → Overleaf

Missing any one of M1–M8 caps the marks for that criterion. These are never on the cut list.

---

## 4. Design blueprint

### 4.1 Game rules

- The museum is a 9×9 grid of floor and wall tiles. The edge of the grid acts as a wall.
- **Positions** are `(row, col)` with `(0, 0)` at the top-left.
- **Turn-based.** One turn = the thief acts, then the guard senses, then the guard acts.
- **Actions (both sides):** Up, Down, Left, Right, Wait. Moving into a wall leaves you in place (costs the guard −10 in training).
- **Stealing:** stepping onto a treasure picks it up. The thief needs **at least one** and may take more for more points.
- **Thief wins (escape):** reaching either exit carrying at least one treasure; it scores their points. Reaching an exit empty-handed does nothing. Caught or dawn = 0 points.
- **Guard wins (catch):** guard and thief on the same tile (either one can step onto the other).
- **Dawn (timeout):** after 60 turns the heist has failed. Counts as "not escaped" for DDA; in training the guard gets no catch reward.
- **Starts:** the thief starts at the entrance `S`. The guard starts at one of three posts `P`, chosen at random each game.

**What the guard senses** (this is the "embodied" part, LO3):
- **Sight:** sees the thief if it is within `vision` steps (Manhattan distance) **and** no wall lies on the straight line between them.
- **Hearing:** if not seen, hears the thief if it **moved** this turn and is within `hearing` steps, through walls. **Waiting is silent**, which gives a human player a real stealth tactic.
- **Memory:** remembers the last tile where it saw or heard the thief; forgets it after searching that tile and finding nothing.
- **Silent alarm:** knows when a treasure has been taken (but not where the thief is).
- **Floor plan:** knows the museum layout, like a real guard. It does **not** know the thief's true position unless it senses it.

The thief (human or bot) sees the whole screen. This asymmetry is intentional and goes in the report: the player is a person looking at a game; the guard is an agent embedded in the world with limited senses.

### 4.2 Museum layouts

```text
Gallery              Wings                Vault
. . . . S . . . .    S . . . # . . . .    X . . . S . . . X
. # # . # . # # .    . # # . # . # # .    . # # . # . # # .
. # G . P . G # .    . # G . # . P # .    . # . . . . . # .
. # # . # . # # .    . # . . # . . # .    . # . # . # . # .
P . . . . . . . P    . P . . . P . . .    P . . # P # . . P
. # . # # # . # .    . # . . # . . # .    . # . # . # . # .
. # . . . . . # .    . # . . # . G # .    . # . . . . . # .
. # # . # . # # .    . # # . # . # # .    . # # . # . # # .
X . . . # . . . X    X . . . # . . . X    G . . . # . . . G
```

(Superseded on 28 Oct: the museums now hold 5 treasures plus statues and benches; see `layouts.py`.)

| Museum | Floor tiles | Entrance → gems (steps) | Gem → nearest exit | Character |
|---|---|---|---|---|
| Gallery | 56 | 4, 4 | 10, 10 | Gems close, long escape: the guard can recover after the theft |
| Wings | 57 | 6, 12 | 8, 6 | Near gem vs far gem: a choice between risk and distance |
| Vault | 56 | 12, 12 | 8, 8 | Gems deep inside, exits next to the entrance: a there-and-back raid |

All three pass a BFS check (every floor tile reachable). Each was tuned so that, against the hand-written Chase guard, the novice escapes about 20–40%, the average thief about 55–65% and the expert about 70–80%.

### 4.3 Code architecture

**Golden rule: game logic never imports PyGame.** The rules live in `env.py` as plain Python and NumPy, so headless training runs thousands of games per minute and the rules are easy to test.

```text
adaptive-maze-npc/          (folder name kept from v1; the game is Museum Heist)
├── PROJECT_PLAN.md        this file
├── README.md              (W4) how to install, play, train, reproduce
├── requirements.txt       (W1, pinned in W4)
├── config.py              (W1→W3) every number: sizes, senses, rewards, hyperparameters, DDA levels
├── layouts.py             (W1) the 3 museums, Layout class, BFS, validate_layout()
├── env.py                 (W1→W2) HeistGame: rules, senses, memory. No PyGame.
├── thieves.py             (W1) RandomThief, PlanningThief (novice / average / expert)
├── guards.py              (W1→W2) RandomGuard, GreedyGuard, ChaseGuard; QGuard in W2
├── evaluate.py            (W1→W2) headless games, baseline table
├── state.py               (W2) encode_state(): what the guard senses → one integer
├── q_agent.py             (W2) QAgent: Q-table, epsilon-greedy, Bellman update, save/load
├── train.py               (W2) headless training from the command line
├── dda.py                 (W3) DDAController: rolling escape rate + difficulty ladder
├── renderer.py            (W1→W3) PyGame drawing + overlay
├── play.py                (W1→W3) main entry point: human mode or bot watch mode
├── simulate_dda.py        (W3) DDA experiments with bots
├── plots.py               (W3) every report figure
├── visualise_policy.py    (W3) arrow maps and guard-position heat maps
├── tests/                 (W1–W3) pytest checks
├── models/                saved Q-tables (.npy)
├── results/               CSV logs
├── figures/               PNG/PDF figures for the report
└── notes/                 design_diary.md, ai_use_log.md
```

```mermaid
flowchart LR
    config["config.py"] --> env
    layouts["layouts.py<br/>3 museums"] --> env
    env["env.py<br/>rules + senses (no PyGame)"] --> train
    state["state.py<br/>encode_state"] --> train
    agent["q_agent.py<br/>Q-table + Bellman"] --> train
    thieves["thieves.py<br/>thief bots"] --> train
    train["train.py"] --> qtable[("models/<br/>q_table.npy")]
    train --> logs[("results/<br/>CSV logs")]
    qtable --> play["play.py"]
    env --> play
    dda["dda.py"] --> play
    renderer["renderer.py<br/>PyGame + overlay"] --> play
    logs --> plots["plots.py"]
    qtable --> viz["visualise_policy.py"]
```

### 4.4 RL formulation (Criterion C2, 15 marks)

#### Actions
5 discrete actions: `0 Up, 1 Down, 2 Left, 3 Right, 4 Wait`. **Wait** is essential here: a guard that has learned to *hold a choke point* must be able to stand still.

#### State: what the guard senses, turned into one number
The state is built only from the guard's senses and its knowledge of the floor plan. Every feature is **relative** ("the thief is 2 steps away, path goes Left"), so **one Q-table works in all three museums** and in museums it has never seen.

| Feature | Values | Count |
|---|---|---|
| **Thief cue** | SEES: first step on the shortest path to the thief (4) × distance bucket (4) = 16 · HEARS: rough direction of the footsteps (4) · REMEMBERS: first step toward the remembered spot (4) · NO CLUE (1) | 25 |
| **Gem stolen?** (silent alarm) | no / yes | 2 |
| **Likely target** | First step toward the place the thief is most likely heading (4 moves, or "already here") × distance bucket (4). The likely target is the treasure (or, once loot is taken, the exit) closest to the thief's last known position, or to the entrance if there is no clue. | 20 |
| **Total** | 25 × 2 × 20 | **1,000 states** (× 5 actions = 5,000 Q-values) |

Distance buckets: 0–1, 2–3, 4–6, 7+ steps.

**Why this design earns marks (write in the report):**
- *Observable and realistic:* no hidden information. It encodes sight with walls blocking it, hearing, memory, the alarm and the floor plan, which answers the rubric's "unrealistic perfect knowledge" weakness (C2, 7–9 band).
- *The learning is real:* the features give the guard two pulls, "go toward the thief" and "go toward where the thief is heading". **Which one to follow, when to wait and when to give up a chase is learned**, not scripted. The baselines can only chase.
- *Small and layout-independent:* 1,000 states train in minutes, every state gets visited, and the Q-table is easy to inspect.
- *Honest weaknesses:* aliasing (the same state in different rooms), the "likely target" is a simple guess, and memory is a single tile.

**Ablation (spec §4.2 extension):** **S1 = no memory** (REMEMBERS is folded into NO CLUE) vs **S2 = with memory**. The prototype showed memory is what lets the learning guard beat the chaser.

#### Reward (for each guard action)
| Term | R1 | R2 (recommended) |
|---|---|---|
| Each turn | −1 | −1 |
| Walked into a wall (stays put) | −10 | −10 |
| Catch | +20 | +20 |
| Thief escapes with a gem | 0 | **−20** |

**Loophole R2 fixes:** under R1, when a catch looks unlikely, a quick escape ends the episode sooner and saves −1 penalties, so "let them go" can look attractive. The −20 makes escapes explicitly bad. We train both and compare.

**A loophole we prevented in the rules:** with one gem, "stand on the gem" guarantees a dawn timeout. Two gems and two exits remove that degenerate strategy (diary entry, report Discussion).

#### Algorithm: tabular Q-learning (Watkins and Dayan, 1992)

$$
Q(s,a) \leftarrow Q(s,a) + \alpha \Big[\, r + \gamma \max_{a'} Q(s',a') - Q(s,a) \,\Big]
$$

- On catch or escape the target is just `r` (no future).
- **Dawn timeout is a cut-off, not a real end** (the guard can't see the clock), so the target keeps the future term (Pardo et al., 2018).
- Epsilon-greedy with **random tie-breaking**.

One training step, from the guard's point of view:

```text
s = encode_state(game)                  # after the thief moved and the guard sensed
a = agent.choose_action(s, epsilon)
hit_wall = game.move_guard(a)
r = -10 if hit_wall else -1
if caught:                 r += 20;  done = True
else:
    game.end_turn()                     # may reach dawn → cut-off, not done
    game.move_thief(bot)
    if caught:             r += 20;              done = True
    elif escaped:          r += ESCAPE_PENALTY;  done = True   # 0 in R1, -20 in R2
game.update_senses();  s_next = encode_state(game)
agent.update(s, a, r, s_next, done)
```

#### Starting hyperparameters (tuned in Task 2.7)
| Parameter | Start | Meaning |
|---|---|---|
| α | 0.1 | How much each experience changes the table |
| γ | 0.95 | How much future rewards count |
| ε | 1.0 → 0.05 over the first 70% of episodes | Explore first, then exploit |
| Episodes per run | 40,000 | One episode = one game (≈1.5 minutes per run) |
| Max turns | 60 | Dawn |
| Training seeds | 0–4 | Five runs per configuration |
| Evaluation seeds | 100–104 | Never used in training |

**Training opponents:** each episode picks a random museum, a random thief bot (novice / average / expert), a random guard post, and random senses from the five difficulty levels ((vision, hearing) = (2,1), (3,2), (4,3), (6,4), (8,5)), so one guard works at every level.

### 4.5 Thief bots and baseline guards

**Thief bots** (training opponents and DDA evidence, spec §5.4):

| Bot | Behaviour | Random moves |
|---|---|---|
| Random | Random legal moves | 100% (sanity checks only) |
| Novice | Nearest gem, then nearest exit; ignores the guard | 30% |
| Average | Same route choice, but steps around the guard | 10% |
| Expert | Steps around the guard **and** picks the gem/exit it reaches furthest ahead of the guard; waits quietly when blocked | 5% |

**Baseline guards** (M6; rubric C3 baseline = 2 marks). All use **only what the guard senses**, the same information as the RL guard, so the comparison is fair:

| Guard | Behaviour | Role |
|---|---|---|
| Random | Random action | Lower bound |
| Greedy | Straight line toward the last sensed position; no route planning; waits without a clue | Simple scripted NPC |
| Chase | Shortest path to the last sensed position; back to its post without a clue | **Strong hand-written baseline** |

### 4.6 DDA design (Criterion C3, 10 marks)

- **Type:** parameter-level adaptation (spec §3.3), driven by a performance measurement. **Optional extension:** add opponent-pool adaptation by also swapping Q-table snapshots (early / mid / final training) at the lowest levels, and compare the two approaches.
- **Difficulty indicator:** thief escape rate over the last 10 games (escaped = 1; caught or dawn = 0).
- **Target band:** 40%–60%.
- **Mechanism:** a 5-level ladder. The Q-table never changes; only the guard's senses and reliability do. RL gives competence; DDA controls challenge.

| Level | Name | Vision | Hearing | Mistake rate | Speed |
|---|---|---|---|---|---|
| 1 | Very Easy | 2 | 1 | 50% | 0.5× (moves every other turn) |
| 2 | Easy | 3 | 2 | 25% | 1× |
| 3 | **Normal (start)** | 4 | 3 | 10% | 1× |
| 4 | Hard | 6 | 4 | 0% | 1× |
| 5 | Very Hard | 8 | 5 | 0% | 1.5× (extra move every 2nd turn) |

Starting guesses from the prototype; Task 3.1 calibrates them. A "mistake" means a random action instead of the best one.

**Update rule, after every game:** keep the last 10 results; once 10 games are in and at least 5 games have passed since the last change, go up a level if the rate is above 60% and down a level if below 40%.

- Changes happen **between games only**, never mid-game (fairness, ethics).
- **Visible in live play:** guard colour per level, the shaded view grows or shrinks with vision, and the overlay shows level and escape rate.

### 4.7 Interpretability (Criterion C4)

1. **Live overlay** (side panel, toggle `D`):
   ```text
   GAME 14 | Vault | Turn 23/60 | Level 4 Hard (vision 6, hearing 4)
   Escape rate (last 10): 5/10 = 50%   target 40-60%
   GUARD SENSES: heard footsteps to the LEFT | gem stolen: YES
   LIKELY TARGET: west exit, 5 steps, path Down      (state #614)
   Q: Up -6.2 | Down 4.1 | Left 2.3 | Right -7.0 | Wait 1.8
   ACTION: DOWN (best)      last reward -1
   WHY: The gem is gone and the thief was heard to the left, so the guard
        heads for the west exit instead of chasing the noise.
   ```
2. **The "WHY" sentence**, generated from the state and Q-values (spec option "short written explanations").
3. **Policy arrow maps:** for a fixed scenario (e.g. gem stolen, thief last heard near the west gem), draw the guard's best action on every floor tile, early vs late training.
4. **Guard-position heat maps:** where the guard spends its time, early vs late. These should show it learning to hold choke points near the exits, which is direct visual evidence of planning (spec option "trajectory visualisation").

### 4.8 Experiments

| ID | Experiment | Set-up | Output |
|---|---|---|---|
| E1 | Learning curve | Final config, 5 seeds × 40,000 episodes | Catch rate vs episode, mean ± std band |
| E2 | Ablation | S1/S2 (memory) × R1/R2 (escape penalty), 5 seeds each | Learning curves + final catch rates |
| E3 | Baseline comparison | Random, Greedy, Chase, Q (ε = 0) vs each thief, each museum, 600 games | Bar chart + table |
| E4 | DDA adaptation | 3 thieves × DDA on vs off (fixed Normal) × 5 seeds × 200 games | Rolling escape-rate traces with 40–60% band |
| E5 | Interpretability | Snapshots at 1,000 / 5,000 / 40,000 episodes | Arrow maps + heat maps |
| E6 | Generalisation | Train on 2 museums, test on the third | One table row in Discussion |
| E7 | Human demo | You play 20–30 games with DDA on | Log + screenshot, labelled anecdotal |

Every figure caption must say "bot" or "human" (spec §5.4).

**Known finding to investigate in Week 2:** in the prototype, the learning guard beat Chase overall but did *worse* against the expert in Gallery (11–25% vs 31% catches). Analysing why (Gallery's gems are close to the entrance, so "predict the target" helps less) is good material for the Discussion.

---

## 5. Week-by-week plan

### WEEK 1: Setup, environment, controls, bots (~16 h)

The code for Week 1 is written and tested. Your job is to run it, understand it and record decisions. The step-by-step guide is the **Museum Heist Week 1** checklist.

| Task | What you do | Done when |
|---|---|---|
| 1.1 Setup (done) | Python 3.12, VS Code, virtual environment, libraries, Git/GitHub, Overleaf | `import pygame, numpy, matplotlib` works; first commit pushed |
| 1.2 Layouts | Run and read `layouts.py`, `config.py` | `python layouts.py` shows 3 museums, "all connected" |
| 1.3 Rules and senses | Play in the terminal; read `env.py`; run tests | `python -m pytest` → 18 passed |
| 1.4 Window | Play `play.py`; read `renderer.py`, `play.py` | A friend can play without explanation |
| 1.5 Thieves | Watch the bots; read `thieves.py` | The expert visibly steers around the guard |
| 1.6 Baselines | Run `evaluate.py`; read `guards.py` | Table printed; interpreted in the diary |
| Review | Diary (3 design decisions in 0.1), commit, tag `week1` | Explain-it-back answers written |

**Week 1 explain-it-back questions:**
1. Why does `env.py` not import PyGame?
2. Why are there two gems and two exits instead of one of each?
3. When does the guard hear the thief, and why is waiting silent?
4. Why must the baseline guards use `last_known` instead of the thief's real position?

### WEEK 2: State, Q-learning, headless training (18 h)

| Task | Hours | What | Done when |
|---|---|---|---|
| 2.1 RL theory | 2 | Agent, state, action, reward, Q-value, Bellman, ε-greedy; three Q-updates by hand | You can explain `Q[s, a]` without notes |
| 2.2 `state.py` | 2.5 | `encode_state(game, use_memory)`, `describe_state(index)` | Tests: indices in range; walls block sight → different state; memory on/off |
| 2.3 Rewards | 1.5 | Reward values + `REWARD_SCHEME` (R1/R2) in config | Test: step −1, wall −10, catch +19, escape (R2) −21 |
| 2.4 `q_agent.py` | 3 | Q-table, ε-greedy with random ties, update, save/load | Hand calculation = code |
| 2.5 `train.py` | 3 | Training loop, random senses/posts, CSV log, snapshots | 40,000 episodes finish in a few minutes |
| 2.6 Sanity checks | 2 | Open-room test; inspect Q-values; bug checklist | Curve rises and flattens |
| 2.7 Tuning + ablation | 2 | α, γ, ε schedule one at a time; S1/S2 × R1/R2 × 5 seeds | Diary hyperparameter table; final config chosen on evidence |
| 2.8 Evaluate | 2 | Add QGuard to the table; watch it play | Q beats Chase on at least 2 of 3 thieves (or analysed if not) |

**Explain-it-back:** What does `Q[s, a] = 7.4` mean? Why is the dawn timeout not treated as "done"? Why does memory help so much? Why 5 seeds?

### WEEK 3: DDA, overlay, logging, plots, maps (18 h)

| Task | Hours | What |
|---|---|---|
| 3.1 Calibrate ladder | 1.5 | 5 levels × 3 thieves × 300 games; adjust until every thief crosses 40–60% |
| 3.2 `dda.py` | 3 | `DDAController`; tests with fake win/loss sequences |
| 3.3 Wire DDA in | 2.5 | Apply level settings each game; guard colour + view size; `--no-dda` |
| 3.4 Overlay | 2.5 | Side panel with state in words, Q-values, WHY line; screenshot to `figures/` |
| 3.5 Logging | 1.5 | One CSV row per game (human and bot) |
| 3.6 `simulate_dda.py` | 2.5 | Experiment E4 + summary CSV |
| 3.7 `plots.py` | 2.5 | Fig A learning/ablation curves, Fig B baselines, Fig C DDA traces |
| 3.8 `visualise_policy.py` | 2 | Arrow maps + heat maps, early vs late |

**Explain-it-back:** Why a 10-game window and a band? What stops ping-ponging? Why doesn't DDA change the Q-table? How do we draw arrows when the state is relative?

### WEEK 4: Report, README, packaging (18 h)

Freeze code (tag `v1.0`) → Overleaf skeleton → Methodology (4 h) → Results (3 h) → Background (1.5 h) → Discussion, Limitations, Ethics, Future work (2.5 h) → cut to 3 pages (2 h) → Appendix incl. **generative-AI declaration** (1 h) → README + pinned requirements (2 h) → clean-machine test (1.5 h).

---

## 6. Report blueprint (3 pages, excluding references and appendix)

| Section | Pages | Must contain |
|---|---|---|
| 1. Background | 0.4 | Q-learning; RL and DDA in games; flow; stealth/pursuit as an RL problem; objective |
| 2. Methodology | 1.1 | Rules and senses; state/action/reward + justification; algorithm + hyperparameters; DDA indicator, band, ladder; interpretability; who played and how many episodes; small screenshot |
| 3. Results | 0.7 | Learning curves + ablation; baseline table/chart; DDA traces; arrow map / heat map |
| 4. Discussion | 0.35 | Interception vs chasing; why memory matters; the Gallery weakness; the guard as an agent (learning, planning, adaptation) |
| 5. Limitations, Ethics, Future work | 0.35 | Honest limits; 2+ ethics issues; realistic extensions |

**Ethics material specific to this project** (cover at least two):
- **Transparency and manipulation:** hidden DDA makes wins feel earned while the system steers outcomes. We show the level on screen, disclose DDA in the README, and offer `--no-dda`.
- **Fairness and fun:** a guard that suddenly hears through walls or moves faster can feel like cheating. Changes happen only between games and are capped; sight still respects walls.
- **Data and privacy:** we store only win/loss per game, locally, with no identifiers. Learning from real players would need consent and anonymisation (GDPR).
- **Bias and generalisation:** trained only against scripted thieves; human tactics (e.g. long silent waits) may exploit it. Three bot types are not real player diversity.
- **Wider relevance:** stealth/pursuit learning resembles surveillance and security applications; "measure and adjust" loops in education or recommendation can optimise engagement over wellbeing.

**Suggested references** (Harvard; verify each on Google Scholar before citing): Watkins and Dayan (1992); Sutton and Barto (2018); Hunicke (2005); Andrade et al. (2005); Csikszentmihalyi (1990); Zohaib (2018); Yannakakis and Togelius (2018); Pardo et al. (2018); Amodei et al. (2016). Optional, for the pursuit-evasion point: Isaacs, R. (1965) *Differential Games*. New York: Wiley.

---

## 7. How we work together

1. You name the task. 2. I explain the idea in plain English. 3. You run the code and paste the output or error. 4. I ask one or two check questions; you answer in your own words. 5. You commit. 6. You add a diary line.

**Coding standards:** every number in `config.py`; a docstring on every file and function; short functions; descriptive names; `pathlib` for file paths (Windows-safe).

**Academic integrity:** declare generative-AI use in the appendix and keep `notes/ai_use_log.md` up to date. You must be able to explain every line. The explain-it-back questions are viva practice.

---

## 8. Risks and cut list

| Risk | Early warning | Response |
|---|---|---|
| Guard doesn't learn | Flat curve after 10,000 episodes | Open-room test; bug checklist; check rewards by hand |
| Q loses to Chase | Task 2.8 table | Compare S1/S2; more episodes; analyse honestly (spec §8 allows it) |
| DDA ping-pongs | Level changes nearly every game | Longer cooldown; justify a slightly wider band |
| Ladder can't reach the band for one thief | Task 3.1 table | Adjust levels; otherwise report as a finding |
| Windows blocks libraries | "Application Control policy" error | Smart App Control off (done) |
| Report over 3 pages | Overleaf page count | Subfigures; move tables to appendix |
| Falling behind | Week milestone missed | Cut list, then buffer week |

**Cut list** (drop from the top first): opponent-pool DDA extension → generalisation test (E6) → heat maps (keep arrow maps) → 5 seeds to 3 → ablation down to S1R1 vs S2R2.

Never cut: M1–M8, the clean-machine README test, the ethics paragraph.

---

## 9. Final submission checklist

**Prototype (C1):** `python play.py` works from a fresh clone using only the README · controls and goal on screen and in README · win/lose and score displayed · difficulty change visible (colour, view size, overlay) · bot watch mode works

**RL (C2):** state/action/reward documented and justified · Bellman update from scratch with a hand-calculation test · hyperparameters and seeds in appendix · results from 5 seeds as mean ± std · Q-tables in `models/`

**DDA (C3):** indicator, band and ladder precisely defined · learning curve · DDA traces for 3 thief types, on vs off · baseline comparison (Random, Greedy, Chase)

**Interpretability, analysis, ethics (C4):** overlay screenshot · arrow map and heat map early vs late with one tile explained · at least one failure analysed (camping, unbalanced layouts, Gallery) · 2+ ethics issues tied to this game

**Report (C5):** ≤ 3 pages, template followed · every figure referenced and labelled bot/human · Harvard references verified · generative-AI declaration

**Package:** README, pinned requirements, `models/`, `results/`, `figures/` · single archive or repository link as specified
