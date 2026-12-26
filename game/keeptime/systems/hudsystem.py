import math

import pygame

from engine.components.ui.buttoncomponent import ButtonComponent
from engine.constants import ALIGN_CENTERLEFT, CURSOR_NONE
from engine.datatypes.sprites import Sprite
from engine.ecs import EntitySystem, Scene
from game.keeptime.constants import CELL, COLUMNS, GOLD, GRID_LEFT, GRID_TOP, INK, INK_SOFT, ORDER_GRID, ORDER_UI, PAPER, PAPER_DARK, \
    RED
from game.keeptime.datatypes.inkstack import InkStack
from game.keeptime.instruments import INSTRUMENTS
from game.keeptime.movements import MOVEMENTS
from game.keeptime.performance import COMPOSING, PLAYING
from game.keeptime.prefabs.uiprefabs import CreateButton, CreateLabel, CreatePicture, CreateTextButton, DrawPanel, GetFont
from game.keeptime.rests import RESTS
from game.keeptime.systems.accentsystem import FORTISSIMO_STEPS
from game.keeptime.systems.composesystem import ComposeSystem
from game.keeptime.systems.wavesystem import WaveSystem

CARD = (152, 86)
METER = (196, 24)


def DrawDrop(surface, x, y, color=INK, size=7):
    pygame.draw.circle(surface, color, (x, y + size // 3), size)
    pygame.draw.polygon(surface, color, [(x - size + 1, y), (x + size - 1, y), (x, y - size * 1.7)])


def DrawHeart(size, color):
    surface = pygame.Surface((size * 2, size * 2), pygame.SRCALPHA)
    for grow, tone in ((0, INK), (3, color)):
        r = size // 2 + 1 - grow // 2
        for x in (size // 2 + 2, size * 3 // 2 - 2):
            pygame.draw.circle(surface, tone, (x, size * 0.7), r)
        pygame.draw.polygon(surface, tone, [(1 + grow, size * 0.85), (size * 2 - 1 - grow, size * 0.85),
                                            (size, size * 1.85 - grow * 1.3)])
    return surface


def DrawModel(name, height):
    picture = InkStack(name).GetSprite()
    if picture.get_height() <= height:
        return picture
    scale = height / picture.get_height()
    return pygame.transform.smoothscale(picture, (int(picture.get_width() * scale), height))


class HudSystem(EntitySystem):
    def __init__(self):
        super().__init__([])
        self.removeOnHeadless = True
        self._cards = []
        self._previewWave = None
        self._time = 0.0

    def OnEnable(self, currentScene: Scene):
        self._scene = currentScene
        self._waves = currentScene.GetSystemByClass(WaveSystem)
        compose = currentScene.GetSystemByClass(ComposeSystem)
        stage = currentScene.stage
        movement = stage.movement

        title = "Da Capo" if stage.endless else f"{movement.numeral}. {movement.title}"
        CreateLabel(currentScene, title, 100, 34, 26, INK, ALIGN_CENTERLEFT, bold=True, italic=True)
        self._waveText = CreateLabel(currentScene, "", 400, 34, 20)
        self._hearts = [DrawHeart(11, (222, 70, 74)), DrawHeart(11, PAPER_DARK)]
        self._heartRenderers = [CreatePicture(currentScene, self._hearts[0], 516 + i * 24, 35) for i in range(stage.lives)]
        drop = pygame.Surface((30, 34), pygame.SRCALPHA)
        DrawDrop(drop, 15, 20, INK, 10)
        CreatePicture(currentScene, drop, 830, 32)
        self._inkText = CreateLabel(currentScene, "", 850, 35, 26, INK, ALIGN_CENTERLEFT, bold=True)
        self._comboText = CreateLabel(currentScene, "", 1010, 35, 17, RED, bold=True, italic=True)
        CreateTextButton(currentScene, 1160, 35, "II", self.Pause, 44, 36, size=17)

        for column in range(COLUMNS):  # Counting: 1 e & a 2 e & a
            text = str(column // 4 + 1) if column % 4 == 0 else "e&a"[column % 4 - 1]
            CreateLabel(currentScene, text, GRID_LEFT + (column + 0.5) * CELL, GRID_TOP - 12, 17 if column % 4 == 0 else 14,
                        INK if column % 4 == 0 else INK_SOFT, order=ORDER_GRID, bold=column % 4 == 0)

        for i, kind in enumerate(movement.instruments):
            faces = [Sprite(self.DrawCard(kind, i, state)) for state in ("normal", "chosen", "poor")]
            entity = CreateButton(currentScene, 16 + CARD[0] / 2 + i * (CARD[0] + 5), 673, self.DrawCard(kind, i, "normal"),
                                  lambda kind=kind: compose.ChooseTool(kind))
            self._cards.append((kind, entity.GetComponent(ButtonComponent), faces))

        self._meter = pygame.Surface(METER, pygame.SRCALPHA)
        CreatePicture(currentScene, self._meter, 912, 664)
        self._grooveText = CreateLabel(currentScene, "", 912, 639, 15, PAPER, italic=True)
        self._fortissimoText = CreateLabel(currentScene, "", 912, 690, 14, PAPER)
        self._preview = CreatePicture(currentScene, None, 1144, 651, ORDER_UI + 5)
        self._nextButton = CreateTextButton(currentScene, 1144, 697, "Start wave  [Enter]", self._waves.StartWave, 240, 36,
                                            size=18, fill=(252, 222, 142))
        self._nextLabel = self._nextButton.GetComponent(ButtonComponent).textRenderer
        self._hint = CreateLabel(currentScene, "", 640, 606, 17, INK, italic=True)

    def Pause(self):
        self._scene.pause.Open()

    def DrawCard(self, kind, index, state):
        info = INSTRUMENTS[kind]
        width, height = CARD
        fill = {"normal": PAPER, "chosen": (255, 246, 214), "poor": (196, 180, 160)}[state]
        card = DrawPanel(width, height, fill, INK if state != "chosen" else GOLD)
        model = DrawModel(kind + "1", 62)
        if state == "poor":
            model = pygame.transform.grayscale(model)
        card.blit(model, (28 - model.get_width() // 2, 12))
        ink = INK if state != "poor" else INK_SOFT
        card.blit(GetFont(17, True).render(info.name, True, ink), (55, 6))
        cost = GetFont(15, True).render(str(info.cost), True, ink if state != "poor" else RED)
        card.blit(cost, (width - cost.get_width() - 8, 29))
        DrawDrop(card, width - cost.get_width() - 18, 40, ink, 5)
        card.blit(GetFont(13).render(f"[{index + 1}]", True, INK_SOFT), (55, 29))
        for i, line in enumerate(info.blurb):
            text = GetFont(11).render(line, True, ink)
            card.blit(text, (width - 8 - text.get_width(), 52 + i * 13))
        return card

    def Update(self, currentScene: Scene):
        stage = currentScene.stage
        self._time += self.game.deltaTime
        total = "" if stage.endless else f" / {len(stage.movement.waves)}"
        self._waveText.SetText(f"Wave {stage.wave}{total}" if stage.wave else "Before the music")
        self._inkText.SetText(str(stage.ink))
        for i, renderer in enumerate(self._heartRenderers):
            renderer.sprite = self._hearts[0 if i < stage.lives else 1]
        self._comboText.SetText(f"Run x{stage.run}" if stage.run >= 3 else "")

        for kind, button, faces in self._cards:
            face = faces[1 if stage.tool == kind else 0 if stage.ink >= INSTRUMENTS[kind].cost else 2]
            button.spriteRenderer.sprite = face

        self.UpdateMeter(stage)
        self.UpdateNext(stage)
        self._hint.SetText(self.GetHint(stage))

    def UpdateMeter(self, stage):
        full = stage.groove >= 1
        amount = stage.fortissimo / FORTISSIMO_STEPS if stage.fortissimo else stage.groove
        pygame.draw.rect(self._meter, INK, (0, 0, *METER), border_radius=8)
        pygame.draw.rect(self._meter, (86, 66, 62), (3, 3, METER[0] - 6, METER[1] - 6), border_radius=6)
        glow = 0.5 + 0.5 * math.sin(self._time * 12)
        color = (255, int(190 + 50 * glow), int(80 + 100 * glow)) if full or stage.fortissimo else GOLD
        if amount > 0:
            pygame.draw.rect(self._meter, color, (3, 3, max(8, int((METER[0] - 6) * amount)), METER[1] - 6), border_radius=6)
        self._grooveText.SetText("Tap [Space] on your notes")
        self._fortissimoText.SetText("[F] for FORTISSIMO!" if full else "Two playheads!" if stage.fortissimo else "")
        self._fortissimoText.SetColor(GOLD if full else PAPER)

    def UpdateNext(self, stage):
        canStart = self._waves.CanStart()
        self._nextLabel.SetText("Start wave  [Enter]" if stage.phase == COMPOSING else
                                "Next wave early  [Enter]" if canStart else "The rests are coming!")
        self._nextLabel.SetColor(INK if canStart else INK_SOFT)
        if self._previewWave == stage.wave:
            return
        self._previewWave = stage.wave
        wave = self._waves.GetWave(stage.wave)
        self._preview.sprite = None
        if wave:
            surface = DrawPanel(240, 48)
            counts = {}
            for kind, count, *_ in wave:
                counts[kind] = counts.get(kind, 0) + count
            width = 240 // max(3, len(counts))
            x = (240 - width * len(counts)) // 2
            for kind, count in counts.items():
                model = DrawModel(kind, 40)
                surface.blit(model, (x + 6, 4))
                text = GetFont(16, True).render(f"x{count}", True, INK)
                surface.blit(text, (x + 8 + model.get_width(), 18))
                x += width
            self._preview.sprite = surface

    def GetHint(self, stage):
        for kind, button, _ in self._cards:
            if button.cursorState != CURSOR_NONE and stage.running:
                return {"harp": "High on the staff an instrument reaches further. Low on the staff it hits harder.",
                        "drum": "A drum wants to sit in a bend, where the path wraps around it.",
                        "bell": "Bells do little damage, but every beat a rest stands still is another beat to hit it.",
                        "horn": "A horn hits every rest on its own line, however far away.",
                        "fork": "Put a fork just right of your best notes, and it plays them all again from where it stands.",
                        }[kind]
        if stage.phase == COMPOSING:
            return self.GetComposingHint(stage)
        if stage.phase == PLAYING and stage.movementIndex == 0 and stage.wave == 1 and not stage.endless:
            return "Tap [Space] just as your notes play to accent them."
        return ""

    def GetComposingHint(self, stage):
        notes = len(self._scene.GetNotes())
        new = [kind for kind, *_ in self._waves.GetWave(stage.wave) or [] if kind not in self.SeenRests(stage)]
        if stage.movementIndex == 0 and not stage.endless and stage.wave == 0:
            if stage.tool:
                return "Now click the staff, beside the rubbed-out path the rests will take."
            if notes == 0:
                return "The rests are coming to end the music. Pick an instrument below to write it into the piece."
            if notes < 3:
                return "It only plays when the red playhead crosses it. Try putting others in different columns."
            return "That's your music, and your defence. Start the wave when you're ready."
        if new:
            return f"{RESTS[new[0]].name}: {RESTS[new[0]].blurb}"
        if stage.movementIndex == 0:
            return ["", "Click an instrument to make it louder, or to erase it. Erasing between waves costs nothing.",
                    "Chords: notes in the same column all hit harder.",
                    "Runs: each column in a row with a note in it adds to the damage, until there's a gap.",
                    "Fill the groove meter with accents, and a second playhead joins in."][min(4, stage.wave)]
        return ""

    def SeenRests(self, stage):
        """Kinds of rest that the player has already met."""
        seen = {"quarter"}
        if stage.endless:
            return set(RESTS)
        for movement in MOVEMENTS[:stage.movementIndex]:
            seen |= {spawn[0] for wave in movement.waves for spawn in wave}
        return seen | {spawn[0] for wave in stage.movement.waves[:stage.wave] for spawn in wave}
