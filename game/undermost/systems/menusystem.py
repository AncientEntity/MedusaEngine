"""Every full screen menu: a stack of pages made of buttons, sliders and toggles, for mouse or keyboard."""

import pygame

from engine.ecs import EntitySystem
from engine.input import Input
from engine.logging import Log, LOG_WARNINGS
from engine.tools.platform import IsPlatformWeb
from game.undermost.assets import Art, CREAM, DIM, GOLD, INK, PANEL, PANEL_LIGHT, Text
from game.undermost.components.gamecomponents import CanvasRenderer
from game.undermost.constants import *
from game.undermost.settings import Settings
from game.undermost.sound import Sound
from game.undermost.systems.rendering import PointerSystem

ITEM_H = 22


class Item:
    def __init__(self, label, action=None, slider=None, value=None):
        self.label = label      # str, or a function returning one
        self.action = action    # Called on click, or on left/right with -1 or 1 if it takes a value
        self.slider = slider    # Settings key, 0 to 1
        self.value = value      # Function returning the text on the right
        self.rect = pygame.Rect(0, 0, 0, 0)

    def Label(self):
        return self.label() if callable(self.label) else self.label


class Page:
    def __init__(self, items, x, y, width=150, draw=None, dim=0, back=None, cards=False):
        self.items, self.x, self.y, self.width = items, x, y, width
        self.draw, self.dim, self.back = draw, dim, back
        self.cards = cards      # Laid out side by side, and drawn by the page itself
        self.age = 0.0
        self.focus = 0


class MenuSystem(EntitySystem):
    def __init__(self):
        super().__init__()
        self.pages = []
        self.time = 0.0
        self.dragging = None

    def OnEnable(self, currentScene):
        self.scene = currentScene
        self.pointer = currentScene.GetSystemByClass(PointerSystem)
        currentScene.CreateEntity("Menu", [0, 0], [CanvasRenderer(self.Draw, DRAW_MENU)])

    def Open(self, page):
        self.pages.append(page)

    def Back(self):
        if self.pages:
            self.pages.pop()
            Sound.Play("click", 0.6)

    def Clear(self):
        self.pages = []

    def Update(self, currentScene):
        self.time += self.game.deltaTime
        if not self.pages or currentScene.IsFading():
            return
        page = self.pages[-1]
        page.age += self.game.deltaTime
        for i, item in enumerate(page.items):
            if page.cards:
                item.rect = pygame.Rect(131 + i * 130, 124, 118, 130)
            else:
                item.rect = pygame.Rect(page.x, page.y + i * ITEM_H, page.width, ITEM_H - 4)
        if page.cards and page.age < 0.45: # Pops up mid-dig, so don't take a stray click as the choice
            return

        position = self.pointer.position
        for i, item in enumerate(page.items):
            if self.pointer.moved and item.rect.collidepoint(position) and page.focus != i:
                page.focus = i
                Sound.Play("hover", 0.5)
        if not page.items:
            return
        step = (Input.KeyDown(pygame.K_DOWN) or Input.KeyDown(pygame.K_s)) - (Input.KeyDown(pygame.K_UP) or Input.KeyDown(pygame.K_w))
        if page.cards:
            step = (Input.KeyDown(pygame.K_RIGHT) or Input.KeyDown(pygame.K_d)) - (Input.KeyDown(pygame.K_LEFT) or Input.KeyDown(pygame.K_a))
        if step:
            page.focus = (page.focus + step) % len(page.items)
            Sound.Play("hover", 0.5)
        item = page.items[page.focus]
        side = (Input.KeyDown(pygame.K_RIGHT) or Input.KeyDown(pygame.K_d)) - (Input.KeyDown(pygame.K_LEFT) or Input.KeyDown(pygame.K_a))

        if not self.pointer.held[0]:
            if self.dragging:
                Sound.Play("click", 0.7)
                Settings.Save()
            self.dragging = None
        if self.dragging:
            self.SetSlider(self.dragging, (position[0] - self.dragging.rect.right + 74) / 66)
        elif item.slider and side:
            self.SetSlider(item, Settings.values[item.slider] + side * 0.1)
            Settings.Save()
            Sound.Play("click", 0.7)
        elif self.pointer.down[0]:
            hit = next((it for it in page.items if it.rect.collidepoint(position)), None)
            if hit and hit.slider:
                self.dragging = hit
                self.SetSlider(hit, (position[0] - hit.rect.right + 74) / 66)
            elif hit:
                self.pointer.Consume()
                self.Activate(hit)
        elif Input.KeyDown(pygame.K_RETURN) or Input.KeyDown(pygame.K_SPACE) or (side and item.value):
            self.Activate(item)

    def Activate(self, item):
        if item.action:
            Sound.Play("click", 0.8)
            item.action()

    def SetSlider(self, item, value):
        Settings.values[item.slider] = round(max(0.0, min(1.0, value)), 2)
        Sound.RefreshVolume()

    # ---------------------------------------------------------------- drawing
    def Draw(self, target, rendering):
        if not self.pages:
            return
        page = self.pages[-1]
        if page.dim:
            shade = pygame.Surface(SCREEN)
            shade.fill(INK)
            shade.set_alpha(page.dim)
            target.blit(shade, (0, 0))
        if page.draw:
            page.draw(target, self.time)
        for i, item in enumerate([] if page.cards else page.items):
            rect = item.rect
            if not rect.width:
                continue
            focused = i == page.focus
            box = rect.inflate(2, 2) if focused else rect
            pygame.draw.rect(target, INK, box.move(0, 2), border_radius=4)
            pygame.draw.rect(target, (120, 62, 44) if focused else PANEL_LIGHT, box, border_radius=4)
            pygame.draw.rect(target, GOLD if focused else (84, 70, 110), box, 1, border_radius=4)
            color = CREAM if focused else (214, 202, 222)
            y = rect.y + 6
            if item.slider or item.value:
                Text.Draw(target, item.Label(), (rect.x + 9, y), color)
            else:
                Text.Draw(target, item.Label(), (rect.centerx, y), color, align="center")
            if item.slider:
                bar = pygame.Rect(rect.right - 74, rect.y + 7, 66, 4)
                target.fill(INK, bar)
                target.fill(GOLD, (bar.x, bar.y, int(66 * Settings.values[item.slider]), 4))
                target.fill(CREAM, (bar.x + int(64 * Settings.values[item.slider]) - 1, bar.y - 3, 4, 10))
            elif item.value:
                Text.Draw(target, item.value(), (rect.right - 9, y), GOLD, align="right")


# ------------------------------------------------------------------------ shared pages
def Panel(target, rect, title=None):
    pygame.draw.rect(target, INK, pygame.Rect(rect).move(0, 3), border_radius=6)
    pygame.draw.rect(target, PANEL, rect, border_radius=6)
    pygame.draw.rect(target, (84, 70, 110), rect, 1, border_radius=6)
    if title:
        Text.Draw(target, title, (rect[0] + rect[2] // 2, rect[1] + 10), GOLD, scale=2, align="center")


def SettingsPage(menu, centerX, dim=0, withDifficulty=True):
    def Toggle(key):
        Settings.values[key] = not Settings.values[key]
        Settings.Save()
    def Fullscreen():
        try:
            pygame.display.toggle_fullscreen()
            Settings.values["fullscreen"] = bool(pygame.display.is_fullscreen())
            Settings.Save()
        except pygame.error as error:
            Log(f"Could not change to fullscreen: {error}", LOG_WARNINGS)
    def Difficulty():
        Settings.values["difficulty"] = (Settings.values["difficulty"] + 1) % len(DIFFICULTIES)
        Settings.Save()
    items = [Item("Music", slider="music"), Item("Sounds", slider="sfx"),
             Item("Screen shake", lambda: Toggle("shake"), value=lambda: "On" if Settings.values["shake"] else "Off")]
    if not IsPlatformWeb():
        items.append(Item("Fullscreen", Fullscreen, value=lambda: "On" if Settings.values["fullscreen"] else "Off"))
    if withDifficulty:
        items.append(Item("Magma", Difficulty, value=lambda: DIFFICULTIES[Settings.values["difficulty"]][0]))
    items.append(Item("Back", menu.Back))
    height = 52 + len(items) * ITEM_H
    top = 180 - height // 2
    return Page(items, centerX - 95, top + 38, 190, lambda target, time: Panel(target, (centerX - 110, top, 220, height), "Settings"), dim, back=True)


HELP = [
    ("Climb out", [
        (("cit0_0", "cit1_1", "cit2_0"), "Undermost is the lowest town in the world, and the Kiln below it has woken. Lead your people up through three seals to the sky."),
        (("seal",), "Each seal is raised by hands. You need {}, then {}, then {} people in town.".format(*SEAL_HANDS)),
        (("house0",), "Magma swallows whatever it reaches. Keep building higher, and salvage what you leave behind."),
        (("ic_heart",), "If you die, one of your people takes up the drill. When nobody is left, the town is lost."),
    ]),
    ("Dig", [
        (("player_run0", "drill0"), "A and D walk. W or Space jumps, then burns steam to fly. Aim with the mouse, hold left click to drill."),
        (("scaffold", "house0"), "Hold W to climb scaffolds and buildings for free. Your town is your ladder."),
        (("iron0", "glow0", "chest", "pod"), "Look for iron, glow crystal, old caches and lost miners."),
        (("boulder", "gas"), "Boulders fall when undermined and firedamp explodes. Both crack buildings. Point at one and press E to repair it."),
    ]),
    ("Build", [
        (("house0", "farm0"), "Townsfolk need beds and food. While there is spare of both, new hands keep coming."),
        (("house0", "house0"), "Burrows that touch each other sleep more. A farm that touches a Burrow feeds more."),
        (("lantern",), "You can only build where it is lit, so light the way up. Every building sheds some light."),
        (("forge0", "moles0", "chiller0"), "Forges harden your drill, Mole Halls dig ore, Chillers slow the magma. Water stops it for a while."),
    ]),
]


def Big(name): # Small sprites are doubled so that they read next to buildings
    sprite = Art.Get(name)
    return sprite if sprite.get_width() > 16 or name.startswith(("iron", "glow", "gas", "boulder", "chest", "scaffold")) else pygame.transform.scale_by(sprite, 2)


def HelpPage(menu, centerX, dim=0):
    state = {"page": 0}
    def Next():
        if state["page"] == len(HELP) - 1:
            menu.Back()
        else:
            state["page"] += 1
    def DrawHelp(target, time):
        rect = (centerX - 190, 28, 380, 304)
        title, rows = HELP[state["page"]]
        Panel(target, rect, title)
        Text.Draw(target, f"{state['page'] + 1}/{len(HELP)}", (rect[0] + rect[2] - 12, rect[1] + 12), DIM, align="right")
        y = rect[1] + 38
        for sprites, text in rows:
            sprites = [Big(s) for s in sprites]
            width = sum(s.get_width() + 3 for s in sprites)
            x = rect[0] + 58 - width // 2
            for sprite in sprites:
                target.blit(sprite, (x, y + 20 - sprite.get_height() // 2))
                x += sprite.get_width() + 3
            lines = Text.Wrap(text, 250)
            for i, line in enumerate(lines):
                Text.Draw(target, line, (rect[0] + 114, y + 20 - len(lines) * 6 + i * 12), CREAM)
            y += 55
    return Page([Item(lambda: "Next" if state["page"] < len(HELP) - 1 else "Got it", Next)], centerX - 60, 304, 120, DrawHelp, dim, back=True)
