"""Central settings for the Museum Heist project.

Every number the game uses lives here, so nothing is hidden in the code
("no magic numbers"). Later weeks add rewards, hyperparameters and DDA levels.
"""

# --- Grid ---
GRID_SIZE = 9            # the museum is GRID_SIZE x GRID_SIZE tiles
CELL_SIZE = 64           # pixels per tile in the PyGame window
PANEL_HEIGHT = 140       # pixels for the info panel under the museum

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
BASELINE_SEED = 0        # random seed, so the table is the same every run

# --- Window timing ---
FPS = 30                 # how many times per second the window is redrawn
BOT_DELAY_MS = 350       # pause between turns when watching a bot
GAME_OVER_PAUSE_MS = 1500  # pause before a bot starts the next game

# --- Colours (red, green, blue), used by the renderer ---
COLOUR_FLOOR = (232, 228, 220)
COLOUR_WALL = (58, 56, 66)
COLOUR_EXIT = (110, 190, 120)
COLOUR_GEM = (240, 190, 40)
COLOUR_THIEF = (50, 100, 230)
COLOUR_GUARD = (215, 50, 50)
COLOUR_VISION = (255, 215, 120)   # tint on tiles the guard can see
COLOUR_MEMORY = (215, 50, 50)     # ring where the guard thinks the thief is
COLOUR_GRID_LINE = (200, 196, 188)
COLOUR_PANEL = (30, 30, 40)
COLOUR_TEXT = (240, 240, 240)
