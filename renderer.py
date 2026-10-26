"""Draws the game with PyGame. Only drawing lives here; the rules are in env.py.

Everything is drawn with simple shapes in code (no image files), so the game
runs anywhere without extra downloads. Original artwork:
- Thief: striped jumper, black beanie and eye mask; carries a loot sack once a gem is stolen.
- Guard: navy uniform and peaked cap with a lantern; the warm light shows exactly
  the tiles it can see (its vision radius, blocked by walls).
- "!" above the guard = it sees the thief, "?" = it heard footsteps.
- Dashed red ring = where the guard remembers last sensing the thief.
"""

import math

import pygame

import config

C = config.CELL_SIZE
MAZE_PX = config.GRID_SIZE * C
SIDE_PX = config.SIDE_PANEL_WIDTH

# Palette (night-time museum)
FLOOR_A, FLOOR_B, FLOOR_LINE = (96, 74, 58), (88, 67, 52), (72, 54, 42)
WALL_FACE, WALL_TOP, WALL_LINE = (64, 68, 88), (96, 101, 126), (48, 51, 68)
DARKNESS = (8, 10, 28, 120)
LANTERN_LIGHT = (255, 205, 120, 70)
PANEL_BG, PANEL_CARD, PANEL_LINE = (22, 22, 34), (34, 34, 50), (60, 60, 82)
TEXT, TEXT_DIM, GOLD = (236, 234, 228), (160, 158, 172), (232, 186, 70)
GEM_LIGHT, GEM_MID, GEM_DARK = (200, 245, 255), (90, 205, 240), (40, 120, 190)
SKIN, SKIN_SHADE = (236, 196, 160), (206, 164, 128)
SENSE_COLOURS = {"sees": (220, 60, 60), "hears": (235, 165, 40), "none": (90, 92, 110)}
SENSE_LABELS = {"sees": "SEES THE THIEF", "hears": "HEARD FOOTSTEPS", "none": "SEARCHING"}


K = 1.35                     # character size relative to the original 64-pixel design


def k(v):
    """Scale a character measurement by K (whole pixels)."""
    return round(v * K)


def lerp(a, b, t):
    """Move t of the way from a to b (used for smooth sliding)."""
    return a + (b - a) * t


def tile_centre(pos):
    """Pixel centre of tile pos = (row, col)."""
    return (pos[1] * C + C // 2, pos[0] * C + C // 2)


class Renderer:
    """Opens the window and draws the museum, the characters and the side panel."""

    def __init__(self):
        """Create the window, the fonts and the smooth-movement state."""
        pygame.init()
        self.screen = pygame.display.set_mode((MAZE_PX + SIDE_PX, MAZE_PX))
        pygame.display.set_caption("Museum Heist")
        names = "segoeui,arial,helvetica"
        self.font = pygame.font.SysFont(names, 17)
        self.small = pygame.font.SysFont(names, 14)
        self.bold = pygame.font.SysFont(names, 17, bold=True)
        self.title_font = pygame.font.SysFont(names, 28, bold=True)
        self.big = pygame.font.SysFont(names, 34, bold=True)
        self.background = None          # floor + walls + pedestals + exits, drawn once per museum
        self.background_layout = None
        self.shown = {}                  # where each character is currently drawn (pixels)

    # ------------------------------------------------------------------ main
    def draw(self, game, info):
        """Draw one frame. info: who, guard, score, human, guard_colour (optional)."""
        now = pygame.time.get_ticks()
        if self.background_layout != game.layout.name:
            self.background = self._build_background(game)
            self.background_layout = game.layout.name
        self.screen.blit(self.background, (0, 0))
        self._draw_light(game)
        for tile in game.exits:
            self._draw_exit(self.screen, pygame.Rect(tile[1] * C, tile[0] * C, C, C), now)
        self._draw_gems(game, now)
        self._draw_memory(game, now)
        thief_xy = self._slide("thief", tile_centre(game.thief_pos))
        guard_xy = self._slide("guard", tile_centre(game.guard_pos))
        for kind, xy in sorted([("thief", thief_xy), ("guard", guard_xy)], key=lambda k: k[1][1]):
            if kind == "thief":
                self._draw_thief(xy, game.carrying, now)
            else:
                self._draw_guard(xy, now, info.get("guard_colour", (44, 72, 150)))
        self._draw_alert(guard_xy, game.guard_senses, now)
        self._draw_panel(game, info)
        if game.status != "running":
            self._draw_result(game.status, info.get("human", True))
        pygame.display.flip()

    def _slide(self, name, target):
        """Glide a character toward its tile; jump if it moved more than 2 tiles (a reset)."""
        x, y = self.shown.get(name, target)
        if math.hypot(target[0] - x, target[1] - y) > 2 * C:
            x, y = target
        self.shown[name] = (lerp(x, target[0], 0.35), lerp(y, target[1], 0.35))
        return round(self.shown[name][0]), round(self.shown[name][1])

    # ------------------------------------------------------------ background
    def _build_background(self, game):
        """Draw everything that never changes during a game onto one surface."""
        surface = pygame.Surface((MAZE_PX, MAZE_PX))
        for row in range(config.GRID_SIZE):
            for col in range(config.GRID_SIZE):
                rect = pygame.Rect(col * C, row * C, C, C)
                if game.grid[row, col]:
                    self._draw_wall(surface, rect, row, col, game)
                else:
                    self._draw_floor(surface, rect, row, col)
        for tile in game.layout.gems:
            self._draw_pedestal(surface, tile_centre(tile))
        return surface

    def _draw_floor(self, surface, rect, row, col):
        """Wooden parquet: alternating plank directions like a museum floor."""
        pygame.draw.rect(surface, FLOOR_A if (row + col) % 2 else FLOOR_B, rect)
        for i in range(1, 4):
            if (row + col) % 2:
                y = rect.top + i * C // 4
                pygame.draw.line(surface, FLOOR_LINE, (rect.left, y), (rect.right, y), 1)
            else:
                x = rect.left + i * C // 4
                pygame.draw.line(surface, FLOOR_LINE, (x, rect.top), (x, rect.bottom), 1)

    def _draw_wall(self, surface, rect, row, col, game):
        """Stone wall block with a lighter top edge where the floor is below it."""
        pygame.draw.rect(surface, WALL_FACE, rect)
        for i, y in enumerate(range(rect.top, rect.bottom, C // 4)):
            pygame.draw.line(surface, WALL_LINE, (rect.left, y), (rect.right, y), 1)
            offset = (C // 4) if i % 2 else 0
            for x in range(rect.left + offset, rect.right, C // 2):
                pygame.draw.line(surface, WALL_LINE, (x, y), (x, y + C // 4), 1)
        open_below = row + 1 < config.GRID_SIZE and not game.grid[row + 1, col]
        if open_below:
            pygame.draw.rect(surface, (40, 42, 58), (rect.left, rect.bottom - 6, C, 6))
        pygame.draw.rect(surface, WALL_TOP, (rect.left, rect.top, C, 5))

    def _draw_pedestal(self, surface, centre):
        """A small marble display stand (stays visible after its gem is stolen)."""
        cx, cy = centre
        pygame.draw.ellipse(surface, (40, 30, 26), (cx - 20, cy + 10, 40, 12))
        pygame.draw.rect(surface, (170, 166, 160), (cx - 12, cy - 2, 24, 20))
        pygame.draw.rect(surface, (140, 136, 132), (cx - 12, cy + 12, 24, 6))
        pygame.draw.ellipse(surface, (205, 200, 194), (cx - 16, cy - 8, 32, 12))

    def _draw_exit(self, surface, rect, now):
        """An open doorway with a glowing green mat and EXIT sign (always visible)."""
        glow = pygame.Surface((C, C), pygame.SRCALPHA)
        glow.fill((70, 220, 120, 40 + round(20 * math.sin(now / 400))))
        surface.blit(glow, rect.topleft)
        door = rect.inflate(-16, -18).move(0, 6)
        pygame.draw.rect(surface, (18, 22, 20), door)
        pygame.draw.rect(surface, (90, 220, 130), door, 3)
        pygame.draw.polygon(surface, (96, 70, 48),
                            [door.topleft, (door.left + 12, door.top + 5),
                             (door.left + 12, door.bottom - 3), door.bottomleft])
        sign = pygame.Rect(0, 0, 46, 16)
        sign.center = (rect.centerx, rect.top + 10)
        pygame.draw.rect(surface, (70, 225, 115), sign, border_radius=4)
        label = self.small.render("EXIT", True, (8, 40, 18))
        surface.blit(label, label.get_rect(center=sign.center))

    # ------------------------------------------------------------ light, gems
    def _draw_light(self, game):
        """Darken the museum, then light the tiles the guard can see (warm lantern glow)."""
        visible = set(game.visible_tiles())
        dark = pygame.Surface((C, C), pygame.SRCALPHA)
        dark.fill(DARKNESS)
        lit = pygame.Surface((C, C), pygame.SRCALPHA)
        lit.fill(LANTERN_LIGHT)
        for row in range(config.GRID_SIZE):
            for col in range(config.GRID_SIZE):
                if game.grid[row, col]:
                    continue
                self.screen.blit(lit if (row, col) in visible else dark, (col * C, row * C))

    def _draw_gems(self, game, now):
        """A faceted, gently sparkling gem on each pedestal that still has one."""
        for i, tile in enumerate(game.gems):
            cx, cy = tile_centre(tile)
            bob = round(2 * math.sin(now / 300 + i))
            self._gem_shape(self.screen, (cx, cy - 16 + bob), 11)
            if (now // 400 + i) % 3 == 0:
                self._sparkle(self.screen, (cx + 8, cy - 26 + bob))

    def _gem_shape(self, surface, centre, r):
        """A cut-diamond outline with light and dark facets."""
        cx, cy = centre
        belt = cy - round(r * 0.2)
        top, left, right, bottom = (cx, cy - r), (cx - r, belt), (cx + r, belt), (cx, cy + r)
        pygame.draw.polygon(surface, GEM_MID, [top, right, bottom, left])
        pygame.draw.polygon(surface, GEM_LIGHT, [top, (cx, belt), left])
        pygame.draw.polygon(surface, GEM_DARK, [(cx, belt), right, bottom])
        pygame.draw.polygon(surface, (255, 255, 255), [top, right, bottom, left], 1)

    def _sparkle(self, surface, centre):
        """A small four-pointed twinkle."""
        x, y = centre
        pygame.draw.line(surface, (255, 255, 255), (x - 4, y), (x + 4, y), 2)
        pygame.draw.line(surface, (255, 255, 255), (x, y - 4), (x, y + 4), 2)

    def _draw_memory(self, game, now):
        """Dashed red ring where the guard thinks the thief is (when it can't sense it now)."""
        if game.last_known is None or game.guard_senses != "none":
            return
        cx, cy = tile_centre(game.last_known)
        r = round(C * 0.36)
        for i in range(12):
            if i % 2:
                continue
            a0 = i * math.pi / 6 + now / 900
            a1 = a0 + math.pi / 6
            start = (round(cx + r * math.cos(a0)), round(cy + r * math.sin(a0)))
            end = (round(cx + r * math.cos(a1)), round(cy + r * math.sin(a1)))
            pygame.draw.line(self.screen, (230, 70, 70), start, end, 3)

    # ------------------------------------------------------------ characters
    def _shadow(self, x, y):
        """Soft oval shadow under a character's feet."""
        shadow = pygame.Surface((k(36), k(12)), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (0, 0, 0, 110), (0, 0, k(36), k(12)))
        self.screen.blit(shadow, (x - k(18), y + k(15)))

    def _draw_head(self, x, y):
        """A round face, shared by both characters."""
        pygame.draw.circle(self.screen, SKIN, (x, y - k(9)), k(10))
        pygame.draw.circle(self.screen, SKIN_SHADE, (x, y - k(9)), k(10), 1)

    def _draw_thief(self, xy, carrying, now):
        """Striped jumper, black beanie and eye mask; loot sack over the shoulder when carrying."""
        x, y = xy
        y += round(math.sin(now / 180) * 1.5)
        self._shadow(x, y)
        body = pygame.Rect(0, 0, k(26), k(24))
        body.center = (x, y + k(8))
        pygame.draw.ellipse(self.screen, (30, 30, 36), body)
        for i in range(3):                                       # white stripes
            sy = body.top + k(6) + i * k(6)
            pygame.draw.line(self.screen, (235, 235, 235), (body.left + k(4), sy), (body.right - k(4), sy), 2)
        self._draw_head(x, y)
        pygame.draw.rect(self.screen, (24, 24, 30), (x - k(11), y - k(12), k(22), k(6)))   # eye mask
        pygame.draw.circle(self.screen, (255, 255, 255), (x - k(4), y - k(9)), k(2))
        pygame.draw.circle(self.screen, (255, 255, 255), (x + k(4), y - k(9)), k(2))
        pygame.draw.ellipse(self.screen, (24, 24, 30), (x - k(11), y - k(22), k(22), k(12)))  # beanie
        pygame.draw.rect(self.screen, (24, 24, 30), (x - k(11), y - k(17), k(22), k(4)))
        pygame.draw.circle(self.screen, (24, 24, 30), (x, y - k(23)), k(3))                # pom-pom
        if carrying:
            self._draw_sack(x + k(15), y + k(2))

    def _draw_sack(self, x, y):
        """A brown loot sack with a gem peeking out."""
        pygame.draw.circle(self.screen, (160, 116, 70), (x, y + k(4)), k(10))
        pygame.draw.circle(self.screen, (112, 78, 44), (x, y + k(4)), k(10), 2)
        pygame.draw.polygon(self.screen, (160, 116, 70), [(x - k(5), y - k(4)), (x + k(5), y - k(4)), (x, y + k(2))])
        pygame.draw.line(self.screen, (90, 60, 32), (x - k(5), y - k(3)), (x + k(5), y - k(3)), 3)
        self._gem_shape(self.screen, (x, y - k(9)), k(6))

    def _draw_guard(self, xy, now, uniform):
        """Navy uniform, peaked cap with a gold badge, and a lantern."""
        x, y = xy
        self._shadow(x, y)
        body = pygame.Rect(0, 0, k(28), k(26))
        body.center = (x, y + k(8))
        pygame.draw.ellipse(self.screen, uniform, body)
        pygame.draw.line(self.screen, (24, 24, 30), (body.left + k(3), y + k(10)), (body.right - k(3), y + k(10)), 3)
        pygame.draw.circle(self.screen, GOLD, (x, y + k(10)), k(2))                       # belt buckle
        self._draw_head(x, y)
        pygame.draw.circle(self.screen, (40, 30, 30), (x - k(4), y - k(8)), k(2))
        pygame.draw.circle(self.screen, (40, 30, 30), (x + k(4), y - k(8)), k(2))
        pygame.draw.rect(self.screen, uniform, (x - k(12), y - k(23), k(24), k(10)), border_radius=4)  # cap
        pygame.draw.rect(self.screen, (20, 20, 26), (x - k(13), y - k(14), k(26), k(4)), border_radius=2)  # visor
        pygame.draw.circle(self.screen, GOLD, (x, y - k(18)), k(3))                       # badge
        flicker = round(math.sin(now / 150))                                               # lantern
        lx, ly = x + k(18), y + k(12)
        pygame.draw.line(self.screen, (60, 50, 40), (x + k(12), y + k(2)), (lx, ly - k(5)), 2)
        pygame.draw.circle(self.screen, (255, 220, 120), (lx, ly), k(5) + flicker)
        pygame.draw.circle(self.screen, (255, 250, 220), (lx, ly), k(3))

    def _draw_alert(self, xy, senses, now):
        """Speech bubble above the guard: '!' sees, '?' heard."""
        if senses == "none":
            return
        x, y = xy
        colour = SENSE_COLOURS[senses]
        bubble = pygame.Rect(0, 0, 22, 22)
        bubble.center = (x + k(16), y - k(36) + round(math.sin(now / 120) * 1.5))
        pygame.draw.rect(self.screen, (250, 250, 250), bubble, border_radius=8)
        pygame.draw.polygon(self.screen, (250, 250, 250),
                            [(bubble.left + 4, bubble.bottom - 2), (bubble.left + 10, bubble.bottom - 2),
                             (bubble.left + 2, bubble.bottom + 6)])
        mark = self.bold.render("!" if senses == "sees" else "?", True, colour)
        self.screen.blit(mark, mark.get_rect(center=bubble.center))

    # ------------------------------------------------------------ side panel
    def _text(self, text, pos, font=None, colour=TEXT):
        """Draw one line of text at pos; returns the y just below it."""
        surf = (font or self.font).render(text, True, colour)
        self.screen.blit(surf, pos)
        return pos[1] + surf.get_height() + 2

    def _card(self, top, height):
        """A rounded panel section; returns its rectangle."""
        rect = pygame.Rect(MAZE_PX + 14, top, SIDE_PX - 28, height)
        pygame.draw.rect(self.screen, PANEL_CARD, rect, border_radius=8)
        return rect

    def _draw_panel(self, game, info):
        """Title, night progress, goal, guard status, score and controls."""
        left = MAZE_PX + 26
        pygame.draw.rect(self.screen, PANEL_BG, (MAZE_PX, 0, SIDE_PX, MAZE_PX))
        y = self._text("MUSEUM HEIST", (left, 16), self.title_font, GOLD)
        y = self._text(f"{game.layout.name}  ·  {info['who']} vs {info['guard']}", (left, y), self.small, TEXT_DIM)
        y = self._draw_night_bar(game, y + 10)
        y = self._draw_goal(game, y + 10)
        y = self._draw_status(game, y + 10)
        y = self._draw_score(info["score"], y + 10)
        self._draw_controls(info.get("human", True), y + 10)

    def _draw_night_bar(self, game, top):
        """Turns left before dawn, as a bar that turns from night blue to sunrise orange."""
        card = self._card(top, 58)
        self._text(f"Night: turn {game.turn} of {config.MAX_TURNS}", (card.left + 12, card.top + 8), self.font)
        bar = pygame.Rect(card.left + 12, card.top + 34, card.width - 24, 12)
        pygame.draw.rect(self.screen, (16, 18, 40), bar, border_radius=6)
        frac = min(1.0, game.turn / config.MAX_TURNS)
        colour = (int(lerp(60, 250, frac)), int(lerp(80, 150, frac)), int(lerp(170, 60, frac)))
        if frac > 0:
            pygame.draw.rect(self.screen, colour, (bar.left, bar.top, max(6, int(bar.width * frac)), bar.height),
                             border_radius=6)
        return card.bottom

    def _draw_goal(self, game, top):
        """What the thief has to do next."""
        card = self._card(top, 58)
        self._text("GOAL", (card.left + 12, card.top + 6), self.small, TEXT_DIM)
        goal = "Escape through an EXIT!" if game.carrying else "Steal a gem from a pedestal"
        self._gem_shape(self.screen, (card.left + 22, card.top + 38), 8)
        self._text(goal, (card.left + 38, card.top + 28), self.bold)
        return card.bottom

    def _draw_status(self, game, top):
        """A coloured chip with what the guard senses right now."""
        card = self._card(top, 84)
        self._text("THE GUARD", (card.left + 12, card.top + 6), self.small, TEXT_DIM)
        chip = pygame.Rect(card.left + 12, card.top + 26, card.width - 24, 26)
        pygame.draw.rect(self.screen, SENSE_COLOURS[game.guard_senses], chip, border_radius=13)
        label = self.bold.render(SENSE_LABELS[game.guard_senses], True, (255, 255, 255))
        self.screen.blit(label, label.get_rect(center=chip.center))
        hint = "Lit tiles = what the guard can see"
        self._text(hint, (card.left + 12, card.top + 58), self.small, TEXT_DIM)
        return card.bottom

    def _draw_score(self, score, top):
        """Running totals for this session."""
        card = self._card(top, 58)
        self._text("SCORE", (card.left + 12, card.top + 6), self.small, TEXT_DIM)
        parts = [("Escaped", score["escaped"], (110, 210, 130)), ("Caught", score["caught"], (230, 90, 90)),
                 ("Dawn", score["timeout"], (230, 170, 80))]
        x = card.left + 12
        for name, value, colour in parts:
            x2 = self._text_inline(f"{name} ", x, card.top + 28, TEXT_DIM)
            x = self._text_inline(f"{value}", x2, card.top + 28, colour, self.bold) + 16
        return card.bottom

    def _text_inline(self, text, x, y, colour, font=None):
        """Draw text and return the x where it ends (for text on one line)."""
        surf = (font or self.font).render(text, True, colour)
        self.screen.blit(surf, (x, y))
        return x + surf.get_width()

    def _draw_controls(self, human, top):
        """Keyboard help at the bottom of the panel."""
        lines = (["Arrows / WASD   move", "Space   wait (silent!)"] if human else ["Watching a bot play"])
        lines += ["R   restart      1 / 2 / 3   museum", "Esc   quit"]
        card = self._card(top, 16 + 20 * len(lines))
        y = card.top + 8
        for line in lines:
            y = self._text(line, (card.left + 12, y), self.small, TEXT_DIM) + 4
        return card.bottom

    # ------------------------------------------------------------ result
    def _draw_result(self, status, human):
        """Big end-of-game card over the museum."""
        titles = {"caught": ("CAUGHT!", "The guard wins", (220, 70, 70)),
                  "escaped": ("ESCAPED!", "The thief got away with a gem", (100, 210, 120)),
                  "timeout": ("DAWN!", "The heist failed", (240, 170, 70))}
        title, subtitle, colour = titles[status]
        shade = pygame.Surface((MAZE_PX, MAZE_PX), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 120))
        self.screen.blit(shade, (0, 0))
        card = pygame.Rect(0, 0, 360, 130)
        card.center = (MAZE_PX // 2, MAZE_PX // 2)
        pygame.draw.rect(self.screen, PANEL_BG, card, border_radius=14)
        pygame.draw.rect(self.screen, colour, card, 3, border_radius=14)
        big = self.big.render(title, True, colour)
        self.screen.blit(big, big.get_rect(center=(card.centerx, card.top + 40)))
        sub = self.font.render(subtitle, True, TEXT)
        self.screen.blit(sub, sub.get_rect(center=(card.centerx, card.top + 78)))
        hint = "Press R to play again" if human else "Next game starting..."
        small = self.small.render(hint, True, TEXT_DIM)
        self.screen.blit(small, small.get_rect(center=(card.centerx, card.top + 104)))
