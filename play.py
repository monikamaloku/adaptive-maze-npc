"""Main entry point: play the heist yourself, or watch a thief bot play.

Examples (type these in the terminal):
    python play.py                        you play against the learning guard, with DDA
    python play.py --no-dda               fixed difficulty (Normal), for comparison
    python play.py --guard chase          you play against the hand-written chasing guard
    python play.py --thief expert         watch the expert thief bot

Every finished game is written to results/play_log_<date>_<time>.csv.
In the game: Tab shows/hides the reasoning panel; + and - (or the buttons in
the panel) set the difficulty by hand; M switches automatic difficulty on/off.
After each finished game the next one is in the next museum (Gallery, Wings,
Vault, then round again); keys 1/2/3 jump to a museum, and --same-museum keeps one.
"""

import argparse
from pathlib import Path

import numpy as np
import pygame

import config
from dda import DDAController, apply_level
from env import HeistGame, play_turn
from explain import describe_lines, explain_decision
from game_log import GameLog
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
GUARD_LABELS = {"random": "random guard", "greedy": "greedy guard",
                "chase": "chase guard", "q": "learning guard"}


class Session:
    """A run of many games in one window, with a running score."""

    def __init__(self, args):
        """Set up the game, the guard, the optional thief bot and the window."""
        self.rng = np.random.default_rng(args.seed)
        self.game = HeistGame(args.layout)
        self.guard = make_guard(args.guard)
        self.bot = None if args.thief == "human" else make_thief(args.thief)
        self.use_dda = not args.no_dda
        self.dda = DDAController(start_level=args.level)
        self.log = GameLog()
        self.delay_ms = args.delay
        self.rotate = not args.same_museum   # next museum after each finished game
        self.renderer = Renderer()
        self.score = {"escaped": 0, "caught": 0, "timeout": 0}
        self.points = {"total": 0, "best": 0, "last": None}   # points banked by escaping
        self.games_played = 0
        self.level_change = None          # message shown on the result card
        self.pending_level = None         # a manual level choice waiting for the next game
        self.result_recorded = False
        self.last_step_ms = 0
        self.game_over_ms = 0
        self.new_game(args.layout)

    def new_game(self, layout_name=None):
        """Reset the board for the next game at the current difficulty level.
        After a finished game the next museum comes up (unless --same-museum);
        restarting mid-game keeps the same museum."""
        if layout_name is None and self.rotate and self.game.status != "running":
            names = list(LAYOUTS)
            layout_name = names[(names.index(self.game.layout.name) + 1) % len(names)]
        if self.pending_level is not None:
            self.dda.level, self.pending_level = self.pending_level, None
        apply_level(self.game, self.guard, self.dda.params)
        self.game.reset(layout_name, self.rng)
        self.game.update_senses()
        self.guard.last_state = None      # the panel shows "waiting" until the guard's first move
        self.result_recorded = False

    def play_turn(self, thief_action):
        """One turn: thief moves, guard senses and moves (as often as its speed allows)."""
        play_turn(self.game, thief_action, self.guard, self.rng, self.dda.params["speed"])

    def finish_game(self, now_ms):
        """Score the game, update DDA, write the log row."""
        status = self.game.status
        escaped = status == "escaped"
        level = self.dda.level
        self.score[status] += 1
        self.points["last"] = self.game.score
        self.points["total"] += self.game.score
        self.points["best"] = max(self.points["best"], self.game.score)
        self.games_played += 1
        if self.use_dda:
            changed = self.dda.record(escaped)
        else:
            self.dda.results.append(int(escaped))     # measure, but never change level
            changed = False
        harder = self.dda.level > level
        self.level_change = None if not changed else \
            f"Difficulty {'up' if harder else 'down'}: level {self.dda.level} ({self.dda.params['name']})"
        self.log.write(session=self.log.session, game=self.games_played,
                       player="human" if self.bot is None else self.bot.name, guard=self.guard.name,
                       layout=self.game.layout.name, dda="on" if self.use_dda else "off", level=level,
                       result=status, escaped=int(escaped), turns=self.game.turn,
                       items=len(self.game.loot), points=self.game.score,
                       escape_rate=round(self.dda.escape_rate(), 3), level_after=self.dda.level)
        self.result_recorded = True
        self.game_over_ms = now_ms

    def set_auto(self, on):
        """Switch automatic difficulty (DDA) on or off. Turning it on restarts its cooldown."""
        self.use_dda = on
        self.pending_level = None if on else self.pending_level
        self.dda.games_since_change = 0

    def change_level(self, step):
        """Manual difficulty: one level easier (-1) or harder (+1). Switches DDA off.
        Applies now if the current game hasn't started, otherwise from the next game."""
        self.set_auto(False)
        current = self.pending_level if self.pending_level is not None else self.dda.level
        new_level = max(1, min(len(config.DDA_LEVELS), current + step))
        if self.game.status == "running" and self.game.turn == 0:
            self.dda.level = new_level
            apply_level(self.game, self.guard, self.dda.params)
            self.game.update_senses()
        else:
            self.pending_level = new_level

    def handle_click(self, pos):
        """React to a click on one of the panel buttons."""
        actions = {"easier": lambda: self.change_level(-1), "harder": lambda: self.change_level(+1),
                   "auto": lambda: self.set_auto(True), "manual": lambda: self.set_auto(False)}
        for name, rect in self.renderer.buttons.items():
            if rect.collidepoint(pos):
                actions[name]()

    def handle_key(self, key):
        """React to one key press. Returns False when the player wants to quit."""
        if key == pygame.K_ESCAPE:
            return False
        if key in (pygame.K_MINUS, pygame.K_KP_MINUS):
            self.change_level(-1)
        elif key in (pygame.K_EQUALS, pygame.K_PLUS, pygame.K_KP_PLUS):
            self.change_level(+1)
        elif key == pygame.K_m:
            self.set_auto(not self.use_dda)
        elif key == pygame.K_TAB:
            self.renderer.set_show_mind(not self.renderer.show_mind)
        elif key == pygame.K_r:
            self.new_game()
        elif key in KEY_TO_LAYOUT:
            self.new_game(KEY_TO_LAYOUT[key])
        elif key in KEY_TO_ACTION and self.bot is None and self.game.status == "running":
            action = KEY_TO_ACTION[key]
            if action == config.WAIT or not self.game.move(self.game.thief_pos, action)[1]:
                self.play_turn(action)      # walking into a wall or decoration is ignored: no turn used
        return True

    def update(self, now_ms):
        """Let the bot move on a timer, record results, auto-restart bot games."""
        running = self.game.status == "running"
        if self.bot and running and now_ms - self.last_step_ms >= self.delay_ms:
            self.play_turn(self.bot.choose_move(self.game, self.rng))
            self.last_step_ms = now_ms
        if self.game.status != "running" and not self.result_recorded:
            self.finish_game(now_ms)
        waited = now_ms - self.game_over_ms > config.GAME_OVER_PAUSE_MS
        if self.bot and self.result_recorded and waited:
            self.new_game()

    def info(self):
        """What the side panels show besides the game itself."""
        return {
            "who": "You" if self.bot is None else f"{self.bot.name} bot",
            "guard": GUARD_LABELS[self.guard.name],
            "score": self.score,
            "points": self.points,
            "human": self.bot is None,
            "level": self.dda.level,
            "params": self.dda.params,
            "dda_on": self.use_dda,
            "pending_level": self.pending_level,
            "mouse": pygame.mouse.get_pos(),
            "recent": list(self.dda.results),
            "escape_rate": self.dda.escape_rate(),
            "level_change": self.level_change if self.game.status != "running" else None,
            "mind": self.mind(),
        }

    def mind(self):
        """The learning guard's last decision in words (None for hand-written guards)."""
        if not hasattr(self.guard, "q"):
            return None                       # a hand-written guard
        state = self.guard.last_state
        if state is None:
            return {"pending": True}
        q_row = self.guard.q[state]
        action = self.guard.last_action
        return {"state": state, "lines": describe_lines(state), "q": list(q_row), "action": action,
                "mistake": self.guard.last_was_mistake,
                "why": explain_decision(state, q_row, action, self.guard.last_was_mistake)}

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
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    self.handle_click(event.pos)
            self.update(pygame.time.get_ticks())
            self.renderer.draw(self.game, self.info())
            hovering = any(r.collidepoint(pygame.mouse.get_pos()) for r in self.renderer.buttons.values())
            pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_HAND if hovering else pygame.SYSTEM_CURSOR_ARROW)
            clock.tick(config.FPS)
        pygame.quit()


def parse_args():
    """Read the command-line options."""
    parser = argparse.ArgumentParser(description="Play Museum Heist.")
    parser.add_argument("--thief", choices=["human"] + THIEF_NAMES, default="human")
    default_guard = "q" if Path(config.Q_TABLE_PATH).exists() else "chase"
    parser.add_argument("--guard", choices=GUARD_NAMES, default=default_guard)
    parser.add_argument("--layout", choices=list(LAYOUTS), default="Gallery")
    parser.add_argument("--same-museum", action="store_true",
                        help="stay in one museum instead of moving to the next after each game")
    parser.add_argument("--no-dda", action="store_true", help="start with automatic difficulty off")
    parser.add_argument("--level", type=int, choices=range(1, len(config.DDA_LEVELS) + 1),
                        default=config.DDA_START_LEVEL, help="starting (or fixed) difficulty level 1-5")
    parser.add_argument("--delay", type=int, default=config.BOT_DELAY_MS,
                        help="milliseconds between bot moves")
    parser.add_argument("--seed", type=int, default=None)
    return parser.parse_args()


if __name__ == "__main__":
    Session(parse_args()).run()
