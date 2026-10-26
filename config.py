"""Central settings for the Museum Heist project.

Every number the game uses lives here, so nothing is hidden in the code
("no magic numbers"). Later weeks add rewards, hyperparameters and DDA levels.
"""

# --- Grid ---
GRID_SIZE = 9            # the museum is GRID_SIZE x GRID_SIZE tiles
CELL_SIZE = 64           # pixels per tile in the PyGame window
SIDE_PANEL_WIDTH = 330   # pixels for the info panel to the right of the museum

# --- Actions: index -> (row change, col change) ---
# 0 = Up, 1 = Down, 2 = Left, 3 = Right, 4 = Wait. Used by thief and guard.
MOVES = [(-1, 0), (1, 0), (0, -1), (0, 1), (0, 0)]
ACTION_NAMES = ["Up", "Down", "Left", "Right", "Wait"]
WAIT = 4

# --- Game length ---
MAX_TURNS = 60           # "dawn": if the thief hasn't escaped by now, the heist fails

# --- Guard senses (the "Normal" difficulty; DDA changes these in Week 3) ---
VISION_RADIUS = 4        # sees the thief within this many steps, if no wall is in the way
HEARING_RADIUS = 3       # hears the thief moving within this many steps, even through walls

# --- Thief bots: chance of making a random move instead of the planned one ---
NOVICE_NOISE = 0.30
AVERAGE_NOISE = 0.10
EXPERT_NOISE = 0.05

# --- Headless experiments ---
BASELINE_GAMES = 600     # games per (guard, thief) pair in the baseline table

# --- Rewards for the learning guard (one value per guard action) ---
REWARD_STEP = -1         # every action costs a little, so faster catches are better
REWARD_WALL = -10        # walked into a wall (stays put)
REWARD_CATCH = 20        # caught the thief
ESCAPE_PENALTY = {"R1": 0, "R2": -20}   # R2 makes "the thief got away" explicitly bad
REWARD_SCHEME = "R2"     # the recommended scheme; R1 is kept for the comparison

# --- State design ---
DISTANCE_BUCKETS = (1, 3, 6)   # distances 0-1, 2-3, 4-6, 7+ become buckets 0, 1, 2, 3
STATE_VARIANT = "S2"     # S1 = no memory, S2 = remembers the last sensed position

# --- Q-learning hyperparameters ---
ALPHA = 0.1              # learning rate: how much one experience changes the table
GAMMA = 0.95             # discount: how much future rewards count
EPSILON_START = 1.0      # start fully random (explore)
EPSILON_END = 0.05       # end mostly greedy (exploit)
EPSILON_DECAY_FRACTION = 0.7   # epsilon falls linearly over the first 70% of episodes
EPISODES = 40000         # training games per run
SNAPSHOT_EPISODES = (1000, 5000)   # also save the Q-table at these points (for maps)
TRAIN_SEEDS = (0, 1, 2, 3, 4)
EVAL_SEEDS = (100, 101, 102, 103, 104)   # never used for training
# Guard senses during training: (vision, hearing) pairs, one picked per game,
# so the same Q-table works at every difficulty level.
TRAIN_SENSES = ((2, 1), (3, 2), (4, 3), (6, 4), (8, 5))
Q_TABLE_PATH = "models/guard_q_table.npy"   # the table play.py and evaluate.py use

# --- Window timing ---
FPS = 30                 # how many times per second the window is redrawn
BOT_DELAY_MS = 350       # pause between turns when watching a bot
GAME_OVER_PAUSE_MS = 1500  # pause before a bot starts the next game

# (Colours and artwork sizes live at the top of renderer.py.)
