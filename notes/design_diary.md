# Design diary: Museum Heist

## Timeline

| Date | What happened |
|---|---|
| 10–12 Oct | Set up Python, VS Code and the project. First version was a maze chase. |
| 12 Oct | Switched from the maze chase to a museum heist (see 1). Defined the game rules, three museums, thief bot behaviours and baseline guard requirements. |
| 25 Oct | Trained the learning guard (Q-learning), ran the ablation (S1/S2 × R1/R2) and the hyperparameter sweep. |
| 26 Oct | Added difficulty adjustment (DDA), calibrated the level ladder, made the figures and the "how the guard thinks" panel. |
| 28 Oct | Paris museum look; manual difficulty buttons; five treasures with points, statues and benches; all text in English. Re-tuned the museums and re-ran every experiment. |
| 2–3 Nov | Played my 20-game human session (Fig F), took the game screenshot. |
| 4–5 Nov | Checked the whole project against the requirements; added the museum rotation (the next museum after each game); fixed the controls box overflowing; wrote the README with pinned library versions; ran a clean-machine test from a fresh clone (43 tests passed, game ran). |
| 9–10 Nov | Changed the controls so that pressing a move into a wall, statue or bench does nothing and costs the player no turn. |

## 1. Why a heist instead of a maze chase?

In the first version the guard simply chased the player through a maze. When we
tested it, the expert bot escaped even a perfect shortest-path chaser 100% of the
time, because on a maze with loops an evader moving at the same speed can always
run around a loop. That left the guard nothing to learn. In the heist the thief
has to go to certain places (a treasure, then an exit), so the guard can learn to
get there first and cut the thief off instead of only chasing. I also wanted a
game that wasn't too easy or straightforward.

## 2. Why is the guard the one that learns?

The assignment asks for an NPC trained with reinforcement learning, and the guard
is the NPC the player plays against. The thief is the player: me with the
keyboard, or the novice/average/expert bots for training and experiments (the spec
allows bots for this). The guard has real decisions with trade-offs: chase the
thief, cut it off at an exit, or hold a corridor. That makes its learned behaviour
interesting to compare with hand-written guards.

## 3. What the guard can sense, and why not the thief's real position

- Sight: it sees the thief within its vision radius, but only if no wall blocks the line.
- Hearing: it hears footsteps within its hearing radius, through walls, but only if
  the thief moved that turn (waiting is silent).
- Memory: it remembers the last tile where it sensed the thief, and forgets it after
  searching there.
- Silent alarm: it knows when any treasure has been taken (but not where the thief is).
- The floor plan of the museum.

We didn't give it the thief's true position because a real guard couldn't know
that, and the spec says to avoid "perfect knowledge". It would also make the game
unfair and remove the stealth: hiding and waiting quietly would be pointless.

## 4. The reward

| Event | Reward | Why |
|---|---|---|
| Every turn | −1 | Faster catches are better |
| Guard walks into a wall | −10 | Don't waste moves |
| Catching the thief | +20 | The goal |
| Thief escapes (R2) | −20 | Letting the thief go is bad |

These rewards are only for the guard during training. The player (the thief) has
no reward; it isn't learning.

What went wrong with R1 (no escape penalty): the game ends when the thief escapes,
so a quick escape also ends the −1 step penalties. That meant letting the thief go
early could look "cheaper" to the guard than a long chase: a reward loophole. R2
fixes this by making escapes clearly bad. In the ablation the escape penalty helped
most against the average bot (S1R2 18% vs S1R1 29% escapes; S2R2 22% vs S2R1 44%).

## 5. Why five treasures with points?

- With one gem, the guard could just stand on it until dawn and win every game
  ("camping"), so we used two gems and two exits.
- When I played, one or two prizes felt too simple, like we hadn't tried. So each
  museum now has five treasures: two vases (100 points), two paintings (300) and
  crown jewels (500). The thief scores only if it escapes, and loses everything if
  caught.
- This adds a real choice for the player: grab more for more points, or escape
  while it's safe. The bots differ in greed too (novice takes 1, average up to 2,
  expert up to 3 if it's safe).
- Statues and benches make the museums fuller; they block movement like walls.
- After the change we re-tuned the museums by simulation against the Chase guard
  and re-ran every experiment.

## 6. My play session (20 games, difficulty on Auto)

- I escaped in 14 of 20 games (70%). The guard caught me or I ran out of time in
  games 4, 5, 6, 8, 11 and 14.
- My escape rate was inside the 40–60% band for most of games 5–15, so the level
  stayed at 3 (Normal).
- At game 16 my rate reached 70%, so the guard went up to level 4 (Hard). I ended
  at 80%; the 5-game cooldown meant it couldn't go up again before game 21.
- How it felt: the guard wasn't that witty at Normal. Sometimes I felt I had to let
  it win, and sometimes it stayed in one place while I walked once or twice.
- Why it waits: Wait is one of its five actions, and nothing forces it to move
  (the thief can wait too). It learned that holding a corridor is often worth
  more than walking around blindly, especially when it only has an old memory
  of where I was. In tests it waits in about 16% of turns (24% when it only
  remembers me). Some of those waits are smart ambushes, but some are a
  limitation: its memory is a single tile, so it has no real search pattern.
- Why not just train it longer: we tested a guard trained 3 times longer (120,000
  games). It wasn't better against the bots, so training length isn't the
  problem. It learned from bots only, and I play differently (silent waits,
  baiting it). Raising the difficulty is DDA's job, and it did that at game 16.

## 7. Other decisions and problems

| Decision or problem | Why / what we did |
|---|---|
| Expert bot given 5% random slips | A perfect expert could never be caught, so the guard had nothing to learn from |
| Three random guard posts per museum | One fixed post gave 0% escapes in one draft museum and 99% in another |
| Added memory to the state | Without it the guard trailed Chase against the average bot in the prototype |
| Bug: the "no memory" version still used memory | Found during the ablation, fixed, the 10 S1 runs retrained |
| Bug: an extra "sense" step at the end of each turn | Changed the results; found because the table changed; removed |
| Kept α = 0.1, γ = 0.95 | No value in the sweep beat the default by more than seed noise |
| Escape rate as the main measure | The guard often holds a corridor until dawn (28% of games vs the average bot), so catch rate undersells it |
| 2D instead of 3D | The spec rewards the AI, not graphics; 2D kept the focus on the guard |
| Player moves into walls are ignored | A slip of the finger used to cost a turn and give the guard a free move. Now nothing happens. This is a fairness change for the human player; it didn't affect any results, because the bots never walk into walls |
| Manual difficulty buttons (my idea) | Seeing "Normal" made me want to change it myself; Auto/Manual makes the DDA transparent to the player |
