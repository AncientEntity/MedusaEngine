from engine.ecs import Component

ARRIVING, WAITING, SERVED, LEAVING = "arriving", "waiting", "served", "leaving"


class GuestComponent(Component):
    """Somebody at the counter."""
    def __init__(self, guest, seat, words, patience, home):
        super().__init__()
        self.guest = guest
        self.seat = seat
        self.words = words          # In the order shown on the card
        self.smudges = {}           # Word to the position of its blotted letter
        self.patience = patience    # Seconds left, or None if they never leave
        self.maxPatience = patience
        self.home = home
        self.state = ARRIVING
        self.time = 0
        self.mood = "calm"
        self.knock = 4.0            # Until a poltergeist throws something
        self.lineIndex = 0          # Nell only: which word of the last line is next
        self.warned = False

    def Fraction(self):
        return 1 if self.patience is None else max(0, self.patience / self.maxPatience)
