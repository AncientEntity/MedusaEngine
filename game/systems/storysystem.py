import math

import pygame

from engine.ecs import EntitySystem
from game.components.canvas import CanvasRenderer
from game.core import art, pixelfont
from game.core.levels import ROOMS
from game.core.session import FULL_FLASK, SONS, Run, session
from game.systems.curtain import CurtainSystem
from game.systems.jukebox import Danger, Play
from game.systems.menusystem import AnyKey, MenuSystem

LETTERS_PER_SECOND = 46


def Names(sons):
    names = [SONS[s] for s in sons]
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def Pages(story):
    run = session.run
    if story == "intro":
        return ["\"Right, boys. Vesper House. The client wants it empty by dawn.\"",
                "\"Every stick of furniture goes on a chalk mark. Then you walk out of the front door. Simple.\"",
                "\"Now. The client says there's a tenant who won't leave. Blind as a boot. But it hears EVERYTHING.\"",
                "\"So when you shove something, don't stand about admiring it.\"",
                "\"Albert, you're the eldest. In you go.\""]
    if story in ("break1", "break2"):
        first = {"break1": "\"That's downstairs done. Sit down, get this in you.\"", "break2": "\"Only the attic left. Drink up, lads.\""}[story]
        if run.lost and not run.nephews:
            middle = f"\"...Where's {Names(run.lost)}?\" Nobody answers him."
        elif run.nephews:
            middle = f"\"You nephews are all right. Don't tell your mother about {Names([s for s in run.lost if s < 5])}.\""
        else:
            middle = "\"All five of you. Well. Don't look so surprised, I'm not.\""
        last = {"break1": "\"Upstairs the boards complain and there's a clock that won't shut up. Mind your feet.\"",
                "break2": "\"New line on the docket. It says: one tenant. There's a wardrobe up there. You see where I'm going with this.\""}[story]
        return [first, middle, last]
    if story == "gameover":
        return ["Mr Grubb sat in the van until the tea went cold.", "Then he painted over two words on the side of it.",
                "In the morning he telephoned his sister. She had three boys, and none of them had ever asked what he did."]
    if story == "ending":
        if run.nephews:
            return ["The house is empty. So is most of the van.", f"{Names(run.sons)} rode home up front. Nobody spoke.",
                    "\"I'll have to get the sign done,\" said Mr Grubb."]
        if len(run.sons) == 5:
            return ["The house is empty. Five caps on five hooks.", "In the back, the wardrobe knocks. Three slow knocks, then a pause.",
                    "\"Leave it,\" says Mr Grubb. \"It's paid for.\""]
        if len(run.sons) == 1:
            return ["The house is empty. There is a great deal of room in the van.", f"{SONS[run.sons[0]]} holds the wardrobe shut with his back, all the way home.",
                    "\"I'll have to get the sign done,\" said Mr Grubb. \"It only wants one letter off.\""]
        return ["The house is empty. The van is not as full as it was.", f"{Names(run.sons)} came home. {Names(run.lost)} did not.",
                "In the back, the wardrobe knocks. For a moment, it sounds like someone they know."]
    return [""]


class StorySystem(EntitySystem):
    """Mr Grubb talking in the van, the bad ending, and the good one with the takings."""
    def __init__(self):
        super().__init__([])
        self.removeOnHeadless = True
        self.story = session.story
        self.pages = Pages(self.story)
        self.page = 0
        self.letters = 0.0
        self.time = 0.0
        self.tally = False
        self.scene = None
        self.record = False

    def OnEnable(self, currentScene):
        self.scene = currentScene
        currentScene.CreateEntity("Story", [0, 0], [CanvasRenderer(self.Draw, 0)])
        run = session.run
        if self.story in ("break1", "break2"):
            run.tea = FULL_FLASK
            run.SetCheckpoint()
            session.SaveRun()
        elif self.story == "ending":
            self.record = run.pay > session.bestPay
            session.bestPay = max(session.bestPay, run.pay)
            session.bestSons = max(session.bestSons, 0 if run.nephews else len(run.sons))
            session.saved = None
            session.Save()
            Play("engine")

    def Update(self, currentScene):
        self.time += self.game.deltaTime
        Danger(0)
        if currentScene.GetSystemByClass(CurtainSystem).closing:
            return
        if AnyKey(pygame.K_ESCAPE) and self.story != "ending":
            self.Leave()
            return
        text = self.pages[self.page]
        before = int(self.letters)
        self.letters = min(len(text), self.letters + self.game.deltaTime * LETTERS_PER_SECOND)
        if not self.tally and int(self.letters) // 3 != before // 3:
            Play("type")
        if AnyKey(pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER, pygame.K_ESCAPE) or currentScene.GetSystemByClass(MenuSystem).clicked:
            if self.tally:
                Play("uipick")
                self.Leave()
            elif self.letters < len(text):
                self.letters = len(text)
            elif self.page + 1 < len(self.pages):
                Play("uimove")
                self.page += 1
                self.letters = 0
            elif self.story == "ending":
                Play("stamp")
                self.tally = True
            else:
                Play("uipick")
                self.Leave()

    def Leave(self):
        from game.scenes import Scenes
        where = "menu" if self.story == "ending" else "room"
        if where == "menu":
            session.run = Run()
            session.menuPage = "main"
        self.scene.GetSystemByClass(CurtainSystem).Close(lambda: self.game.LoadScene(Scenes()[where]))

    def Draw(self, target, stage):
        if self.story == "ending":
            self.DrawRoad(target)
        else:
            self.DrawVan(target)
        if self.tally:
            self.DrawTally(target)
            return
        art.Panel(target, (40, 262, 400, 44))
        pixelfont.DrawWrapped(target, self.pages[self.page], 50, 269, 380, art.BONE, letters=int(self.letters))
        if self.letters >= len(self.pages[self.page]) and int(self.time * 2.5) % 3:
            pixelfont.Draw(target, "ENTER", 432, 294, art.LAMP, 1, "right")

    def DrawVan(self, target):
        target.blit(art.Get("van_inside"), (0, -8))
        run = session.run
        if self.story == "gameover":
            for hook in range(5):
                target.blit(pygame.transform.scale_by(art.Get("cap_none"), 2), (84 + hook * 66, 52))
        else:
            crew = sorted(run.sons + [s for s in run.lost if (s >= 5) == run.nephews])
            for hook, son in enumerate(crew):
                here = son in run.sons
                swing = round(math.sin(self.time * 1.7 + hook) * 1.4) if here else 0
                target.blit(pygame.transform.scale_by(art.Get(f"cap_{son}" if here else "cap_none"), 2), (84 + hook * 66 + swing, 52))
                pixelfont.Draw(target, SONS[son], 100 + hook * 66, 98, art.BONE if here else (110, 78, 82), 1, "center")
        talking = self.letters < len(self.pages[self.page]) and int(self.time * 9) % 2
        target.blit(art.Get("grubb"), (208, 159 - (1 if talking else 0)))
        for puff in range(3):       # Steam from the pot
            t = (self.time * 0.5 + puff / 3) % 1
            x = 420 + math.sin(t * 7 + puff) * 3
            pygame.draw.circle(target, (150, 128, 130), (int(x), int(172 - t * 34)), int(1 + t * 3), 1)
        glow = art.Get("light_glow")
        target.blit(glow, (337 + int(math.sin(self.time * 9)), 130), special_flags=pygame.BLEND_RGB_ADD)

    def DrawRoad(self, target):
        target.blit(art.Get("title_house"), (0, 0))
        dawn = min(1, self.time / 14)
        target.fill((int(70 * dawn), int(34 * dawn), int(22 * dawn)), special_flags=pygame.BLEND_RGB_ADD)
        x = round(-160 + 200 * (1 - (1 - min(1, self.time / 3.2)) ** 3))
        rattle = int(self.time * 14) % 2 if self.time < 3.2 else 0
        DrawFirmVan(target, x, 172 + rattle)

    def DrawTally(self, target):
        run = session.run
        art.Panel(target, (232, 24, 224, 230))
        pixelfont.Draw(target, "THE FIRM", 344, 34, art.LAMP, 2, "center", art.INK)
        stamps = sum(sum(s) for s in run.stamps.values())
        pounds = f"{run.pay // 20} pounds {run.pay % 20} shillings"
        rows = [("Came home", str(len(run.sons)) + (" nephews" if run.nephews else " sons" if len(run.sons) != 1 else " son")),
                ("Did not", str(len(run.lost))), ("Stamps", f"{stamps} of {len(ROOMS) * 3}"), ("Takings", pounds)]
        for index, (label, value) in enumerate(rows):
            pixelfont.Draw(target, label, 244, 66 + index * 16, art.MAUVE)
            pixelfont.Draw(target, value, 444, 66 + index * 16, art.BONE, 1, "right")
        if self.record:
            pixelfont.Draw(target, "Best takings yet!", 344, 134, art.LAMP, 1, "center")
        everyone = sorted(run.sons + run.lost)
        for index, son in enumerate(everyone):
            x = 344 - len(everyone) * 13 + index * 26 + 5
            home = son in run.sons
            target.blit(art.Get(f"cap_{son}" if home else "cap_none"), (x, 156))
        rank = "GRUBB & NEPHEWS" if run.nephews else {5: "GRUBB & SONS", 1: "GRUBB & SON"}.get(len(run.sons), "GRUBB & SOME SONS")
        pixelfont.Draw(target, rank, 344, 196, art.LAMP, 1, "center", art.INK)
        if int(self.time * 2.5) % 3:
            pixelfont.Draw(target, "ENTER", 344, 232, art.BONE, 1, "center")


def DrawFirmVan(target, x, y):
    """The van, with whoever is left painted on the side"""
    target.blit(art.Get("van"), (x, y))
    run = session.run
    plate = pygame.Rect(x + 13, y + 16, 86, 36)
    pixelfont.Draw(target, "GRUBB", plate.centerx, plate.y + 3, art.BONE, 2, "center", art.INK)
    if run.nephews:
        pygame.draw.rect(target, (92, 36, 46), (plate.x + 6, plate.y + 20, 74, 13))
        pixelfont.Draw(target, "& nephews", plate.centerx, plate.y + 22, art.PALE, 1, "center")
    else:
        text = "& SON" if len(run.sons) == 1 else "& SONS"
        pixelfont.Draw(target, text, plate.centerx, plate.y + 19, art.LAMP, 1, "center", art.INK)
