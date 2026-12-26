"""Components for things bolted to the floor."""
from engine.ecs import Component
from game.hushpuppies.content.recipes import (DISHES, DishFor, BURN_DELAY, LID_SMELL, Item)


class StationComponent(Component):
    def __init__(self, kind, tile, body, ingredient=None):
        super().__init__()
        self.kind = kind            # crate, stove, counter, board, box, fan, hatch
        self.tile = tile
        self.body = body
        self.ingredient = ingredient
        self.item = None            # For counters and boards
        self.itemRenderer = None
        self.wobble = 0.0

        # Stove
        self.contents = []
        self.progress = 0.0         # Seconds cooked
        self.over = 0.0             # Seconds past done
        self.lid = False
        self.isBurnt = False
        self.isWaiting = False      # Good enough to eat, but an order needs more in it. Won't finish or burn.

        # Fan
        self.isOn = False
        self.runTime = 0.0          # Seconds until it cuts out

    @property
    def dish(self):
        return DishFor(self.contents) if self.contents else None

    def Total(self):
        """Seconds until done, or how far a half filled pan can get."""
        if self.dish:
            return DISHES[self.dish].cookTime
        return 4.0 + 3.0 * len(self.contents)

    def IsDone(self):
        return (self.dish is not None and self.progress >= self.Total() and not self.isBurnt and not self.isWaiting)

    def Smell(self):
        if not self.contents:
            return 0.0
        strength = 2.2 if self.isBurnt else (DISHES[self.dish].smell if self.dish else 0.6)
        return strength * (LID_SMELL if self.lid else 1.0)

    def BurnFraction(self):
        return min(1.0, self.over / BURN_DELAY)

    def Empty(self):
        self.contents = []
        self.progress = self.over = 0.0
        self.lid = self.isBurnt = self.isWaiting = False

    def TakeDish(self):
        item = Item(self.dish, isDish=True)
        self.Empty()
        return item


class DoorComponent(Component):
    def __init__(self, tile, isOpen, body, isVertical):
        super().__init__()
        self.tile = tile
        self.isOpen = isOpen
        self.body = body
        self.isVertical = isVertical    # In a wall that runs up and down
