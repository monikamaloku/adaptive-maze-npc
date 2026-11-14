# AI Use Log

**Tool:** Claude (Anthropic), used through the Claude app, 10 October–14 November 2026.

### Summary of AI use

I used Claude (Anthropic) as a development assistant throughout this project. I developed the project concept, selected the game environment, established the main requirements and made the key design decisions concerning the reinforcement learning formulation, NPC behaviour, reward structure, dynamic difficulty adjustment (DDA) and experimental evaluation.

Claude assisted with translating these design decisions into code, recommending suitable implementation approaches, explaining technical concepts and troubleshooting development issues. It generated most of the implementation and the automated tests. I directed the development process, evaluated the suggested approaches, identified issues, requested changes and made decisions about which modifications to retain.

I conducted the practical testing and evaluation with Claude's assistance, including running the training experiments, ablation study, hyperparameter sweep and DDA simulations. I made decisions about which experiments to conduct, examined the results, identified areas requiring improvement and worked through the necessary changes with Claude. I also carried out human gameplay testing, identified behavioural and interface issues, and verified the final implementation through repeated testing.

For the final academic deliverables, I independently prepared the README, technical report, design notes and demonstration explanation, using my understanding of the project and the results from my experiments. I consulted structural examples during preparation but developed the final content myself.

### Development and AI assistance record

| Date | My contribution | Claude's assistance |
|---|---|---|
| 10–12 Oct | Established the project direction, explored possible game concepts and selected the museum heist environment. Defined the initial game requirements and intended NPC behaviour. | Helped explore possible game concepts, explained the development setup and suggested implementation approaches. Assisted with the initial implementation of the game environment, bots and baseline guards. |
| 25 Oct | Worked through the initial training, ablation study and hyperparameter experiments, examining the results and identifying the need for more developed thief and guard characters. | Guided the experimental process, explained the training and evaluation approaches, and assisted with implementing the Q-learning algorithm, state representation, training procedures and evaluation code. |
| 26 Oct | Worked on the DDA calibration and simulation experiments, examining the results and figures. | Guided the calibration process and assisted with implementing the DDA controller, NPC decision-explanation panel and plotting utilities. |
| 28 Oct | Decided on the Paris museum theme and specified further gameplay requirements, including manual difficulty controls, multiple treasures with different point values, more developed museum environments and English-language interface text. Repeated the training and evaluation experiments following the changes, with Claude's assistance. | Assisted with implementing the requested changes, adjusting the museum environments through simulation and updating the experimental implementation. |
| 2–3 Nov | Conducted a 20-game human-play session, recorded the results, captured the prototype screenshot and identified an outdated message in the information panel. | Assisted with correcting the figure axis and updating the outdated panel message. |
| 4 Nov | Reviewed and tested the complete project with Claude's assistance. Identified that the guards were too passive and sometimes remained stationary, and discussed improvements to NPC behaviour and museum variation. | Assisted with analysing the behaviour, investigating the issues, implementing the museum rotation, reviewing project files, removing unused code and comments, and testing a longer training run. |
| 5 Nov | Reviewed the project against the requirements, identified an interface overflow issue and conducted a clean-machine test using a fresh clone and the README instructions. Verified that all 43 tests passed and that the game launched successfully. | Assisted with the requirements review, resolving the interface issue, preparing the dependency information and checking the software versions. |
| 9–10 Nov | Identified an issue with movement into walls consuming a turn and tested the corrected gameplay behaviour. | Assisted with investigating and modifying the movement implementation so that invalid moves into walls are ignored. |
| 13–14 Nov | Prepared the final technical report, README and design notes in my own words. Reviewed the project against the assessment requirements and prepared and recorded the demonstration video. | Provided technical explanations, guidance and structural examples during the final preparation stage and assisted with checking the final materials. |

### Verification and responsibility

I directed the development process and made the final decisions regarding the game design, reinforcement learning formulation, DDA approach and experimental evaluation, with Claude providing technical guidance and implementation assistance. I worked with Claude to conduct the training and evaluation experiments, examine the resulting figures and logs, investigate unexpected NPC behaviour and improve the prototype.

I tested the game through simulated and human-controlled play, checked the implementation against the project requirements and performed a clean-machine test to verify reproducibility. Throughout development, I reviewed the code, asked for explanations of technical components and worked to understand the underlying reinforcement learning and DDA mechanisms. I remain responsible for understanding the submitted implementation, the design decisions, and the accuracy of the reported results.