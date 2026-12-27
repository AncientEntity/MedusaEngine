"""How it all turned out: the shop goes dark, the landlord comes, or Nell gets her line."""
import math

from game.core.ghostart import GhostFrame
from game.core.run import Run
from game.core.sound import Play
from game.data.guests import NELL_LINE
from game.scenes.basescene import *

ENDINGS = {
    "won": ("THE LAST LINE", "Nell read it twice, the way she checked everything. \"Even spacing,\" she said. \"Good.\"\n\n"
                             "You locked up and walked her down the lane with the lamp. At the gate there was foxglove, and "
                             "a moon like the back of a new plate. When you turned to say so, there was only the lamp.\n\n"
                             "The shop is yours. The bell is already ringing."),
    "dark": ("LIGHTS OUT", "The last candle went out, and the queue in the lane went with it.\n\n"
                           "Word gets round quickly among the dead: nobody is home at Quoin & Co. Somewhere, forty guests "
                           "are still looking for the right word."),
    "evicted": ("OUT OF HOUSE", "The landlord is very sorry. He is always very sorry. He has changed the lock.\n\n"
                                "That night there was a tapping at the shutters, patient at first. The cat sat in the "
                                "window and watched them go."),
}


class EndingScene(BaseScene):
    music = "music_ending"
    background = "bg_shop"

    def Build(self):
        run = self.run = Run.current
        self.outcome = getattr(run, "outcome", "dark")
        self.time = 0
        won = self.outcome == "won"
        if not won and self.outcome == "dark":
            run.score += run.earned + run.tips      # The ledger never got to count these
        self.score = run.score + (200 if won else 0)
        self.record = self.score > Save.Get("bestScore")
        Save.Set("bestScore", max(self.score, Save.Get("bestScore")))
        Save.Set("bestNight", max(run.night, Save.Get("bestNight")))
        if won:
            Save.Set("won", True)
            # Continue from the main menu goes on to the endless nights.
            run.endless = True
            run.score = self.score
            run.night += 1
            run.ResetNight()
            run.BookGuests()
            Save.Set("run", run.ToDict())
        Save.Store()
        self.AddPanel("Ending", (100, 12, 440, 236), self.DrawEnding, order=20)
        self.AddPanel("Ghosts", (0, 250, W, 110), self.DrawGhosts, lambda: int(self.time * 12), 15)

    def Ready(self):
        from game.scenes.foundryscene import FoundryScene
        from game.scenes.titlescene import TitleScene
        Play("win" if self.outcome == "won" else "lose")
        if self.outcome == "won":
            items = [MenuItem("Keep the shop open", lambda: self.GoTo(FoundryScene))]
        else:
            items = [MenuItem(f"Try night {self.run.night} again", self.RestartNight)]
        items.append(MenuItem("Main menu", lambda: self.GoTo(TitleScene)))
        self.menu.Open(Menu(items, y=264, width=150, dim=False))

    def Update(self):
        super().Update()
        self.time += self.game.deltaTime

    def DrawEnding(self, surface):
        run = self.run
        title, text = ENDINGS[self.outcome]
        Paper(surface, (0, 0, 436, 232))
        pygame.draw.rect(surface, PAPER_DARK, (5, 5, 426, 222), 1)
        heading = TextSurface(title, RED_DARK, "big", 2)
        surface.blit(heading, (218 - heading.get_width() // 2, 14))
        y = 46
        if self.outcome == "won":
            for line in Wrap(" ".join(NELL_LINE), 380):
                Text(surface, line, 218, y, RED, align=0.5)
                y += 11
            y += 5
        y = TextBlock(surface, text, 30, y, 376, PAPER_INK)
        pygame.draw.line(surface, PAPER_DARK, (30, 176), (406, 176))
        accuracy = round(100 * run.letters / max(1, run.letters + run.typos))
        stats = [("Score", str(self.score)), ("Words sold", str(run.served)), ("True words", str(run.trueTotal)),
                 ("Clean keys", f"{accuracy}%"), ("Best streak", str(run.bestStreak))]
        for i, (label, value) in enumerate(stats):
            x = 62 + i * 78
            Text(surface, value, x, 186, RED_DARK if i == 0 else PAPER_INK, "big", 0.5)
            Text(surface, label, x, 201, FADED, align=0.5)
        if self.record:
            Text(surface, "A new best score!", 218, 215, (158, 104, 44), align=0.5)

    def DrawGhosts(self, surface):
        crowd = (("plain", "bonnet", 40), ("child", "bow", 104), ("noble", "crown", 168),
                 ("hasty", "cap", 424), ("plain", "sailor", 488), ("polter", "none", 552))
        mood = "happy" if self.outcome == "won" else "upset"
        for i, (kind, hat, x) in enumerate(crowd):
            y = 34 + math.sin(self.time * 2 + i) * 4
            surface.blit(GhostFrame(kind, hat, mood, int(self.time * 5 + i) % 4), (x, y))
