"""Draws the game with PyGame. Only drawing lives here; the rules are in env.py."""

import pygame

import config


class Renderer:
    """Opens the window and draws the museum, the pieces and the info panel."""

    def __init__(self):
        """Create the window and the fonts."""
        pygame.init()
        size = config.GRID_SIZE * config.CELL_SIZE
        self.screen = pygame.display.set_mode((size, size + config.PANEL_HEIGHT))
        pygame.display.set_caption("Museum Heist")
        self.font = pygame.font.SysFont(None, 24)
        self.small_font = pygame.font.SysFont(None, 18)
        self.big_font = pygame.font.SysFont(None, 42)

    def draw(self, game, panel_lines, message=None):
        """Draw one full frame: museum, guard's view, pieces, panel, optional banner."""
        self.screen.fill(config.COLOUR_PANEL)
        self._draw_tiles(game)
        self._draw_guard_view(game)
        self._draw_items(game)
        self._draw_pieces(game)
        self._draw_panel(panel_lines)
        if message:
            self._draw_banner(message)
        pygame.display.flip()

    def _cell_rect(self, pos):
        """The on-screen rectangle of the tile at pos = (row, col)."""
        row, col = pos
        size = config.CELL_SIZE
        return pygame.Rect(col * size, row * size, size, size)

    def _draw_tiles(self, game):
        """Floor, walls and grid lines."""
        for row in range(config.GRID_SIZE):
            for col in range(config.GRID_SIZE):
                rect = self._cell_rect((row, col))
                colour = config.COLOUR_WALL if game.grid[row, col] else config.COLOUR_FLOOR
                pygame.draw.rect(self.screen, colour, rect)
                pygame.draw.rect(self.screen, config.COLOUR_GRID_LINE, rect, 1)

    def _draw_guard_view(self, game):
        """Tint the tiles the guard can see, and ring the spot it remembers."""
        tint = pygame.Surface((config.CELL_SIZE, config.CELL_SIZE), pygame.SRCALPHA)
        tint.fill((*config.COLOUR_VISION, 110))
        for tile in game.visible_tiles():
            self.screen.blit(tint, self._cell_rect(tile))
        if game.last_known is not None and game.guard_senses == "none":
            centre = self._cell_rect(game.last_known).center
            pygame.draw.circle(self.screen, config.COLOUR_MEMORY, centre, config.CELL_SIZE // 3, 3)

    def _draw_items(self, game):
        """Exits as green tiles with a label, gems as gold diamonds."""
        for tile in game.exits:
            rect = self._cell_rect(tile).inflate(-6, -6)
            pygame.draw.rect(self.screen, config.COLOUR_EXIT, rect)
            label = self.small_font.render("EXIT", True, config.COLOUR_PANEL)
            self.screen.blit(label, label.get_rect(center=rect.center))
        for tile in game.gems:
            cx, cy = self._cell_rect(tile).center
            r = config.CELL_SIZE // 4
            pygame.draw.polygon(self.screen, config.COLOUR_GEM,
                                [(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)])

    def _draw_pieces(self, game):
        """Thief as a blue circle (gold dot when carrying), guard as a red square."""
        centre = self._cell_rect(game.thief_pos).center
        pygame.draw.circle(self.screen, config.COLOUR_THIEF, centre, int(config.CELL_SIZE * 0.32))
        if game.carrying:
            pygame.draw.circle(self.screen, config.COLOUR_GEM, centre, int(config.CELL_SIZE * 0.12))
        shrink = -int(config.CELL_SIZE * 0.3)
        guard_rect = self._cell_rect(game.guard_pos).inflate(shrink, shrink)
        pygame.draw.rect(self.screen, config.COLOUR_GUARD, guard_rect)

    def _draw_panel(self, lines):
        """Text lines in the panel under the museum."""
        top = config.GRID_SIZE * config.CELL_SIZE + 10
        for i, line in enumerate(lines):
            text = self.font.render(line, True, config.COLOUR_TEXT)
            self.screen.blit(text, (10, top + i * 24))

    def _draw_banner(self, message):
        """A dark strip across the middle of the museum with a big message."""
        size = config.GRID_SIZE * config.CELL_SIZE
        strip = pygame.Surface((size, 80), pygame.SRCALPHA)
        strip.fill((0, 0, 0, 200))
        self.screen.blit(strip, (0, size // 2 - 40))
        text = self.big_font.render(message, True, config.COLOUR_TEXT)
        self.screen.blit(text, text.get_rect(center=(size // 2, size // 2)))
