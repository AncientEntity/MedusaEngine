"""Keyboard and mouse menus, shared by the title, the pause screen and the settings."""
import pygame

from engine.ecs import Component, EntitySystem, Scene
from engine.input import Input
from engine.systems.renderer import RenderingSystem
from game.noisecomplaint import controls, pixelfont
from game.noisecomplaint.assets import Sfx
from game.noisecomplaint.rhythm import conductor
from game.noisecomplaint.save import save
from game.noisecomplaint.systems.rendering import CanvasComponent
from engine.tools.platform import IsPlatformWeb
from game.noisecomplaint.windowmode import SetFullscreen, Settling

CREAM, DIM, GOLD, INK = (250, 246, 236), (168, 156, 190), (255, 214, 96), (27, 18, 38)
DIFFICULTIES = ("LIGHT SLEEPER", "TIRED", "INSOMNIAC")


class Entry:
    """label may be a function, so a setting can show its value. adjust(-1 or 1) makes it a slider."""
    def __init__(self, label, select=None, adjust=None, hint=""):
        self.label, self.select, self.adjust, self.hint = label, select, adjust, hint

    def Text(self):
        return self.label() if callable(self.label) else self.label


class MenuComponent(Component):
    def __init__(self, x=240, y=120, spacing=16, align=0.5, panel=False, onCancel=None, title=None):
        super().__init__()
        self.x, self.y, self.spacing, self.align = x, y, spacing, align
        self.panel = panel
        self.pages = []             # Stack of (entries, title, onCancel)
        self.index = 0
        self.title, self.onCancel = title, onCancel
        self.active = True
        self.age = 0.0
        self.visibleHint = True

    @property
    def entries(self):
        return self.pages[-1][0] if self.pages else []

    def Open(self, entries, title=None, onCancel=None):
        self.pages.append((entries, title, onCancel, self.index))
        self.index = 0
        self.age = 0.0

    def Back(self):
        self.index = self.pages.pop()[3]
        self.age = 0.0

    def Close(self):
        self.pages.clear()
        self.index = 0


class MenuSystem(EntitySystem):
    def __init__(self):
        super().__init__([MenuComponent])
        self.removeOnHeadless = True
        self.lastMouse = None
        self.mouseWasDown = True    # A click that is still held from the last scene doesn't count

    def OnNewComponent(self, menu: MenuComponent):
        self.scene.AddComponent(CanvasComponent(lambda target, m=menu: self.Draw(target, m), 900), menu.parentEntity)

    def OnEnable(self, currentScene: Scene):
        self.scene = currentScene

    def Row(self, menu, i):
        width = max([pixelfont.Width(e.Text()) for e in menu.entries] + [80]) + 24
        x = menu.x - width * menu.align
        spacing = menu.spacing if len(menu.entries) < 8 else 15      # The long settings page has to fit too
        return pygame.Rect(round(x), menu.y + i * spacing - 4, width, spacing)

    def Update(self, currentScene: Scene):
        mouse = RenderingSystem.instance.mouse
        moved = self.lastMouse is not None and mouse != self.lastMouse and not Settling()
        self.lastMouse = mouse
        down = Input.MouseButtonPressed(0)
        clicked = down and not self.mouseWasDown
        self.mouseWasDown = down
        transition = next((s for s in currentScene.systems if type(s).__name__ == "TransitionSystem"), None)
        if transition and transition.busy:
            return

        for menu in currentScene.components[MenuComponent][:]:
            if not menu.active or not menu.entries:
                continue
            fresh = menu.age == 0.0
            menu.age += conductor.realDelta
            if fresh:           # The key press that opened this page is still down this frame
                continue
            count = len(menu.entries)
            step = (controls.Down("down") - controls.Down("up"))
            if step:
                menu.index = (menu.index + step) % count
                Sfx("move")
            hovered = next((i for i in range(count) if self.Row(menu, i).collidepoint(mouse)), None)
            if hovered is not None and (moved or clicked) and hovered != menu.index:
                menu.index = hovered
                Sfx("move")
            entry = menu.entries[menu.index]
            side = controls.Down("right") - controls.Down("left")
            if side and entry.adjust:
                entry.adjust(side)
                Sfx("move")
            elif controls.Confirm() or (clicked and hovered == menu.index):
                if entry.select:
                    Sfx("ok")
                    entry.select()
                elif entry.adjust:
                    row = self.Row(menu, menu.index)
                    entry.adjust(-1 if clicked and mouse[0] < row.centerx else 1)
                    Sfx("move")
            elif controls.Cancel():
                if len(menu.pages) > 1:
                    Sfx("back")
                    menu.Back()
                elif menu.pages[-1][2]:
                    Sfx("back")
                    menu.pages[-1][2]()

    def Draw(self, target, menu):
        if not menu.active or not menu.entries:
            return
        entries, title, _, _ = menu.pages[-1]
        rows = [self.Row(menu, i) for i in range(len(entries))]
        if menu.panel:
            box = rows[0].unionall(rows[1:]).inflate(28, 20)
            if title:
                box.y -= 24
                box.height += 24
            if entries[menu.index].hint:
                box.height += 14
            box.width = max(box.width, 190, *(pixelfont.Width(e.hint) + 20 for e in entries))
            box.centerx = menu.x
            Panel(target, box)
            if title:
                pixelfont.Draw(target, title, box.centerx, box.y + 9, GOLD, 2, 0.5, INK)
        for i, (entry, row) in enumerate(zip(entries, rows)):
            chosen = i == menu.index
            x = menu.x if menu.align == 0.5 else menu.x + 12
            text = entry.Text()
            if chosen:
                bob = round(conductor.Pulse(2) * 2)
                pygame.draw.rect(target, (92, 70, 140), row.inflate(-4, -2), border_radius=3)
                pixelfont.Draw(target, ">", row.x + 3 + bob, row.y + 4, GOLD)
            pixelfont.Draw(target, text, x, row.y + 4, GOLD if chosen else CREAM, 1, menu.align, INK)
        hint = entries[menu.index].hint
        if hint and menu.panel:
            pixelfont.Draw(target, hint, menu.x, rows[-1].bottom + 5, DIM, 1, 0.5)


def Panel(target, rect, fill=(44, 32, 66), edge=(122, 98, 168), alpha=236):
    rect = pygame.Rect(rect)
    surface = pygame.Surface(rect.size, pygame.SRCALPHA)
    pygame.draw.rect(surface, (*INK, alpha), surface.get_rect(), border_radius=5)
    pygame.draw.rect(surface, (*edge, alpha), surface.get_rect().inflate(-2, -2), border_radius=4)
    pygame.draw.rect(surface, (*fill, alpha), surface.get_rect().inflate(-4, -4), border_radius=3)
    target.blit(surface, rect)


def SettingsEntries(engine, menu, calibrate=None, danger=False):
    """The same settings page for the title and the pause menu."""
    def Bar(label, key):
        return lambda: f"{label}  < {chr(1) * save[key]}{chr(2) * (10 - save[key])} >"

    def Volume(key):
        def Change(side):
            save[key] = max(0, min(10, save[key] + side))
            conductor.ApplyVolume()
            save.Write()
        return Change

    def Set(key, value, then=None):
        save[key] = value
        save.Write()
        if then:
            then()

    entries = [
        Entry(Bar("MUSIC", "music"), adjust=Volume("music")),
        Entry(Bar("SOUND", "sfx"), adjust=Volume("sfx")),
        Entry(lambda: f"LATENCY  < {save['offset']} MS >", adjust=lambda s: Set("offset", max(-100, min(300, save["offset"] + 5 * s))),
              hint="JUDGED LATE? RAISE IT. EARLY? LOWER IT."),
    ]
    if calibrate:
        entries.append(Entry("CALIBRATE LATENCY...", calibrate, hint="TAP ALONG TO WORK IT OUT."))
    entries += [
        Entry(lambda: f"DIFFICULTY  < {DIFFICULTIES[save['difficulty']]} >", adjust=lambda s: Set("difficulty", (save["difficulty"] + s) % 3),
              hint="CHANGES TIMING WINDOWS AND DAMAGE."),
        Entry(lambda: f"SCREEN SHAKE  < {'ON' if save['shake'] else 'OFF'} >", adjust=lambda s: Set("shake", not save["shake"])),
    ]
    if not IsPlatformWeb():
        entries.append(Entry(lambda: f"FULLSCREEN  < {'ON' if save['fullscreen'] else 'OFF'} >",
                             adjust=lambda s: Set("fullscreen", not save["fullscreen"], lambda: SetFullscreen(engine, save["fullscreen"]))))
    if danger:
        state = {"sure": False}

        def Reset():
            if state["sure"]:
                save.ResetProgress()
            state["sure"] = not state["sure"]
        entries.append(Entry(lambda: "REALLY FORGET EVERYTHING?" if state["sure"] else "RESET PROGRESS", Reset))
    entries.append(Entry("BACK", menu.Back))
    return entries
