from game.core.sound import Play
from game.scenes.basescene import *
from game.systems.continuesystem import ContinueSystem

LETTER = """To whoever kept the key,

I ran this press for fifty-one years. By day, handbills and jam labels. By night, the other customers.

They come in off the lane at dusk, a little see-through, and always short of the same thing: one word, the right one, to finish their line. Set it in metal and they can rest.

They take the letters with them, so mind your stock. Pay the rent. Feed the cat if she lets you.

I shan't be in tomorrow. I died on Tuesday."""


class LetterScene(BaseScene):
    """Nell's letter, before the first night."""
    music = "music_foundry"
    background = "bg_foundry"
    canPause = True

    def GameSystems(self):
        return [ContinueSystem()]

    def Build(self):
        self.age = 0
        self.AddPanel("Letter", (140, 34, 364, 292), self.DrawLetter, lambda: int(self.age * 90), 10)

    def Update(self):
        super().Update()
        if not self.paused:
            self.age += self.game.deltaTime

    def Next(self):
        if self.age * 90 < len(LETTER):
            self.age = 100
            return
        from game.scenes.shiftscene import ShiftScene
        Play("click")
        self.GoTo(ShiftScene)

    def DrawLetter(self, surface):
        Paper(surface, (0, 0, 360, 288))
        pygame.draw.rect(surface, PAPER_DARK, (6, 6, 348, 276), 1)
        Text(surface, "QUOIN & CO. PRINTERS", 180, 22, RED_DARK, "big", 0.5)
        pygame.draw.line(surface, RED_DARK, (40, 40), (320, 40))
        shown = int(self.age * 90)
        y = 54
        for line in Wrap(LETTER, 300):
            if shown <= 0:
                break
            Text(surface, line[:shown], 30, y, PAPER_INK)
            shown -= len(line) + 1
            y += 11
        if self.age * 90 >= len(LETTER):
            Text(surface, "Nell Quoin", 330, 240, RED_DARK, "big", 1)
            x = KeyCap(surface, "ENTER", 132, 261)
            Text(surface, "Light the lamps", x + 6, 264)
