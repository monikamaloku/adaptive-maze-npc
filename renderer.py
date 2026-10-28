"""Draws the game with PyGame. Only drawing lives here; the rules are in env.py.

Theme: a fictional Paris museum at night. Everything is drawn with simple
shapes in code (no image files), so the game runs anywhere without extra
downloads. All artwork is original.
- Museum: herringbone oak parquet, limestone walls with gilded trim and framed
  paintings, marble statues and velvet benches (these block the way like
  walls), green EXIT signs.
- Five treasures per museum: crown jewels in a glass vitrine (500 points),
  paintings on easels (300) and vases on pedestals (100).
- Thief: a cat burglar in black with a balaclava; carries a loot sack (with a
  count of items stolen) and any painting under one arm.
- Guard: a museum security agent with a flashlight. The warm light shows exactly
  the tiles the guard can see (vision radius, blocked by walls), brightest close by.
- "!" above the guard = it sees the thief, "?" = it heard footsteps.
- Dashed red ring = where the guard remembers last sensing the thief.
- The guard's jacket colour shows the difficulty level (green = easiest, red = hardest).
- Third column (Tab toggles it): the difficulty system and the guard's reasoning.
"""

import math

import pygame

import config

C = config.CELL_SIZE
MAZE_PX = config.GRID_SIZE * C
SIDE_PX = config.SIDE_PANEL_WIDTH
MIND_PX = config.MIND_PANEL_WIDTH

# Palette (Paris museum at night)
OAK_A, OAK_B, OAK_SEAM = (152, 110, 66), (134, 95, 56), (96, 66, 38)
STONE, STONE_CAP, STONE_JOINT, STONE_SHADOW = (204, 190, 160), (232, 222, 196), (178, 162, 132), (112, 96, 74)
GILT, GILT_DARK = (206, 166, 80), (150, 112, 44)
WALL_RED, WALL_RED_DARK = (112, 30, 38), (78, 20, 28)       # gallery wall fabric
RUG_RED, RUG_BORDER = (128, 28, 36), (196, 150, 70)
MOON = (150, 180, 255)
OUTLINE = (14, 14, 20)
FACE = 26                                                  # pixels of wall face shown below a wall top
DARKNESS = (6, 10, 34, 150)
PANEL_BG, PANEL_CARD, PANEL_LINE = (22, 22, 34), (34, 34, 50), (60, 60, 82)
TEXT, TEXT_DIM, GOLD = (236, 234, 228), (160, 158, 172), (232, 186, 70)
GLASS = (190, 225, 255, 70)
RUBY, EMERALD, SAPPHIRE = (210, 40, 70), (40, 170, 110), (60, 110, 230)
GEM_LIGHT, GEM_MID, GEM_DARK = (200, 245, 255), (90, 205, 240), (40, 120, 190)
SKIN, SKIN_SHADE = (236, 196, 160), (206, 164, 128)
SENSE_COLOURS = {"sees": (220, 60, 60), "hears": (235, 165, 40), "none": (90, 92, 110)}
SENSE_LABELS = {"sees": "SEES THE THIEF", "hears": "HEARD FOOTSTEPS", "none": "SEARCHING"}
LEVEL_COLOURS = [(70, 150, 90), (60, 130, 160), (44, 72, 150), (120, 60, 150), (170, 40, 50)]
ESCAPED_COLOUR, STOPPED_COLOUR = (110, 210, 130), (230, 90, 90)


K = 1.35 * C / 64            # character size relative to the original 64-pixel design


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

    def __init__(self, show_mind=True):
        """Create the window, the fonts and the smooth-movement state."""
        pygame.init()
        self.show_mind = show_mind
        self.screen = pygame.display.set_mode(self._window_size())
        pygame.display.set_caption("Museum Heist: a night in Paris")
        names = "segoeui,arial,helvetica"
        self.font = pygame.font.SysFont(names, 16)
        self.small = pygame.font.SysFont(names, 13)
        self.bold = pygame.font.SysFont(names, 16, bold=True)
        self.title_font = pygame.font.SysFont(names, 25, bold=True)
        self.big = pygame.font.SysFont(names, 34, bold=True)
        self.background = None          # floor + walls + pedestals + exits, drawn once per museum
        self.background_layout = None
        self.shown = {}                  # where each character is currently drawn (pixels)
        self.floor_tile = self._make_parquet()
        self.buttons = {}                # clickable areas drawn this frame: name -> Rect
        self.vignette = self._make_vignette()
        self.moonlight = None
        self.light_cache = {}            # lit-tile surfaces by brightness

    def _window_size(self):
        """Wider window when the reasoning panel is shown."""
        return (MAZE_PX + SIDE_PX + (MIND_PX if self.show_mind else 0), MAZE_PX)

    def set_show_mind(self, show):
        """Show or hide the third column (resizes the window)."""
        self.show_mind = show
        self.screen = pygame.display.set_mode(self._window_size())

    # ------------------------------------------------------------------ main
    def draw(self, game, info):
        """Draw one frame. info: who, guard, score, human, guard_colour (optional)."""
        now = pygame.time.get_ticks()
        self.buttons = {}
        if self.background_layout != game.layout.name:
            self.background = self._build_background(game)
            self.moonlight = self._build_moonlight(game)
            self.background_layout = game.layout.name
        self.screen.blit(self.background, (0, 0))
        self._draw_light(game)
        self.screen.blit(self.moonlight, (0, 0))
        for tile in game.exits:
            self._draw_exit(self.screen, pygame.Rect(tile[1] * C, tile[0] * C, C, C), now)
        self._draw_treasures(game, now)
        self._draw_memory(game, now)
        thief_xy = self._slide("thief", tile_centre(game.thief_pos))
        guard_xy = self._slide("guard", tile_centre(game.guard_pos))
        for kind, xy in sorted([("thief", thief_xy), ("guard", guard_xy)], key=lambda k: k[1][1]):
            if kind == "thief":
                self._draw_thief(xy, game.loot, now)
            else:
                self._draw_guard(xy, now, LEVEL_COLOURS[info.get("level", 3) - 1])
        self._draw_alert(guard_xy, game.guard_senses, now)
        self._draw_footsteps(game, thief_xy, now)
        self.screen.blit(self.vignette, (0, 0))
        self._draw_panel(game, info)
        if self.show_mind:
            self._draw_mind_panel(info)
        if game.status != "running":
            self._draw_result(game, info.get("human", True), info.get("level_change"))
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
                if (row, col) in game.layout.decor or not game.grid[row, col]:
                    surface.blit(self.floor_tile, rect.topleft)
                else:
                    self._draw_wall(surface, rect, row, col, game)
        for tile, kind in game.layout.treasures.items():
            if kind != "V":
                self._draw_rug(surface, tile_centre(tile))
        for tile, kind in game.layout.treasures.items():
            self._draw_stand(surface, tile_centre(tile), kind)
            if kind != "V":
                self._draw_ropes(surface, tile_centre(tile))
        for tile, kind in game.layout.decor.items():
            if kind == "statue":
                self._draw_statue(surface, tile_centre(tile))
            else:
                self._draw_bench(surface, tile_centre(tile))
        return surface

    def _open(self, game, row, col):
        """True for floor, statues and benches: anything that is not a stone wall."""
        inside = 0 <= row < config.GRID_SIZE and 0 <= col < config.GRID_SIZE
        return inside and ((row, col) in game.layout.decor or not game.grid[row, col])

    def _draw_statue(self, surface, centre):
        """A white marble figure on a stone plinth (blocks the way)."""
        cx, cy = centre
        pygame.draw.ellipse(surface, (40, 28, 20), (cx - 22, cy + 18, 44, 12))
        pygame.draw.rect(surface, (120, 112, 100), (cx - 18, cy + 8, 36, 18), border_radius=2)
        pygame.draw.rect(surface, (176, 168, 152), (cx - 18, cy + 8, 36, 5), border_radius=2)
        marble, shade = (236, 232, 222), (190, 184, 172)
        pygame.draw.polygon(surface, marble, [(cx - 10, cy + 8), (cx - 6, cy - 10), (cx + 6, cy - 10), (cx + 11, cy + 8)])
        pygame.draw.polygon(surface, shade, [(cx + 2, cy - 10), (cx + 6, cy - 10), (cx + 11, cy + 8), (cx + 4, cy + 8)])
        pygame.draw.line(surface, marble, (cx - 6, cy - 7), (cx - 14, cy - 20), 4)       # raised arm
        pygame.draw.circle(surface, marble, (cx, cy - 17), 7)
        pygame.draw.circle(surface, shade, (cx, cy - 17), 7, 1)
        for x in (cx - 4, cx + 1, cx + 6):                                               # drapery folds
            pygame.draw.line(surface, shade, (x, cy - 4), (x + 1, cy + 7), 1)

    def _draw_bench(self, surface, centre):
        """A red velvet museum bench with gilt legs (blocks the way)."""
        cx, cy = centre
        pygame.draw.ellipse(surface, (40, 28, 20), (cx - 26, cy + 12, 52, 12))
        for x in (cx - 20, cx + 18):
            pygame.draw.rect(surface, GILT_DARK, (x, cy + 2, 3, 15))
        seat = pygame.Rect(0, 0, 50, 20)
        seat.center = (cx, cy)
        pygame.draw.rect(surface, (90, 20, 30), seat.move(0, 4), border_radius=6)
        pygame.draw.rect(surface, RUG_RED, seat, border_radius=6)
        for x in (cx - 12, cx, cx + 12):                                                 # buttoned velvet
            pygame.draw.circle(surface, (160, 46, 52), (x, cy), 2)
        pygame.draw.rect(surface, GILT, seat, 1, border_radius=6)

    def _draw_rug(self, surface, centre):
        """A red museum rug with a gold border under each treasure."""
        rug = pygame.Rect(0, 0, C - 6, C - 10)
        rug.center = (centre[0], centre[1] + 4)
        pygame.draw.rect(surface, RUG_BORDER, rug, border_radius=6)
        pygame.draw.rect(surface, RUG_RED, rug.inflate(-6, -6), border_radius=5)
        pygame.draw.rect(surface, (160, 46, 52), rug.inflate(-16, -16), 1, border_radius=4)

    def _draw_ropes(self, surface, centre):
        """Two brass posts and a sagging red velvet rope in front of the display."""
        cx, cy = centre
        left, right, top = cx - 24, cx + 24, cy + 14
        for x in (left, right):
            pygame.draw.line(surface, GILT_DARK, (x, top), (x, top + 12), 3)
            pygame.draw.circle(surface, GILT, (x, top), 3)
        points = [(left + t * (right - left) / 10, top + 2 + 5 * math.sin(math.pi * t / 10)) for t in range(11)]
        pygame.draw.lines(surface, (170, 30, 40), False, [(round(x), round(y)) for x, y in points], 3)

    def _make_vignette(self):
        """Darkened edges around the museum, for a night-time mood."""
        small = pygame.Surface((9, 9), pygame.SRCALPHA)
        for r in range(9):
            for c in range(9):
                edge = max(abs(r - 4), abs(c - 4)) / 4
                small.set_at((c, r), (0, 0, 10, round(110 * edge ** 2)))
        return pygame.transform.smoothscale(small, (MAZE_PX, MAZE_PX))

    def _build_moonlight(self, game):
        """Pale shafts of moonlight from the gallery windows onto the floor below them."""
        layer = pygame.Surface((MAZE_PX, MAZE_PX), pygame.SRCALPHA)
        for row, col in self._window_tiles(game):
            x, y = col * C, row * C + C
            shaft = [(x + 20, y), (x + C - 20, y), (x + C + 4, y + C - 8), (x + 16, y + C - 8)]
            pygame.draw.polygon(layer, (*MOON, 18), shaft)
        return layer

    def _window_tiles(self, game):
        """Wall tiles with floor below them that show a tall window (every few walls)."""
        tiles = []
        for row in range(config.GRID_SIZE - 1):
            for col in range(config.GRID_SIZE):
                if (game.grid[row, col] and (row, col) not in game.layout.decor
                        and self._open(game, row + 1, col) and (row * 5 + col * 3) % 6 == 1):
                    tiles.append((row, col))
        return tiles

    def _make_parquet(self):
        """One tile of herringbone ("point de Hongrie") oak parquet, reused for every floor tile."""
        tile = pygame.Surface((C, C))
        tile.fill(OAK_A)
        step, rise = 10, C // 4
        for i, y in enumerate(range(-C, 2 * C, step)):
            band = [(0, y), (C // 2, y - rise), (C, y), (C, y + step), (C // 2, y + step - rise), (0, y + step)]
            pygame.draw.polygon(tile, OAK_A if i % 2 else OAK_B, band)
            pygame.draw.lines(tile, OAK_SEAM, False, [(0, y), (C // 2, y - rise), (C, y)], 1)
        pygame.draw.line(tile, OAK_SEAM, (C // 2, 0), (C // 2, C), 1)
        pygame.draw.rect(tile, OAK_SEAM, (0, 0, C, C), 1)
        return tile

    def _draw_wall(self, surface, rect, row, col, game):
        """Three-quarter view: a limestone top, and where floor lies below, a burgundy
        gallery wall face with a gilt moulding and either a painting or a moonlit window."""
        pygame.draw.rect(surface, STONE, rect)
        for i, y in enumerate(range(rect.top, rect.bottom, C // 2)):
            pygame.draw.line(surface, STONE_JOINT, (rect.left, y), (rect.right, y), 1)
            x = rect.left + (C // 2 if i % 2 else C // 4)
            pygame.draw.line(surface, STONE_JOINT, (x, y), (x, y + C // 2), 1)
        pygame.draw.rect(surface, STONE_CAP, (rect.left, rect.top, C, 4))
        for d_col, x in ((-1, rect.left), (1, rect.right - 1)):        # darker edge beside open floor
            if self._open(game, row, col + d_col):
                pygame.draw.line(surface, STONE_SHADOW, (x, rect.top), (x, rect.bottom), 2)
        if not self._open(game, row + 1, col):
            return
        face = pygame.Rect(rect.left, rect.bottom - FACE, C, FACE)
        pygame.draw.rect(surface, WALL_RED, face)
        pygame.draw.line(surface, GILT, (face.left, face.top), (face.right, face.top), 2)
        pygame.draw.rect(surface, WALL_RED_DARK, (face.left, face.bottom - 5, C, 5))
        if (row, col) in self._window_tiles(game):
            self._draw_window(surface, face)
        elif (row * 7 + col * 3) % 3 == 0:
            self._draw_wall_painting(surface, face.centerx, face.centery - 1, row + col)

    def _draw_window(self, surface, face):
        """A tall arched window with moonlight behind the glass."""
        window = pygame.Rect(0, 0, 22, FACE - 6)
        window.midbottom = (face.centerx, face.bottom - 4)
        pygame.draw.rect(surface, (40, 56, 96), window, border_radius=9)
        pygame.draw.rect(surface, (120, 150, 210), window.inflate(-6, -6), border_radius=7)
        pygame.draw.line(surface, (40, 56, 96), (window.centerx, window.top + 2), (window.centerx, window.bottom), 2)
        pygame.draw.rect(surface, GILT_DARK, window, 2, border_radius=9)

    def _draw_wall_painting(self, surface, cx, cy, seed):
        """A small landscape in a gilt frame (sky, hills, sun), varied by seed."""
        skies = [(70, 110, 160), (200, 120, 80), (60, 80, 120), (150, 170, 190)]
        lands = [(70, 110, 60), (110, 90, 50), (50, 80, 70), (130, 120, 70)]
        frame = pygame.Rect(0, 0, 26, 17)
        frame.center = (cx, cy)
        pygame.draw.rect(surface, GILT_DARK, frame.inflate(4, 4))
        pygame.draw.rect(surface, GILT, frame)
        canvas = frame.inflate(-4, -4)
        pygame.draw.rect(surface, skies[seed % 4], canvas)
        pygame.draw.ellipse(surface, lands[seed % 4], (canvas.left - 4, canvas.centery, canvas.width + 8, canvas.height))
        pygame.draw.circle(surface, (250, 230, 160), (canvas.right - 6, canvas.top + 5), 3)

    def _draw_stand(self, surface, centre, kind):
        """Display furniture that stays after the theft: a wooden plinth (jewels),
        an easel (painting) or a marble pedestal (vase)."""
        cx, cy = centre
        pygame.draw.ellipse(surface, (40, 28, 20), (cx - 22, cy + 16, 44, 12))
        if kind == "J":
            pygame.draw.rect(surface, (74, 46, 30), (cx - 18, cy + 2, 36, 20))
            pygame.draw.rect(surface, GILT, (cx - 18, cy + 2, 36, 4))
        elif kind == "V":
            pygame.draw.rect(surface, (200, 194, 182), (cx - 10, cy + 2, 20, 20))
            pygame.draw.rect(surface, (236, 232, 222), (cx - 13, cy, 26, 5))
            pygame.draw.rect(surface, (236, 232, 222), (cx - 13, cy + 19, 26, 4))
            pygame.draw.line(surface, (170, 164, 152), (cx + 5, cy + 5), (cx + 5, cy + 19), 2)
        else:
            for dx in (-12, 12):
                pygame.draw.line(surface, (92, 62, 36), (cx, cy - 22), (cx + dx, cy + 22), 4)
            pygame.draw.line(surface, (92, 62, 36), (cx - 13, cy + 6), (cx + 13, cy + 6), 3)

    def _draw_exit(self, surface, rect, now):
        """An open doorway with a glowing green mat and an EXIT sign, always visible."""
        pulse = 0.8 + 0.2 * math.sin(now / 400)
        for radius, alpha in ((C, 22), (C * 3 // 4, 30), (C // 2, 40)):        # soft green light spill
            glow = pygame.Surface((2 * radius, 2 * radius), pygame.SRCALPHA)
            pygame.draw.circle(glow, (70, 230, 120, round(alpha * pulse)), (radius, radius), radius)
            surface.blit(glow, (rect.centerx - radius, rect.centery - radius))
        door = rect.inflate(-16, -18).move(0, 6)
        pygame.draw.rect(surface, (18, 22, 20), door)
        pygame.draw.rect(surface, (90, 220, 130), door, 3)
        pygame.draw.polygon(surface, (96, 70, 48),
                            [door.topleft, (door.left + 12, door.top + 5),
                             (door.left + 12, door.bottom - 3), door.bottomleft])
        sign = pygame.Rect(0, 0, 44, 16)
        sign.center = (rect.centerx, rect.top + 10)
        pygame.draw.rect(surface, (30, 170, 80), sign, border_radius=3)
        label = self.small.render("EXIT", True, (240, 255, 240))
        surface.blit(label, label.get_rect(center=sign.center))

    # ------------------------------------------------------------ light, treasures
    def _draw_light(self, game):
        """Soft night lighting: a darkness map and a warm flashlight map, built per tile and then
        smoothly scaled up, so light fades gently. Only tiles the guard can see are lit."""
        n = config.GRID_SIZE
        visible = set(game.visible_tiles())
        dark = pygame.Surface((n, n), pygame.SRCALPHA)
        warm = pygame.Surface((n, n), pygame.SRCALPHA)
        for row in range(n):
            for col in range(n):
                level = self._tile_light(game, visible, row, col)
                dark.set_at((col, row), (6, 10, 34, round(185 * (1 - level))))
                warm.set_at((col, row), (255, 200, 120, round(95 * level)))
        for layer in (dark, warm):
            blocky = pygame.transform.scale(layer, (n * 4, n * 4))
            self.screen.blit(pygame.transform.smoothscale(blocky, (MAZE_PX, MAZE_PX)), (0, 0))

    def _tile_light(self, game, visible, row, col):
        """0 = dark, 1 = brightest. Lit floor fades with distance; walls borrow from lit neighbours."""
        def floor_light(r, c):
            if (r, c) not in visible:
                return 0.0
            dist = abs(r - game.guard_pos[0]) + abs(c - game.guard_pos[1])
            return 0.35 + 0.65 * (1 - dist / (game.vision + 1))
        if not game.grid[row, col]:
            return floor_light(row, col)
        around = [floor_light(row + dr, col + dc) for dr, dc in config.MOVES[:4]
                  if 0 <= row + dr < config.GRID_SIZE and 0 <= col + dc < config.GRID_SIZE]
        return max(0.55, 0.8 * max(around, default=0.0))      # walls stay readable at night

    def _light_surface(self, rgba):
        """A tile-sized translucent surface of one colour (cached)."""
        if rgba not in self.light_cache:
            surface = pygame.Surface((C, C), pygame.SRCALPHA)
            surface.fill(rgba)
            self.light_cache[rgba] = surface
        return self.light_cache[rgba]

    def _draw_treasures(self, game, now):
        """Vitrines, paintings and vases with their points; an empty case, bare easel
        or empty pedestal once stolen."""
        for tile, kind in game.layout.treasures.items():
            cx, cy = tile_centre(tile)
            present = tile in game.treasures
            if kind == "J":
                self._draw_vitrine(cx, cy, present, now)
            elif present and kind == "A":
                self._draw_masterpiece(self.screen, cx, cy - 6, 1.0)
            elif present:
                self._draw_vase(self.screen, cx, cy - 6, 1.0)
            if present:
                self._draw_price_tag(cx, cy, config.TREASURES[kind][1])

    def _draw_price_tag(self, cx, cy, points):
        """A small gold label with the treasure's points."""
        label = self.small.render(str(points), True, PANEL_BG)
        tag = label.get_rect(center=(cx + C // 2 - 16, cy + C // 2 - 10)).inflate(8, 2)
        pygame.draw.rect(self.screen, GOLD, tag, border_radius=5)
        self.screen.blit(label, label.get_rect(center=tag.center))

    def _draw_vase(self, surface, cx, cy, scale):
        """A blue-and-white porcelain vase."""
        s = scale
        body = [(cx - round(5 * s), cy - round(14 * s)), (cx + round(5 * s), cy - round(14 * s)),
                (cx + round(4 * s), cy - round(9 * s)), (cx + round(11 * s), cy + round(1 * s)),
                (cx + round(7 * s), cy + round(10 * s)), (cx - round(7 * s), cy + round(10 * s)),
                (cx - round(11 * s), cy + round(1 * s)), (cx - round(4 * s), cy - round(9 * s))]
        pygame.draw.polygon(surface, (238, 240, 246), body)
        pygame.draw.polygon(surface, (40, 70, 150), body, 2)
        pygame.draw.line(surface, (40, 70, 150), (cx - round(9 * s), cy), (cx + round(9 * s), cy), 2)
        pygame.draw.circle(surface, (60, 100, 190), (cx, cy + round(4 * s)), max(2, round(3 * s)))
        pygame.draw.line(surface, (40, 70, 150), (cx - round(6 * s), cy - round(14 * s)),
                         (cx + round(6 * s), cy - round(14 * s)), 2)

    def _draw_vitrine(self, cx, cy, present, now):
        """A glass case on the plinth: a tiara inside, or broken glass after the theft."""
        glass = pygame.Rect(0, 0, 32, 28)
        glass.center = (cx, cy - 11)
        if present:
            self._draw_tiara(self.screen, cx, cy - 8, 1.0)
            if (now // 450) % 3 == 0:
                self._sparkle(self.screen, (cx + 9, cy - 18))
        case = pygame.Surface(glass.size, pygame.SRCALPHA)
        case.fill(GLASS)
        self.screen.blit(case, glass.topleft)
        pygame.draw.rect(self.screen, (235, 245, 255), glass, 2)
        pygame.draw.line(self.screen, (255, 255, 255), (glass.left + 5, glass.top + 4), (glass.left + 5, glass.bottom - 6), 1)
        if not present:
            for a, b in (((glass.left + 4, glass.top + 4), (glass.centerx, glass.centery)),
                         ((glass.centerx, glass.centery), (glass.right - 5, glass.top + 8)),
                         ((glass.centerx, glass.centery), (glass.centerx - 3, glass.bottom - 3))):
                pygame.draw.line(self.screen, (255, 255, 255), a, b, 1)

    def _draw_tiara(self, surface, cx, cy, scale):
        """A gold tiara with three coloured stones."""
        w = round(22 * scale)
        pygame.draw.arc(surface, GILT, (cx - w // 2, cy - round(6 * scale), w, round(16 * scale)), 0, math.pi, 3)
        for dx, colour, lift in ((-7, SAPPHIRE, 2), (0, RUBY, 5), (7, EMERALD, 2)):
            pygame.draw.circle(surface, colour, (cx + round(dx * scale), cy - round(lift * scale)), max(2, round(3 * scale)))

    def _draw_masterpiece(self, surface, cx, cy, scale):
        """A portrait in a heavy gilt frame (an original, generic painting)."""
        frame = pygame.Rect(0, 0, round(30 * scale), round(36 * scale))
        frame.center = (cx, cy)
        pygame.draw.rect(surface, GILT_DARK, frame.inflate(4, 4))
        pygame.draw.rect(surface, GILT, frame)
        canvas = frame.inflate(-round(8 * scale), -round(8 * scale))
        pygame.draw.rect(surface, (40, 62, 50), canvas)
        pygame.draw.ellipse(surface, (110, 70, 50), (canvas.centerx - round(8 * scale), canvas.centery,
                                                     round(16 * scale), canvas.height // 2 + 2))
        pygame.draw.circle(surface, (220, 180, 140), (canvas.centerx, canvas.centery - round(2 * scale)),
                           max(2, round(5 * scale)))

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

    def _draw_thief(self, xy, loot, now):
        """Cat burglar: black outfit and balaclava, grey gloves; carries the loot once stolen."""
        x, y = xy
        y += round(math.sin(now / 180) * 1.5)
        self._shadow(x, y)
        if loot:
            self._draw_sack(x + k(15), y + k(2), len(loot))
        body = pygame.Rect(0, 0, k(26), k(25))
        body.center = (x, y + k(8))
        pygame.draw.ellipse(self.screen, (78, 78, 96), body.inflate(3, 3))      # faint rim: visible in the dark
        pygame.draw.ellipse(self.screen, (26, 26, 32), body)
        pygame.draw.line(self.screen, (60, 60, 70), (x, body.top + k(4)), (x, body.bottom - k(3)), 2)   # zip
        pygame.draw.line(self.screen, (45, 45, 55), (body.left + k(3), y + k(11)), (body.right - k(3), y + k(11)), 3)
        for side in (-1, 1):                                                               # gloves
            pygame.draw.circle(self.screen, (90, 90, 100), (x + side * k(13), y + k(10)), k(3))
        pygame.draw.circle(self.screen, (78, 78, 96), (x, y - k(9)), k(11) + 1)
        pygame.draw.circle(self.screen, (22, 22, 28), (x, y - k(9)), k(11))                 # balaclava
        pygame.draw.rect(self.screen, SKIN, (x - k(8), y - k(12), k(16), k(6)), border_radius=3)  # eye slit
        pygame.draw.circle(self.screen, (30, 30, 40), (x - k(4), y - k(9)), k(2))
        pygame.draw.circle(self.screen, (30, 30, 40), (x + k(4), y - k(9)), k(2))
        if "A" in loot:
            self._draw_masterpiece(self.screen, x - k(15), y + k(6), 0.6)

    def _draw_sack(self, x, y, count):
        """A loot sack with a gold badge counting the treasures inside."""
        pygame.draw.circle(self.screen, (92, 70, 52), (x, y + k(4)), k(10))
        pygame.draw.circle(self.screen, (60, 44, 30), (x, y + k(4)), k(10), 2)
        pygame.draw.line(self.screen, (50, 36, 24), (x - k(5), y - k(3)), (x + k(5), y - k(3)), 3)
        badge = (x + k(9), y - k(6))
        pygame.draw.circle(self.screen, OUTLINE, badge, k(7) + 1)
        pygame.draw.circle(self.screen, GOLD, badge, k(7))
        number = self.bold.render(str(count), True, PANEL_BG)
        self.screen.blit(number, number.get_rect(center=badge))

    def _draw_guard(self, xy, now, jacket):
        """Museum security agent: jacket (colour = difficulty level), shirt and tie, ID badge,
        earpiece and a flashlight."""
        x, y = xy
        self._shadow(x, y)
        body = pygame.Rect(0, 0, k(28), k(26))
        body.center = (x, y + k(8))
        pygame.draw.ellipse(self.screen, OUTLINE, body.inflate(4, 4))
        pygame.draw.ellipse(self.screen, jacket, body)
        pygame.draw.polygon(self.screen, (240, 240, 236), [(x - k(6), body.top + k(2)), (x + k(6), body.top + k(2)),
                                                          (x, body.top + k(12))])          # shirt
        pygame.draw.line(self.screen, (30, 30, 40), (x, body.top + k(4)), (x, body.top + k(12)), 3)  # tie
        pygame.draw.rect(self.screen, GOLD, (x + k(5), y + k(5), k(5), k(4)))              # ID badge
        pygame.draw.circle(self.screen, OUTLINE, (x, y - k(9)), k(10) + 2)
        pygame.draw.circle(self.screen, SKIN, (x, y - k(9)), k(10))                        # head
        pygame.draw.ellipse(self.screen, (52, 40, 32), (x - k(10), y - k(20), k(20), k(10)))  # hair
        pygame.draw.circle(self.screen, (40, 30, 30), (x - k(4), y - k(8)), k(2))
        pygame.draw.circle(self.screen, (40, 30, 30), (x + k(4), y - k(8)), k(2))
        pygame.draw.line(self.screen, (30, 30, 30), (x - k(10), y - k(9)), (x - k(10), y - k(3)), 2)  # earpiece
        flicker = round(math.sin(now / 150))                                               # flashlight
        fx, fy = x + k(15), y + k(10)
        pygame.draw.rect(self.screen, (40, 40, 46), (fx - k(3), fy - k(8), k(6), k(10)), border_radius=2)
        pygame.draw.circle(self.screen, (255, 230, 150), (fx, fy - k(9)), k(4) + flicker)
        pygame.draw.circle(self.screen, (255, 252, 230), (fx, fy - k(9)), k(2))

    def _draw_footsteps(self, game, thief_xy, now):
        """Expanding amber rings at the thief when the guard hears footsteps."""
        if game.guard_senses != "hears":
            return
        x, y = thief_xy
        for i in range(2):
            phase = ((now / 700) + i / 2) % 1
            radius = round(10 + 26 * phase)
            ring = pygame.Surface((2 * radius + 4, 2 * radius + 4), pygame.SRCALPHA)
            pygame.draw.circle(ring, (245, 175, 60, round(200 * (1 - phase))), (radius + 2, radius + 2), radius, 2)
            self.screen.blit(ring, (x - radius - 2, y + k(14) - radius - 2))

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
        rect = pygame.Rect(MAZE_PX + 12, top, SIDE_PX - 24, height)
        pygame.draw.rect(self.screen, PANEL_CARD, rect, border_radius=8)
        return rect

    def _draw_panel(self, game, info):
        """Title, night progress, goal, guard status, score and controls."""
        left = MAZE_PX + 24
        pygame.draw.rect(self.screen, PANEL_BG, (MAZE_PX, 0, SIDE_PX, MAZE_PX))
        y = self._text("MUSEUM HEIST", (left, 14), self.title_font, GOLD)
        y = self._text(f"Paris · {game.layout.display_name}", (left, y), self.small, TEXT_DIM)
        y = self._text(f"{info['who']} vs {info['guard']}", (left, y), self.small, TEXT_DIM)
        self._draw_eiffel(MAZE_PX + SIDE_PX - 38, 12)
        y = self._draw_night_bar(game, y + 8)
        y = self._draw_goal(game, y + 8)
        y = self._draw_status(game, y + 8)
        y = self._draw_score(info["score"], info.get("points"), y + 8)
        for line in self._wrap(f"Difficulty: {self._difficulty_label(info)}", self.small, SIDE_PX - 28):
            y = self._text(line, (left - 12, y + 4), self.small, GOLD) - 4
        self._draw_controls(info.get("human", True), y + 8)

    def _draw_eiffel(self, x, top):
        """A small Eiffel Tower silhouette in the panel header."""
        half = [(0, 0), (2, 10), (4, 28), (8, 44), (16, 62), (9, 62), (5, 54)]   # right half, top to base
        right = [(x + dx, top + dy) for dx, dy in half]
        left = [(x - dx, top + dy) for dx, dy in reversed(half)]
        pygame.draw.polygon(self.screen, GILT_DARK, right + left)
        for dy, width in ((28, 6), (44, 10)):                                      # the two platforms
            pygame.draw.line(self.screen, GILT, (x - width, top + dy), (x + width, top + dy), 2)

    def _draw_night_bar(self, game, top):
        """Turns left before dawn, as a bar that turns from night blue to sunrise orange."""
        card = self._card(top, 50)
        self._text(f"Night: turn {game.turn} of {config.MAX_TURNS}", (card.left + 12, card.top + 6), self.font)
        bar = pygame.Rect(card.left + 12, card.top + 30, card.width - 24, 10)
        pygame.draw.rect(self.screen, (16, 18, 40), bar, border_radius=6)
        frac = min(1.0, game.turn / config.MAX_TURNS)
        colour = (int(lerp(60, 250, frac)), int(lerp(80, 150, frac)), int(lerp(170, 60, frac)))
        if frac > 0:
            pygame.draw.rect(self.screen, colour, (bar.left, bar.top, max(6, int(bar.width * frac)), bar.height),
                             border_radius=6)
        return card.bottom

    def _draw_goal(self, game, top):
        """What the thief has to do next, and what is in the bag."""
        card = self._card(top, 74)
        left = card.left + 12
        self._text("GOAL", (left, card.top + 6), self.small, TEXT_DIM)
        if game.carrying:
            goal = "Steal more, or escape!"
            bag = f"Bag: {len(game.loot)} item{'s' if len(game.loot) > 1 else ''}, {game.loot_value} points"
        else:
            goal = "Steal at least one treasure"
            bag = "Then leave by a green EXIT"
        self._text(goal, (left, card.top + 24), self.bold)
        self._text(bag, (left, card.top + 46), self.small, GOLD if game.carrying else TEXT_DIM)
        icons = {"J": lambda cx, cy: self._draw_tiara(self.screen, cx, cy + 3, 0.6),
                 "A": lambda cx, cy: self._draw_masterpiece(self.screen, cx, cy, 0.42),
                 "V": lambda cx, cy: self._draw_vase(self.screen, cx, cy, 0.6)}
        left_on_display = sorted(game.layout.treasures[t] for t in game.treasures)   # mini icons, top right
        for i, kind in enumerate(reversed(left_on_display)):
            icons[kind](card.right - 18 - i * 18, card.top + 14)
        return card.bottom

    def _draw_status(self, game, top):
        """A coloured chip with what the guard senses right now."""
        card = self._card(top, 76)
        self._text("THE GUARD", (card.left + 12, card.top + 6), self.small, TEXT_DIM)
        chip = pygame.Rect(card.left + 12, card.top + 24, card.width - 24, 24)
        pygame.draw.rect(self.screen, SENSE_COLOURS[game.guard_senses], chip, border_radius=12)
        label = self.bold.render(SENSE_LABELS[game.guard_senses], True, (255, 255, 255))
        self.screen.blit(label, label.get_rect(center=chip.center))
        hint = "Lit tiles = what the guard can see"
        self._text(hint, (card.left + 12, card.top + 54), self.small, TEXT_DIM)
        return card.bottom

    def _difficulty_label(self, info):
        """'Level 3 Normal · Auto' (plus a pending manual change)."""
        mode = "Auto" if info["dda_on"] else "Manual"
        text = f"Level {info['level']} {info['params']['name']} · {mode}"
        if info.get("pending_level"):
            text += f" → {info['pending_level']} next game"
        return text

    def _draw_score(self, score, points, top):
        """Points banked this session, plus how the games ended."""
        card = self._card(top, 74)
        left = card.left + 12
        self._text("SCORE", (left, card.top + 6), self.small, TEXT_DIM)
        if points:
            x = self._text_inline("Total ", left, card.top + 22, TEXT_DIM)
            x = self._text_inline(f"{points['total']}", x, card.top + 22, GOLD, self.bold)
            x = self._text_inline("   Best ", x, card.top + 22, TEXT_DIM)
            self._text_inline(f"{points['best']}", x, card.top + 22, GOLD, self.bold)
        parts = [("Escaped", score["escaped"], ESCAPED_COLOUR), ("Caught", score["caught"], STOPPED_COLOUR),
                 ("Dawn", score["timeout"], (230, 170, 80))]
        x = left
        for name, value, colour in parts:
            x2 = self._text_inline(f"{name} ", x, card.top + 48, TEXT_DIM, self.small)
            x = self._text_inline(f"{value}", x2, card.top + 46, colour, self.bold) + 12
        return card.bottom

    def _text_inline(self, text, x, y, colour, font=None):
        """Draw text and return the x where it ends (for text on one line)."""
        surf = (font or self.font).render(text, True, colour)
        self.screen.blit(surf, (x, y))
        return x + surf.get_width()

    def _draw_controls(self, human, top):
        """Keyboard help at the bottom of the panel."""
        lines = (["Arrows/WASD move · Space wait"] if human else ["Watching a bot play"])
        lines += ["+ / − difficulty · M auto on/off", "R restart · 1/2/3 museum",
                  "Tab guard's mind · Esc quit"]
        card = self._card(top, min(12 + 18 * len(lines), MAZE_PX - top - 10))
        y = card.top + 6
        for line in lines:
            y = self._text(line, (card.left + 12, y), self.small, TEXT_DIM) + 2
        return card.bottom

    # ------------------------------------------------------------ result
    def _draw_result(self, game, human, level_change=None):
        """Big end-of-game card over the museum (plus any difficulty change)."""
        items = f"{len(game.loot)} treasure{'s' if len(game.loot) != 1 else ''}"
        titles = {"caught": ("CAUGHT!", f"The guard wins: {items} lost, 0 points", (220, 70, 70)),
                  "escaped": ("ESCAPED!", f"Got away with {items}: {game.score} points", (100, 210, 120)),
                  "timeout": ("DAWN!", "The sun is up: the heist failed, 0 points", (240, 170, 70))}
        title, subtitle, colour = titles[game.status]
        shade = pygame.Surface((MAZE_PX, MAZE_PX), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 120))
        self.screen.blit(shade, (0, 0))
        card = pygame.Rect(0, 0, 380, 156 if level_change else 130)
        card.center = (MAZE_PX // 2, MAZE_PX // 2)
        pygame.draw.rect(self.screen, PANEL_BG, card, border_radius=14)
        pygame.draw.rect(self.screen, colour, card, 3, border_radius=14)
        big = self.big.render(title, True, colour)
        self.screen.blit(big, big.get_rect(center=(card.centerx, card.top + 40)))
        sub = self.font.render(subtitle, True, TEXT)
        self.screen.blit(sub, sub.get_rect(center=(card.centerx, card.top + 78)))
        y = card.top + 104
        if level_change:
            change = self.bold.render(level_change, True, GOLD)
            self.screen.blit(change, change.get_rect(center=(card.centerx, y)))
            y += 26
        hint = "Press R to play again" if human else "Next game starting..."
        small = self.small.render(hint, True, TEXT_DIM)
        self.screen.blit(small, small.get_rect(center=(card.centerx, y)))

    # ------------------------------------------------------------ the guard's mind
    def _wrap(self, text, font, width):
        """Split text into lines that fit in width pixels."""
        lines, line = [], ""
        for word in text.split():
            trial = f"{line} {word}".strip()
            if font.size(trial)[0] <= width:
                line = trial
            else:
                lines.append(line)
                line = word
        return lines + [line] if line else lines

    def _mind_card(self, top, height):
        """A rounded section in the third column."""
        rect = pygame.Rect(MAZE_PX + SIDE_PX + 2, top, MIND_PX - 14, height)
        pygame.draw.rect(self.screen, PANEL_CARD, rect, border_radius=8)
        return rect

    def _draw_mind_panel(self, info):
        """Third column: the difficulty system, then what the guard senses, values and why."""
        x0 = MAZE_PX + SIDE_PX
        pygame.draw.rect(self.screen, PANEL_BG, (x0, 0, MIND_PX, MAZE_PX))
        self._text("HOW THE GUARD THINKS", (x0 + 12, 16), self.bold, GOLD)
        bottom = self._draw_difficulty(info, 50)
        self._draw_decision(info.get("mind"), bottom + 10)

    def _button(self, name, rect, label, mouse, active=False):
        """A clickable rounded button; highlighted when active or hovered. Remembers its area."""
        hovered = rect.collidepoint(mouse) if mouse else False
        fill = GOLD if active else ((78, 78, 104) if hovered else PANEL_LINE)
        pygame.draw.rect(self.screen, fill, rect, border_radius=8)
        text = self.bold.render(label, True, PANEL_BG if active else TEXT)
        self.screen.blit(text, text.get_rect(center=rect.center))
        self.buttons[name] = rect

    def _draw_difficulty(self, info, top):
        """Auto/Manual switch, -/+ level buttons, settings, last 10 games and the escape rate."""
        card = self._mind_card(top, 196)
        left, right = card.left + 12, card.right - 12
        mouse = info.get("mouse")
        self._text("DIFFICULTY", (left, card.top + 10), self.small, TEXT_DIM)
        self._button("auto", pygame.Rect(right - 128, card.top + 6, 60, 24), "Auto", mouse, info["dda_on"])
        self._button("manual", pygame.Rect(right - 64, card.top + 6, 64, 24), "Manual", mouse, not info["dda_on"])
        level, params = info["level"], info["params"]
        self._button("easier", pygame.Rect(left, card.top + 40, 32, 30), "−", mouse)
        self._button("harder", pygame.Rect(right - 32, card.top + 40, 32, 30), "+", mouse)
        title = self.bold.render(f"Level {level}: {params['name']}", True, TEXT)
        centre = ((left + right) // 2 + 8, card.top + 55)
        self.screen.blit(title, title.get_rect(center=centre))
        dot_x = title.get_rect(center=centre).left - 14
        pygame.draw.circle(self.screen, LEVEL_COLOURS[level - 1], (dot_x, card.top + 55), 7)
        detail = (f"Sight {params['vision']} · Hearing {params['hearing']} · "
                  f"Slips {params['mistake_rate']:.0%} · {params['speed']}x")
        self._text(detail, (left, card.top + 78), self.small, TEXT_DIM)
        if info.get("pending_level"):
            note = f"Level {info['pending_level']} starts next game"
        elif info["dda_on"]:
            note = "Auto: keeps escapes at 40-60%"
        else:
            note = "Manual: stays at this level"
        self._text(note, (left, card.top + 98), self.small, GOLD if info.get("pending_level") else TEXT)
        self._draw_recent(info["recent"], left, card.top + 124)
        self._draw_band(info["escape_rate"], len(info["recent"]), pygame.Rect(left, card.top + 146, right - left, 40))
        return card.bottom

    def _draw_recent(self, recent, left, top):
        """The last 10 results as dots: green = thief escaped, red = not."""
        self._text("Last 10 games:", (left, top), self.small, TEXT_DIM)
        for i in range(config.DDA_WINDOW):
            colour = PANEL_LINE if i >= len(recent) else (ESCAPED_COLOUR if recent[i] else STOPPED_COLOUR)
            pygame.draw.circle(self.screen, colour, (left + 104 + i * 14, top + 9), 5)

    def _draw_band(self, rate, n, area):
        """Escape-rate bar with the 40-60% target band shaded."""
        text = "Escape rate: no games yet" if rate is None else \
            f"Escape rate {round(rate * n)}/{n} = {rate:.0%}"
        self._text(text, (area.left, area.top), self.small, TEXT)
        target = self.small.render("target 40-60%", True, (120, 190, 130))
        self.screen.blit(target, target.get_rect(topright=(area.right, area.top)))
        bar = pygame.Rect(area.left, area.top + 22, area.width, 8)
        pygame.draw.rect(self.screen, PANEL_LINE, bar, border_radius=4)
        band = pygame.Rect(bar.left + round(bar.width * config.DDA_TARGET_LOW), bar.top,
                           round(bar.width * (config.DDA_TARGET_HIGH - config.DDA_TARGET_LOW)), bar.height)
        pygame.draw.rect(self.screen, (90, 150, 100), band)
        if rate is not None:
            x = bar.left + round(bar.width * rate)
            pygame.draw.rect(self.screen, TEXT, (x - 2, bar.top - 4, 4, bar.height + 8))

    def _draw_decision(self, mind, top):
        """What the learning guard sensed, its five Q-values, the action it chose and why."""
        card = self._mind_card(top, MAZE_PX - top - 14)
        left, width = card.left + 12, card.width - 24
        self._text("THE GUARD'S LAST DECISION", (left, card.top + 6), self.small, TEXT_DIM)
        if mind is None or mind.get("pending"):
            note = ("Waiting for the guard's first move." if mind else
                    "This guard follows hand-written rules, so it has no learned values to show. "
                    "Play against the learning guard (python play.py) to see its reasoning.")
            y = card.top + 30
            for line in self._wrap(note, self.small, width):
                y = self._text(line, (left, y), self.small, TEXT)
            return
        y = card.top + 26
        for line in mind["lines"]:
            y = self._text(f"· {line}", (left, y), self.small, TEXT) - 2
        y = self._draw_q_bars(mind, left, y + 4, width)
        self._text("WHY", (left, y + 2), self.small, TEXT_DIM)
        y += 20
        for line in self._wrap(mind["why"], self.small, width):
            y = self._text(line, (left, y), self.small, TEXT)

    def _draw_q_bars(self, mind, left, top, width):
        """One bar per action, centred on zero; the chosen action is outlined in gold."""
        self._text(f"Learned values Q (state {mind['state']})", (left, top), self.small, TEXT_DIM)
        scale = max(1.0, max(abs(v) for v in mind["q"]))
        label_w, mid = 52, left + 52 + (width - 52 - 46) // 2
        half = (width - 52 - 46) // 2
        y = top + 20
        for action, value in enumerate(mind["q"]):
            value = 0.0 if abs(value) < 0.05 else value          # avoid showing "-0.0"
            chosen = action == mind["action"]
            self._text(config.ACTION_NAMES[action], (left, y - 2), self.small, TEXT if chosen else TEXT_DIM)
            length = round(half * abs(value) / scale)
            colour = (110, 200, 130) if value >= 0 else (210, 100, 100)
            bar = pygame.Rect(mid if value >= 0 else mid - length, y + 2, max(1, length), 12)
            pygame.draw.rect(self.screen, colour, bar)
            pygame.draw.line(self.screen, PANEL_LINE, (mid, y), (mid, y + 16), 1)
            self._text(f"{value:+.1f}", (left + label_w + 2 * half + 6, y - 2), self.small,
                       TEXT if chosen else TEXT_DIM)
            if chosen:
                pygame.draw.rect(self.screen, GOLD, (left - 4, y - 3, width + 8, 20), 1, border_radius=4)
            y += 19
        tag = "chosen: " + config.ACTION_NAMES[mind["action"]] + ("  (random slip)" if mind["mistake"] else "  (best value)")
        return self._text(tag, (left, y + 2), self.small, GOLD)
