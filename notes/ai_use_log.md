# AI use log

Tool: Claude (Anthropic), used through the Claude app, 10 October to November 2026.

Summary: I used Claude (Anthropic) as a development assistant throughout the
project. It helped me explore design options, understand technical concepts,
plan the implementation and troubleshoot issues. It generated the majority of
the source code and automated tests, which I reviewed, tested and requested
changes to throughout development. I made the final design decisions,
conducted the training and evaluation experiments, played and tested the
prototype, and verified the results independently. Claude also produced
example versions of the README, design notes, technical report and
demonstration script so I could see the expected structure and content. I
wrote the final documentation, technical report and demonstration explanation
myself, and used Claude only to check them at the end.

| Date | What I did | What Claude did |
| --- | --- | --- |
| 10–12 Oct | Set up Python, VS Code and the project; asked for a less common, harder game than a plain maze; chose the heist idea | Proposed the plan, explained setup steps; suggested the museum heist; wrote the first game rules, bots and baseline guards |
| 25 Oct | Ran training, the ablation and the hyperparameter sweep; asked for a redesign with proper thief and guard characters | Wrote the Q-learning, state encoding, training and evaluation code; drew the characters |
| 26 Oct | Ran the DDA calibration and simulation, made the figures | Wrote the DDA controller, the "How the guard thinks" panel and the plotting scripts |
| 28 Oct | Chose a Paris theme; asked for manual difficulty controls in the panel, several treasures with points, fuller museums and English text; kept 2D; retrained and re-ran every experiment (results matched Claude's exactly) | Implemented these changes, re-tuned the museums by simulation, updated the report outline |
| 2–3 Nov | Played a 20-game human session (Fig F); took the game screenshot; spotted a stale panel message | Fixed the Fig F axis and the panel message; drafted the design diary from my answers and our chat |
| 4 Nov | Sent my whole project for a full check; found the guard too easy and noticed it waits in place; asked for the museum to change after each game | Compared every file, re-ran all results, removed unused code and stale comments; tested a 3× longer training run; added the museum rotation |
| 5 Nov | Spotted the controls box overflowing; asked for a full requirements check; ran the clean-machine test (fresh clone, README only: 43 tests passed, game ran) | Fixed the controls box; wrote the requirements checklist; drafted the README and pinned the library versions |
| 9–10 Nov | Noticed that walking into a wall still used up a turn; tested the fix | Changed the controls so moves into walls are ignored |
| 13–14 Nov | Studied the example structure; wrote the technical report, README and design notes in my own words; prepared and recorded the demonstration video | Set up the report template; produced example versions of the report, README, notes and video script to show the structure; checked my final versions |

How I checked the AI's work: I re-ran every experiment myself and compared the
numbers, ran the test suite after every change, played the game, and read each
file so I can explain how it works.
