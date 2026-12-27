from engine.components.rendering.spriterenderer import SpriteRenderer
from game.noisecomplaint import assets
from game.noisecomplaint.components.fighter import FighterComponent, OpponentComponent, PlayerComponent
from game.noisecomplaint.components.match import MatchComponent
from game.noisecomplaint.opponents import OPPONENTS, LearnedRiffs
from game.noisecomplaint.save import save, session
from game.noisecomplaint.scenes.basescene import BaseScene
from game.noisecomplaint.systems.combatsystem import CombatSystem
from game.noisecomplaint.systems.fightersystem import FLOOR, FighterSystem
from game.noisecomplaint.systems.hudsystem import HudSystem
from game.noisecomplaint.systems.matchsystem import MatchSystem, START_X
from game.noisecomplaint.systems.opponentsystem import OpponentSystem
from game.noisecomplaint.systems.pausesystem import PauseSystem
from game.noisecomplaint.systems.playersystem import PlayerSystem


class FightScene(BaseScene):
    def __init__(self, opponent=None, extra=()):
        self.opponent = opponent or OPPONENTS[session.opponent]
        super().__init__(f"Fight: {self.opponent.name}", self.opponent.track,
                         [PauseSystem(), MatchSystem(), PlayerSystem(), OpponentSystem(), *extra, CombatSystem(), FighterSystem(), HudSystem()],
                         restart=True)

    def Build(self):
        self.Backdrop(self.opponent.room)
        # Every neighbour already beaten has taught you something, and the final fight wants all of it.
        self.match = MatchComponent(self.opponent, LearnedRiffs(max(save["beaten"], session.opponent - 1)))
        self.hands = PlayerComponent()
        self.foe = OpponentComponent(self.opponent)
        self.enemy = FighterComponent(assets.Fighter(self.opponent.key), self.opponent.hp, -1)
        self.player = FighterComponent(assets.Fighter("nod"), 100, 1)
        for fighter, brain, name, side in ((self.enemy, self.foe, self.opponent.name, 1), (self.player, self.hands, "Wilma Nodd", -1)):
            sprite = fighter.sprites.Get("idle0", fighter.facing)
            self.CreateEntity(name, [START_X * side, FLOOR], [fighter, brain, SpriteRenderer(sprite, 10 if side > 0 else 20)])
        self.CreateEntity("Match", [0, 0], [self.match])
