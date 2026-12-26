import pygame

from engine.input import Input

ALTERNATES = {
    "left": (pygame.K_LEFT,), "right": (pygame.K_RIGHT,), "up": (pygame.K_UP,), "down": (pygame.K_DOWN,),
    "jump": (pygame.K_z,), "act": (pygame.K_e, pygame.K_j), "swap": (pygame.K_q, pygame.K_TAB), "rest": (pygame.K_k,),
}


def Held(action):
    return Input.ActionPressed(action) or any(Input.KeyPressed(key) for key in ALTERNATES[action])


def Pressed(action):
    return Input.ActionDown(action) or any(Input.KeyDown(key) for key in ALTERNATES[action])


class Intent:
    """What the farmer has been told to do this frame."""
    def __init__(self):
        self.move = 0
        self.jumpPressed = self.jumpHeld = False
        self.down = self.act = self.swap = self.rest = False


class PlayerControls:
    def __init__(self):
        self._lastDirection = 0

    @property
    def hurry(self):
        return Held("jump") or Held("rest") or Held("act")

    def Read(self):
        intent = Intent()
        left, right = Held("left"), Held("right")
        if Pressed("left"):
            self._lastDirection = -1
        if Pressed("right"):
            self._lastDirection = 1
        # With both held, the newest wins, so turning around never needs a clean release.
        intent.move = self._lastDirection if left and right else right - left
        intent.jumpPressed = Pressed("jump") or Pressed("up")
        intent.jumpHeld = Held("jump") or Held("up")
        intent.down = Held("down")
        intent.act = Pressed("act")
        intent.swap = Pressed("swap")
        intent.rest = Pressed("rest")
        return intent


class DemoControls:
    """Plays back a recording, given as one list per life of (frames, move, jump, action) runs."""
    def __init__(self, lives):
        self.lives = lives
        self.life = 0
        self.frame = 0
        self._wasJumping = False
        self._expanded = []
        for life in lives:
            frames = []
            for count, move, jump, action in life:
                frames += [(move, jump, "")] * count
                if action:
                    frames.append((move, jump, action))
            self._expanded.append(frames)

    def NewLife(self, day):
        self.life = (day - 1) % len(self._expanded)
        self.frame = 0
        self._wasJumping = False

    def Read(self):
        intent = Intent()
        frames = self._expanded[self.life]
        if self.frame < len(frames):
            move, jump, action = frames[self.frame]
            intent.move, intent.jumpHeld = move, bool(jump)
            intent.jumpPressed = bool(jump) and not self._wasJumping
            intent.act, intent.rest = action == "act", action == "rest"
            self._wasJumping = bool(jump)
        self.frame += 1
        return intent
