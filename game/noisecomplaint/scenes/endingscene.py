import pygame

from engine.components.rendering.spriterenderer import SpriteRenderer
from game.noisecomplaint import assets, pixelfont
from game.noisecomplaint.opponents import OPPONENTS
from game.noisecomplaint.rhythm import conductor
from game.noisecomplaint.save import save
from game.noisecomplaint.scenes.basescene import BaseScene
from game.noisecomplaint.scenes.storyscene import DialogueSystem
from game.noisecomplaint.scenes.titlescene import CREAM, DIM, GOLD, INK
from game.noisecomplaint.scenes.towerscene import GRADE_COLORS
from game.noisecomplaint.systems.menusystem import Entry, MenuComponent, Panel


class EndingScene(BaseScene):
    """Morning."""
    def __init__(self):
        self.dialogue = DialogueSystem([
            ("nod", "...LISTEN."), ("", "NOTHING. NOT A NOTE."), ("nod", "RIGHT. SHOWER, COAT, BUS, WORK. I CAN DO THIS."),
            ("", "YOUR PHONE LIGHTS UP. IT SAYS: SUNDAY."), ("nod", "...")], self.Credits, self.OnLine)
        self.dialogue.delay = 1.4
        self.credits = False
        super().__init__("Morning", "dawn", [self.dialogue])

    def Build(self):
        self.Backdrop("bedroom_dawn")
        self.sprites = assets.Fighter("nod")
        self.nod = SpriteRenderer(self.sprites.Get("idle0", 1), 20)
        self.nod.offset = self.sprites.Offset(1)
        self.nodEntity = self.CreateEntity("Wilma", [-30, 50], [self.nod])
        self.Canvas("Credits", self.DrawCredits, 90)
        self.menu = MenuComponent(240, 246, 16, 0.5)
        self.CreateEntity("Menu", [0, 0], [self.menu])
        save["finished"] = True
        save.Write()

    def OnLine(self, index):
        if index == 4:
            self.nod.sprite = self.sprites.Get("dizzy1", 1)

    def Credits(self):
        from game.noisecomplaint.scenes.titlescene import TitleScene
        self.credits = True
        self.dialogue.lines = []
        self.nod.sprite = self.sprites.Get("ko1", 1)        # Back to bed
        self.nodEntity.position = [-148, 22]
        self.effects.Flash(CREAM, 0.5)
        self.menu.Open([Entry("GOOD NIGHT", lambda: self.transition.Go(TitleScene))])

    def DrawCredits(self, target):
        if not self.credits:
            return
        for i in range(3):
            t = (conductor.beat / 4 + i / 3) % 1
            pixelfont.Draw(target, "Z", 34 + i * 6 + t * 18, 128 - t * 50, CREAM, 1 + int(t * 2), 0.5, INK, alpha=int(255 * (1 - t)))
        Panel(target, (196, 20, 270, 208))
        pixelfont.Draw(target, "SILENCE", 331, 32, GOLD, 3, 0.5, INK, bold=True, shadow=INK)
        for i, opponent in enumerate(OPPONENTS[1:]):
            grade = save["grades"].get(opponent.key, ["-", 0])
            y = 66 + i * 20
            pixelfont.Draw(target, opponent.name, 212, y, opponent.color, 1, 0, INK)
            pixelfont.Draw(target, str(grade[1]), 416, y, CREAM, 1, 1)
            pixelfont.Draw(target, grade[0], 442, y - 4, GRADE_COLORS.get(grade[0], DIM), 2, 0.5, INK)
        total = sum(save["grades"].get(o.key, ["-", 0])[1] for o in OPPONENTS[1:])
        pygame.draw.line(target, (122, 98, 168), (212, 168), (450, 168))
        pixelfont.Draw(target, "TOTAL", 212, 176, DIM)
        pixelfont.Draw(target, str(total), 416, 176, GOLD, 1, 1)
        pixelfont.Draw(target, "REMATCH THEM ALL FOR BETTER GRADES,", 331, 198, DIM, 1, 0.5)
        pixelfont.Draw(target, "OR TRY IT AS AN INSOMNIAC.", 331, 210, DIM, 1, 0.5)
