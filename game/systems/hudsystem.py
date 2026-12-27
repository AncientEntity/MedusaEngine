import pygame

from engine.ecs import EntitySystem, Scene
from engine.systems.renderer import RenderingSystem
from game import assets
from game.course import BLUE, RED, NONE
from game.holes import BALL_ORDER
from game.prefabs import ORDER_HUD
from game.systems.ballsystem import COSTS, BALL_NAMES, ABOUT, RELOAD, MAX_BEETLES
from game.ui import CreateCanvas

DARK, EDGE, SOFT = (32, 34, 52), (96, 88, 112), (52, 54, 78)
CARD_X, CARD_WIDTH = 100, 74
CLUB_X, CLUB_WIDTH = CARD_X + 4 * (CARD_WIDTH + 4) + 4, 84


def Clock(seconds):
    return f"{int(seconds) // 60}:{int(seconds) % 60:02d}"


class HudSystem(EntitySystem):
    """The bars along the top and bottom."""
    def __init__(self):
        super().__init__()
        self.removeOnHeadless = True
        self.shownDew = 0.0
        self.dimmed = {}
        self.shownHealth = {BLUE: 100.0, RED: 100.0}

    def OnEnable(self, currentScene : Scene):
        self.top = CreateCanvas(currentScene, "Top bar", ORDER_HUD, 0, -168, 640, 24, alpha=False)
        self.bottom = CreateCanvas(currentScene, "Bottom bar", ORDER_HUD, 0, 156, 640, 48, alpha=False)

    def Update(self, currentScene : Scene):
        self.DrawTop(currentScene, self.top.surface)
        self.DrawBottom(currentScene, self.bottom.surface)

    def DrawTop(self, scene, surface):
        surface.fill(DARK)
        surface.fill(EDGE, (0, 23, 640, 1))
        for team, x, flip in ((BLUE, 6, False), (RED, 634, True)):
            health = max(scene.nests[team].health, 0)
            self.shownHealth[team] += (health - self.shownHealth[team]) * min(self.game.deltaTime * 5, 1)
            width = 132
            left = x if not flip else x - width
            pygame.draw.rect(surface, assets.INK, (left, 5, width, 13))
            for value, color in ((self.shownHealth[team], assets.CREAM), (health, assets.TEAM_COLORS[team])):
                size = round((width - 4) * value / 100)
                surface.fill(color, (left + 2 if not flip else left + width - 2 - size, 7, size, 9))
            assets.DrawText(surface, "Your nest" if not flip else scene.hole.rival, left + (6 if not flip else width - 6), 7, assets.CREAM, 10, 1.0 if flip else 0)
        # Cups held, as little flags
        cups = sorted(scene.structures.cups, key=lambda cup: {BLUE: 0, NONE: 1, RED: 2}[cup.owner])
        x = 320 - len(cups) * 6
        for i, cup in enumerate(cups):
            left = x + i * 12
            surface.fill(assets.CREAM, (left + 2, 5, 1, 13))
            pygame.draw.polygon(surface, assets.TEAM_COLORS[cup.owner], [(left + 3, 5), (left + 10, 8), (left + 3, 11)])
        me = scene.commanders[BLUE]
        over = me.strokes > scene.hole.par
        assets.DrawText(surface, f"Strokes {me.strokes}", 154, 7, assets.BAD if over else assets.CREAM)
        assets.DrawText(surface, f"Par {scene.hole.par}", 222, 7, assets.GREY)
        assets.DrawText(surface, Clock(scene.clock), 384, 7, assets.GOLD if scene.structures.rushed else assets.CREAM)
        assets.DrawText(surface, "Esc: pause", 490, 7, assets.GREY, 10, 1.0)

    def DrawBottom(self, scene, surface):
        me = scene.commanders[BLUE]
        player = scene.player
        surface.fill(DARK)
        surface.fill(EDGE, (0, 0, 640, 1))
        # Dew
        self.shownDew += (me.dew - self.shownDew) * min(self.game.deltaTime * 12, 1)
        surface.blit(assets.Image("dew"), (8, 10))
        assets.DrawText(surface, str(int(self.shownDew + 0.05)), 25, 7, assets.DEW, 20)
        assets.DrawText(surface, f"+{me.rate:.1f} dew/s", 10, 31, assets.GREY)

        mouse = RenderingSystem.instance.screenMousePosition
        mx, my = mouse[0] + 320, mouse[1] + 180 - 312
        player.hoverCard = None
        hint = None
        for i, kind in enumerate(BALL_ORDER):
            card = pygame.Rect(CARD_X + i * (CARD_WIDTH + 4), 4, CARD_WIDTH, 40)
            unlocked = kind in scene.hole.balls
            chosen = me.kind == kind
            hover = card.collidepoint(mx, my)
            if hover:
                player.hoverCard = i
                hint = ABOUT[kind] if unlocked else "Unlocked on a later hole."
            pygame.draw.rect(surface, SOFT if hover and unlocked else assets.INK, card, border_radius=3)
            pygame.draw.rect(surface, assets.GOLD if chosen else EDGE if unlocked else SOFT, card, 2 if chosen else 1, border_radius=3)
            if not unlocked:
                assets.DrawText(surface, "Locked", card.centerx, 18, (96, 92, 110), 10, 0.5)
                continue
            afford = me.dew >= COSTS[kind]
            icon = assets.Frames("icons", 20, 20)[i]
            surface.blit(icon, (card.x + 4, card.y + 5))
            if not afford:          # Fills up as you save
                part = me.dew / COSTS[kind]
                hidden = round(20 * (1 - part))
                surface.blit(self.Dim(i), (card.x + 4, card.y + 5), (0, 0, 20, hidden))
            assets.DrawText(surface, BALL_NAMES[kind], card.x + 27, card.y + 6, assets.CREAM if afford else assets.GREY)
            assets.DrawText(surface, str(COSTS[kind]), card.x + 27, card.y + 17, assets.DEW if afford else assets.BAD)
            assets.DrawText(surface, f"key {i + 1}", card.x + 27, card.y + 28, assets.GREY)
            if chosen and me.cooldown > 0:
                surface.fill(assets.GOLD, (card.x + 3, card.bottom - 4, round((CARD_WIDTH - 6) * (1 - me.cooldown / RELOAD)), 2))
        # Club
        card = pygame.Rect(CLUB_X, 4, CLUB_WIDTH, 40)
        if card.collidepoint(mx, my):
            player.hoverCard = "club"
            hint = "Chips fly over water, rocks and enemies." if me.chip else "Rolling balls mow, bowl and bounce."
        pygame.draw.rect(surface, SOFT if player.hoverCard == "club" else assets.INK, card, border_radius=3)
        pygame.draw.rect(surface, EDGE, card, 1, border_radius=3)
        points = [(card.x + 8 + i * 2, card.y + 22 - (4 * (i / 12) * (1 - i / 12) * 15 if me.chip else 0)) for i in range(13)]
        pygame.draw.lines(surface, assets.GOLD, False, points, 2)
        pygame.draw.circle(surface, assets.CREAM, points[-1], 2.5)
        assets.DrawText(surface, "Chip" if me.chip else "Roll", card.right - 5, card.y + 6, assets.GOLD, 10, 1.0)
        assets.DrawText(surface, "Q / wheel", card.right - 5, card.y + 28, assets.GREY, 10, 1.0)

        # Beetles, or what the mouse is over
        x = CLUB_X + CLUB_WIDTH + 8
        if hint:
            self.Wrap(surface, hint, x, 5, 632 - x)
        else:
            mine = scene.combat.Beetles(BLUE)
            chosen = sum(b.selected for b in mine)
            surface.blit(assets.Frames("beetle_blue", 17, 17)[14], (x, 3))
            assets.DrawText(surface, f"{len(mine)}/{MAX_BEETLES}" if not chosen else f"{chosen} picked", x + 20, 7, assets.CREAM)
            assets.DrawText(surface, "Right-click: send", x + 2, 20, assets.GREY)
            assets.DrawText(surface, "Space: pick all", x + 2, 32, assets.GREY)

    def Dim(self, index):
        if index not in self.dimmed:
            icon = assets.Frames("icons", 20, 20)[index].copy()
            icon.fill((90, 90, 105), special_flags=pygame.BLEND_RGB_MULT)
            self.dimmed[index] = icon
        return self.dimmed[index]

    def Wrap(self, surface, text, x, y, width):
        line = ""
        for word in text.split() + [None]:
            longer = f"{line} {word}".strip()
            if word is None or assets.Text(longer, assets.CREAM).get_width() > width:
                assets.DrawText(surface, line, x, y, assets.CREAM)
                y += 11
                line = word
            else:
                line = longer
