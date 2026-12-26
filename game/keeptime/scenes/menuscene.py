import pygame

from game.arcade.launcher import OpenArcade
from game.keeptime.constants import INK, INK_SOFT, ORDER_GRID, PAPER, PAPER_DARK, WHITE
from game.keeptime.movements import MOVEMENTS
from game.keeptime.performance import Performance, SHOW
from game.keeptime.prefabs.stageprefabs import CreateNote, CreateProp
from game.keeptime.prefabs.uiprefabs import CreateButton, CreateLabel, CreatePicture, CreateTextButton, DrawPanel, GetFont
from game.keeptime.save import save
from game.keeptime.scenes.staffscene import StaffScene
from game.keeptime.systems.pausesystem import DrawStars
from game.keeptime.systems.soundsystem import SoundSystem

# Mary had a little lamb, whose fleece was white as rests
TUNE = [("harp", 0, 6), ("harp", 2, 7), ("harp", 4, 8), ("harp", 6, 7), ("harp", 8, 6), ("harp", 10, 6), ("harp", 12, 6),
        ("drum", 4, 6), ("drum", 14, 8), ("bell", 0, 8), ("horn", 8, 8), ("drum", 7, 8), ("fork", 13, 8)]


class MenuScene(StaffScene):
    def __init__(self):
        super().__init__(Performance(0, phase=SHOW))
        self.name = "Menu"

    def Init(self):
        super().Init()
        self.SetPage(0)
        for kind, column, row in TUNE:
            CreateNote(self, kind, column, row)

        patch = pygame.Surface((760, 200), pygame.SRCALPHA)  # So that the staff doesn't run through the title
        for i in range(24):
            pygame.draw.rect(patch, PAPER + (min(255, 14 + i * 14),), (i * 2, i * 2, 760 - i * 4, 200 - i * 4), border_radius=40)
        CreatePicture(self, patch, 640, 142, ORDER_GRID, screenSpace=False)
        CreateLabel(self, "KEEP TIME", 640, 112, 96, INK, bold=True)
        CreateLabel(self, "The rests are coming to end the music. Write some more.", 640, 190, 21, INK_SOFT, italic=True)
        CreateProp(self, "keep", 180, 236, spin=30)
        CreateProp(self, "keep", 1100, 236, spin=-30)

        for i in range(3):
            unlocked = save.Unlocked(i)
            CreateButton(self, 640 + (i - 1) * 262, 306, self.DrawMovement(i, unlocked),
                         (lambda i=i: self.pause.Play(i)) if unlocked else self.Locked)

        buttons = [("Sound", self.pause.Open)]
        if save.stars[2]:
            buttons = [("Da Capo (endless)", lambda: self.pause.Play(2, True)), ("The concert", self.pause.GoToConcert)] + buttons
        buttons.append(("All games", self.Quit))
        for i, (text, onClick) in enumerate(buttons):
            CreateTextButton(self, 640 + (i - (len(buttons) - 1) / 2) * 224, 672, text, onClick, 212)
        if save.bestEndless:
            CreateLabel(self, f"Da Capo best: wave {save.bestEndless}", 640, 706, 14, PAPER_DARK, italic=True)

    def DrawMovement(self, index, unlocked):
        movement = MOVEMENTS[index]
        fill = (252, 222, 142) if unlocked and not save.stars[index] else WHITE if unlocked else (206, 190, 168)
        card = DrawPanel(248, 100, fill, INK)
        ink = INK if unlocked else INK_SOFT
        for text, font, y in ((f"{movement.numeral}. {movement.title}", GetFont(25, True, True), 12),
                              (f"{movement.tempo} beats a minute" if unlocked else "Finish the one before", GetFont(14), 43)):
            image = font.render(text, True, ink)
            card.blit(image, (124 - image.get_width() // 2, y))
        if unlocked:
            card.blit(DrawStars(save.stars[index], 14), (124 - 42, 64))
        return card

    def Locked(self):
        SoundSystem.Sound("no")

    def Quit(self):
        OpenArcade(self.game)
