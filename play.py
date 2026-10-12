"""Main entry point: play the heist yourself, or watch a thief bot play.

Examples (type these in the terminal):
    python play.py                        you play (arrow keys or WASD, Space waits)
    python play.py --guard chase          you play against the chasing guard
    python play.py --thief expert         watch the expert thief bot
"""

import argparse

import numpy as np
import pygame

import config
from env import HeistGame
from guards import GUARD_NAMES, make_guard
from layouts import LAYOUTS
from renderer import Renderer
from thieves import THIEF_NAMES, make_thief

KEY_TO_ACTION = {
    pygame.K_UP: 0, pygame.K_w: 0,
    pygame.K_DOWN: 1, pygame.K_s: 1,
    pygame.K_LEFT: 2, pygame.K_a: 2,
    pygame.K_RIGHT: 3, pygame.K_d: 3,
    pygame.K_SPACE: 4,
}
KEY_TO_LAYOUT = {pygame.K_1: "Gallery", pygame.K_2: "Wings", pygame.K_3: "Vault"}
RESULT_MESSAGES = {"caught": "CAUGHT! The guard wins",
                   "escaped": "ESCAPED with the gem!",
                   "timeout": "DAWN! The heist failed"}
SENSE_TEXT = {"sees": "Guard SEES the thief", "hears": "Guard HEARD footsteps",
              "none": "Guard is searching"}


class Session:
    """A run of many games in one window, with a running score."""

    def __init__(self, args):
        """Set up the game, the guard, the optional thief bot and the window."""
        self.rng = np.random.default_rng(args.seed)
        self.game = HeistGame(args.layout)
        self.game.reset(args.layout, self.rng)
        self.guard = make_guard(args.guard)
        self.bot = None if args.thief == "human" else make_thief(args.thief)
        self.delay_ms = args.delay
        self.renderer = Renderer()
        self.score = {"escaped": 0, "caught": 0, "timeout": 0}
        self.result_recorded = False
        self.last_step_ms = 0
        self.game_over_ms = 0

    def new_game(self, layout_name=None):
        """Reset the board for the next game."""
        self.game.reset(layout_name, self.rng)
        self.result_recorded = False

    def play_turn(self, thief_action):
        """One turn: thief moves, guard senses, guard moves."""
        self.game.move_thief(thief_action)
        if self.game.status == "running":
            self.game.update_senses()
            self.game.move_guard(self.guard.choose_move(self.game, self.rng))
            self.game.end_turn()

    def handle_key(self, key):
        """React to one key press. Returns False when the player wants to quit."""
        if key == pygame.K_ESCAPE:
            return False
        if key == pygame.K_r:
            self.new_game()
        elif key in KEY_TO_LAYOUT:
            self.new_game(KEY_TO_LAYOUT[key])
        elif key in KEY_TO_ACTION and self.bot is None and self.game.status == "running":
            self.play_turn(KEY_TO_ACTION[key])
        return True

    def update(self, now_ms):
        """Let the bot move on a timer, record results, auto-restart bot games."""
        running = self.game.status == "running"
        if self.bot and running and now_ms - self.last_step_ms >= self.delay_ms:
            self.play_turn(self.bot.choose_move(self.game, self.rng))
            self.last_step_ms = now_ms
        if self.game.status != "running" and not self.result_recorded:
            self.score[self.game.status] += 1
            self.result_recorded = True
            self.game_over_ms = now_ms
        waited = now_ms - self.game_over_ms > config.GAME_OVER_PAUSE_MS
        if self.bot and self.result_recorded and waited:
            self.new_game()

    def panel_lines(self):
        """The text shown under the museum."""
        who = "You" if self.bot is None else f"Thief bot: {self.bot.name}"
        goal = "Escape with it!" if self.game.carrying else "Steal a gem (gold), then reach an EXIT"
        moves = "Arrows/WASD move, Space waits (silent) | " if self.bot is None else ""
        return [
            f"{who} vs guard: {self.guard.name}   Museum: {self.game.layout.name}"
            f"   Turn {self.game.turn}/{config.MAX_TURNS}",
            f"Goal: {goal}",
            f"{SENSE_TEXT[self.game.guard_senses]}   (yellow = what the guard can see)",
            f"Escapes {self.score['escaped']}   Caught {self.score['caught']}"
            f"   Failed at dawn {self.score['timeout']}",
            f"{moves}R restart | 1/2/3 museum | Esc quit",
        ]

    def banner(self):
        """Big message when a game is over, otherwise None."""
        if self.game.status == "running":
            return None
        extra = "" if self.bot else " (R)"
        return RESULT_MESSAGES[self.game.status] + extra

    def run(self):
        """The main loop: read keys, update, draw, about 30 times a second."""
        clock = pygame.time.Clock()
        keep_going = True
        while keep_going:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    keep_going = False
                elif event.type == pygame.KEYDOWN:
                    keep_going = self.handle_key(event.key)
            self.update(pygame.time.get_ticks())
            self.renderer.draw(self.game, self.panel_lines(), self.banner())
            clock.tick(config.FPS)
        pygame.quit()


def parse_args():
    """Read the command-line options."""
    parser = argparse.ArgumentParser(description="Play Museum Heist.")
    parser.add_argument("--thief", choices=["human"] + THIEF_NAMES, default="human")
    parser.add_argument("--guard", choices=GUARD_NAMES, default="random")
    parser.add_argument("--layout", choices=list(LAYOUTS), default="Gallery")
    parser.add_argument("--delay", type=int, default=config.BOT_DELAY_MS,
                        help="milliseconds between bot moves")
    parser.add_argument("--seed", type=int, default=None)
    return parser.parse_args()


if __name__ == "__main__":
    Session(parse_args()).run()
