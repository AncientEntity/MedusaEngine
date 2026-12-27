"""The queue: who comes in, how long they wait and how they go."""
import math
import random

from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.ecs import EntitySystem
from game.components.guest import *
from game.core.ghostart import GhostFrame
from game.core.gfx import *
from game.core.save import Save
from game.core.sound import Play
from game.data.guests import GUESTS, NELL, NELL_LINE

KIND_PATIENCE = {"hasty": 0.62, "noble": 1.25, "child": 1.15}


class GuestSystem(EntitySystem):
    def __init__(self):
        super().__init__([GuestComponent])
        self.removeOnHeadless = True
        self.untilNext = 0.3
        self.nellCame = False
        self.closing = 0

    def HandleTime(self, letters):
        """How long this player needs for one guest."""
        read = min(12, max(3.5, Save.Get("secondsToRead")))
        return read + letters * min(2, max(0.15, Save.Get("secondsPerLetter")))

    def Update(self, currentScene):
        if currentScene.paused:
            return
        dt = self.game.deltaTime
        for guest in currentScene.components[GuestComponent][:]:
            self.UpdateGuest(currentScene, guest, dt)
        if currentScene.open:
            self.UpdateQueue(currentScene, dt)

    # -------- Arrivals

    def UpdateQueue(self, scene, dt):
        empty = [i for i, guest in enumerate(scene.seats) if guest is None]
        nobody = len(empty) == len(scene.seats)
        self.untilNext -= dt * (3 if nobody else 1)
        if scene.queue:
            # The first two of the first night come one at a time.
            alone = scene.run.night == 1 and scene.run.servedTonight + scene.run.missedTonight < 2
            if empty and self.untilNext <= 0 and (nobody or not alone):
                self.Invite(scene, empty)
        elif nobody:
            if scene.run.HasNell() and not self.nellCame:
                if self.untilNext <= -1:
                    self.nellCame = True
                    self.InviteNell(scene)
            else:
                self.closing += dt
                if self.closing > 1.2:
                    scene.CloseShop()

    def Invite(self, scene, empty):
        taken = {word[0] for guest in scene.seats if guest for word in guest.words}
        chosen = next((g for g in scene.queue if not taken & {w[0] for w in (g.true,) + g.others}), None)
        words = None
        if chosen:
            words = [chosen.true, *chosen.others]
        else:   # Everybody clashes with a letter already on the counter, so somebody comes with fewer choices.
            chosen = next((g for g in scene.queue if g.true[0] not in taken), None)
            if not chosen:
                return
            words = [chosen.true] + [w for w in chosen.others if w[0] not in taken]
        scene.queue.remove(chosen)
        random.shuffle(words)
        info = scene.run.NightInfo()
        handle = self.HandleTime(len(chosen.true))
        patience = None
        if scene.patienceScale is not None:
            patience = (5 + handle * (1.0 + 0.85 * len(scene.seats))) * info.pace * scene.patienceScale * KIND_PATIENCE.get(chosen.kind, 1)
            patience *= 1.3 if scene.run.Has("lamp") else 1
        guest = self.Spawn(scene, chosen, empty[0], words, patience)
        if info.smudged:
            for word in words:
                if len(word) > 3:
                    guest.smudges[word] = random.randrange(1, len(word))
        self.untilNext = handle * info.pace * (0.95 if len(scene.seats) == 2 else 0.72)

    def InviteNell(self, scene):
        letters = sum(len(word) for word in NELL_LINE)
        patience = None
        if scene.patienceScale is not None:
            patience = (30 + letters * Save.Get("secondsPerLetter") * 2.2) * scene.patienceScale
        self.Spawn(scene, NELL, 1, [NELL_LINE[0]], patience)

    def Spawn(self, scene, data, seat, words, patience):
        x, y = scene.SeatX(seat) + 26, 79
        guest = GuestComponent(data, seat, words, patience, [x - W / 2, y - H / 2])
        renderer = SpriteRenderer(None, 20, screenSpace=True)
        scene.CreateEntity(data.name, [guest.home[0], guest.home[1] - 40], [renderer, guest])
        renderer.sprite = GhostFrame(data.kind, data.hat, "calm", 0)
        scene.seats[seat] = guest
        scene.run.version += 1
        Play("arrive")
        return guest

    # -------- Waiting and leaving

    def UpdateGuest(self, scene, guest, dt):
        guest.time += dt
        entity = guest.parentEntity
        renderer = entity.GetComponent(SpriteRenderer)
        x, y = guest.home
        bob = math.sin(guest.time * 2.4 + guest.seat * 2) * 2
        alpha = 255
        if guest.state == ARRIVING:
            t = min(1, guest.time / 0.6)
            y -= 40 * (1 - t) ** 2
            alpha = int(255 * t)
            if t >= 1:
                guest.state = WAITING
        elif guest.state == WAITING:
            self.Wait(scene, guest, dt)
            fraction = guest.Fraction()
            guest.mood = "upset" if fraction < 0.3 else "calm"
            if fraction < 0.3:
                x += math.sin(guest.time * 40) * (0.3 - fraction) * 5
            if guest.guest.kind == "polter":
                x += math.sin(guest.time * 24) * (1.5 if guest.knock < 0.7 else 0.3)
        elif guest.state == SERVED:
            t = guest.time / 1.5
            y -= max(0, t - 0.2) ** 2 * 190
            x += math.sin(guest.time * 5) * 4
            alpha = int(255 * min(1, max(0, (1 - t) * 2)))
            if random.random() < dt * 30:
                scene.effects.Burst(x + W / 2, y + H / 2 + 20, GHOST, 1, 14, 20, 0.8, 10)
            self.CheckGone(scene, guest, t)
        elif guest.state == LEAVING:
            t = guest.time / 0.9
            x += (scene.seats and (1 if guest.seat else -1)) * t * t * 60
            alpha = int(255 * max(0, 1 - t))
            self.CheckGone(scene, guest, t)
        speed = 9 if guest.mood == "upset" else 5
        frame = GhostFrame(guest.guest.kind, guest.guest.hat, guest.mood, int(guest.time * speed) % 4)
        if alpha < 255:
            frame = frame.copy()
            frame.set_alpha(alpha)
        renderer.sprite = frame
        entity.position = [round(x), round(y + bob)]

    def Wait(self, scene, guest, dt):
        if not scene.open:
            return
        working = scene.typing.job and scene.typing.job.guest is guest
        frozen = guest.patience is None or (working and scene.run.Has("tea")) or \
            (scene.run.night == 1 and scene.run.servedTonight == 0)     # Nobody is hurried through the lesson
        if not frozen:
            guest.patience -= dt
            if guest.Fraction() < 0.3 and not guest.warned:
                guest.warned = True
                Play("hurry")
            if guest.patience <= 0:
                self.RunOut(scene, guest)
                return
        if guest.guest.kind == "polter" and not working:
            guest.knock -= dt
            if guest.knock <= 0:
                guest.knock = 5.5
                scene.KnockSort(guest)

    def RunOut(self, scene, guest):
        if guest.guest.kind == "nell":      # She can wait. The candles can't.
            guest.patience = guest.maxPatience
            guest.warned = False
            scene.LoseCandle("A candle burned down.")
            return
        if scene.typing.job and scene.typing.job.guest is guest:
            scene.typing.Cancel()
        scene.run.missed += 1
        scene.run.missedTonight += 1
        scene.run.streak = 0
        guest.state = LEAVING
        guest.mood = "upset"
        guest.time = 0
        Play("angry")
        x = scene.SeatX(guest.seat)
        scene.effects.Float("GONE!", x + 100, 150, (255, 130, 110), "big")
        scene.LoseCandle(f"{guest.guest.name} gave up waiting.")

    def CheckGone(self, scene, guest, t):
        if t >= 1:
            scene.seats[guest.seat] = None
            scene.run.version += 1
            scene.DeleteEntity(guest.parentEntity)
