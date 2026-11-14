# Museum Heist: a learning guard with dynamic difficulty

A turn-based stealth game set in a Paris museum at night. You play the thief:
steal treasures and escape before dawn. The guard is an NPC trained with
tabular Q-learning (written from scratch in NumPy). It only knows what it can
see, hear and remember. A dynamic difficulty adjustment (DDA) system watches
your escape rate and makes the guard sharper or weaker to keep the game in a
40-60% escape band.

![Game screenshot](figures/game_screenshot.png)

## Requirements

- Python 3.12 (tested with 3.12.10 on Windows 11)
- The libraries in `requirements.txt`: NumPy 2.5.4, pygame 2.6.1,
  Matplotlib 3.11.2, pytest 9.1.1

No GPU is needed. The trained guard is included in `models/`, so the game runs
without retraining.

## Installation

Windows (PowerShell):

```
git clone https://github.com/monikamaloku/adaptive-maze-npc.git
cd adaptive-maze-npc
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

If PowerShell blocks the activation script, run
`Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned` first.

macOS / Linux:

```
git clone https://github.com/monikamaloku/adaptive-maze-npc.git
cd adaptive-maze-npc
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Check the install with `python -m pytest` (expected: `43 passed`).

## How to play

```
python play.py
```

**Goal:** steal at least one treasure and leave through a green EXIT before
dawn (turn 60). Treasures are worth points: vase 100, painting 300, crown
jewels 500. You only keep the points if you escape; if the guard catches you,
you lose the whole bag. After each game the next museum comes up (Grand
Gallery, Twin Wings, The Vault). Walls, statues and benches block the way;
pressing a move into them does nothing and costs no turn.

**The guard** sees you within its vision radius unless a wall is in the way
(lit tiles show what it can see), hears you move within its hearing radius,
even through walls (waiting is silent), remembers where it last sensed you,
and is alerted when a treasure is taken.

**Controls**

| Key | Action |
| --- | --- |
| Arrow keys / WASD | Move |
| Space | Wait (silent; uses up your turn) |
| R | Next game (or restart the current one) |
| 1 / 2 / 3 | Grand Gallery / Twin Wings / The Vault |
| + / - (or the panel buttons) | Make the guard harder / easier (switches to Manual) |
| M (or the Auto / Manual buttons) | Turn automatic difficulty on / off |
| Tab | Show / hide the "How the guard thinks" panel |
| Esc | Quit |

**Other ways to run it**

| Command | What it does |
| --- | --- |
| `python play.py --thief expert` | Watch a thief bot play (`novice`, `average` or `expert`) |
| `python play.py --guard chase` | Play against a hand-written guard (`random`, `greedy`, `chase`) |
| `python play.py --no-dda --level 4` | Fixed difficulty level (1-5) |
| `python play.py --same-museum --layout Vault` | Stay in one museum |

Every finished game is logged to `results/play_log_<date>_<time>.csv`.

## How the guard learns

- **State (1,000 states):** what the guard senses about the thief (sees it:
  direction and distance; hears it: direction; remembers it: direction to the
  last sensed tile; or no clue), whether loot has been taken, and the direction
  and distance to the treasure or exit the thief is most likely heading for.
- **Actions:** Up, Down, Left, Right, Wait.
- **Reward:** -1 per turn, -10 for walking into a wall, +20 for a catch,
  -20 if the thief escapes.
- **Training:** 40,000 games against novice, average and expert thief bots,
  with a random museum, guard post and senses level each game. Learning rate
  0.1, discount 0.95, epsilon from 1.0 to 0.05 over the first 70% of games.
  Training seeds 0-4; evaluation seeds 100-104. All settings are in `config.py`.

## How the difficulty adapts

Parameter-level DDA (`dda.py`). The indicator is the thief's escape rate over
the last 10 games, with a target band of 40-60%. Above the band the guard goes
up one level; below it, down one. There is no change before 10 games, there are
at least 5 games between changes, and changes happen only between games. The
learned Q-table never changes.

| Level | Vision | Hearing | Random mistakes | Speed |
| --- | --- | --- | --- | --- |
| 1 Very Easy | 2 | 1 | 50% | moves every other turn |
| 2 Easy | 3 | 2 | 25% | normal |
| 3 Normal (start) | 4 | 3 | 10% | normal |
| 4 Hard | 6 | 4 | 0% | normal |
| 5 Very Hard | 8 | 5 | 0% | extra move every 2nd turn |

## Reproducing the results

The trained tables and all results are already included. To regenerate them,
run these in order (times measured on a 4-core laptop):

| Command | Output | Time |
| --- | --- | --- |
| `python train.py --all` | 20 Q-tables (4 designs x 5 seeds) in `models/`, training logs in `results/` | ~50 min |
| `python train.py --tune` | 4 runs with other learning rates / discounts | ~7 min |
| `copy models\q_S2R2_seed4.npy models\guard_q_table.npy` | The guard used by the game (`cp` on macOS/Linux) | - |
| `python evaluate.py` | Catch / escape / dawn rates: every guard vs every bot | ~1 min |
| `python evaluate.py --ablation` | Memory and escape-penalty ablation, mean +/- std over 5 seeds | ~5 min |
| `python evaluate.py --tuning` | Hyperparameter sweep table | ~1 min |
| `python evaluate.py --report` | Baseline comparison for Fig B (`results/summary_baselines.csv`) | ~3 min |
| `python calibrate_dda.py` | Escape rate at each fixed level (`results/dda_calibration.csv`) | ~2 min |
| `python simulate_dda.py` | DDA on vs off for each bot (`results/dda_summary.csv`) | ~10 min |
| `python plots.py` | Figs A, B, C, F in `figures/` | <1 min |
| `python visualise_policy.py` | Figs D, E in `figures/` | ~1 min |

Results are deterministic for a given seed. Main results (thief escape %,
bot thieves, mean over 5 seeds):

| Guard | Novice | Average | Expert |
| --- | --- | --- | --- |
| Chase (best hand-written) | 28.4 | 59.0 | 71.7 |
| Q-learning (S2R2) | 19.2 | 21.5 | 49.1 |

With DDA on, all three bot types end at 47-50% escapes.

## Project structure

| File | Contents |
| --- | --- |
| `config.py` | Every setting: grid, rewards, hyperparameters, seeds, DDA levels |
| `layouts.py` | The three museums as text grids, plus a connectivity check |
| `env.py` | Game rules and the guard's senses (no PyGame) |
| `state.py` | Turns what the guard senses into a state number |
| `q_agent.py` | Tabular Q-learning |
| `train.py` | Headless training |
| `guards.py` | The learning guard and the Random, Greedy and Chase baselines |
| `thieves.py` | Novice, average and expert thief bots |
| `dda.py` | Dynamic difficulty adjustment |
| `explain.py` | Plain-English explanation of each guard decision |
| `play.py`, `renderer.py` | The game window |
| `evaluate.py`, `calibrate_dda.py`, `simulate_dda.py` | Experiments |
| `plots.py`, `visualise_policy.py` | Report figures |
| `game_log.py` | CSV logging of finished games |
| `tests/` | 43 unit tests (`python -m pytest`) |
| `models/` | Trained Q-tables |
| `results/` | Training logs, experiment tables, play logs |
| `figures/` | Report figures (PDF and PNG) and the screenshot |
| `notes/` | Design diary |

## Acknowledgements

Built with NumPy, pygame and Matplotlib. Developed with the help of Claude
(Anthropic); how it was used is declared in the report appendix.
