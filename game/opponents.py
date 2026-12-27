"""Everybody you will be hitting tonight, and the rhythms you will be hitting them with.

Phrases are strings with one character per eighth note, one string per bar:
  H high swing (duck)    L low swing (hop)    G grab (hit them first)    h / l the same as H / L, but thrown across the room
  o opening: they are catching their breath   . nothing
"""


class Riff:
    def __init__(self, key, name, pattern, damage, note, breaksGuard=False, heal=0):
        self.key, self.name, self.damage, self.note = key, name, damage, note
        self.breaksGuard, self.heal = breaksGuard, heal
        self.pattern = pattern                              # "P.P.K": what to press on which eighth
        self.steps = [(i, c) for i, c in enumerate(pattern) if c != "."]
        self.length = len(pattern)


RIFFS = {r.key: r for r in (
    Riff("doorbell", "DOORBELL", "P.P.K", 11, "DING. DONG. BANG."),
    Riff("stomp", "OOM-PAH-PAH", "K.PPK", 15, "HARD, FAST AND 84 YEARS OLD."),
    Riff("drop", "THE DROP", "P..P..K", 14, "SMASHES THROUGH ANY GUARD.", breaksGuard=True),
    Riff("demolition", "DEMOLITION", "PPPPK.K", 26, "HUGE DAMAGE. NO PLANNING PERMISSION."),
    Riff("lullaby", "LULLABY", "K.P.P.K", 12, "SOOTHES YOU. HEALS 10.", heal=10),
)}


class Opponent:
    def __init__(self, key, name, flat, room, track, **kw):
        self.key, self.name, self.flat, self.room, self.track = key, name, flat, room, track
        self.hp = kw.get("hp", 110)
        self.damage = kw.get("damage", 8)
        self.reach = kw.get("reach", 74)
        self.guard = kw.get("guard", ((1, 0, 0), (1, 1, 0)))    # Per round: weights for no guard, high guard, low guard
        self.phrases = kw.get("phrases", ())                    # Per round
        self.reward = kw.get("reward")
        self.color = kw.get("color", (240, 200, 110))
        self.blurb = kw.get("blurb", "")
        self.noise = kw.get("noise", "")
        self.intro = kw.get("intro", ())
        self.defeat = kw.get("defeat", "")
        self.victory = kw.get("victory", "")
        self.roundNames = kw.get("roundNames", ("ROUND 1", "ROUND 2", "FINAL ROUND"))


O4, O3 = "oooooooo", "oooooo"

OPPONENTS = [
    Opponent("pillow", "PILLOW", "1A", "bedroom", "practice", hp=9999, damage=0, color=(190, 206, 240)),
    Opponent(
        "gertrude", "GERTRUDE", "2B", "gertrude", "polka", hp=112, damage=8, color=(232, 150, 200), reward="stomp",
        guard=((3, 1, 0), (1, 1, 1)),
        blurb="84. HARD OF HEARING. SOFT ON POLKA.", noise="POLKA, 112 BPM",
        phrases=(
            [["H...H...", O4], ["H...L...", O4], ["L...L...", O4], ["H...H...", "L...L...", O4]],
            [["H...L...", "H.H.L...", O4], ["L...H.H.", O4], ["H..H..L.", O4], ["....G...", O4]],
        ),
        intro=(("nod", "IT'S 3 AM, GERTRUDE. THE POLKA. PLEASE."), ("gertrude", "THE WHAT, DEAR? THE PARKA?"),
               ("nod", "TURN IT DOWN!"), ("gertrude", "OH, YOU WANT TO *DANCE*!")),
        defeat="YOU'VE A LOVELY SENSE OF RHYTHM, DEAR. TAKE MY OOM-PAH-PAH.",
        victory="AND ONE AND TWO, AND BACK TO BED WITH YOU."),
    Opponent(
        "kevin", "DJ KEVIN", "3C", "kevin", "techno", hp=132, damage=9, color=(88, 240, 180), reward="drop",
        guard=((2, 1, 1), (1, 2, 2)),
        blurb="THROWS RECORDS. LIVES FOR THE OFF-BEAT.", noise="TECHNO, 126 BPM",
        phrases=(
            [["h...h...", "l...l...", O4], ["..h...h.", O4], ["..l...l.", O4], ["H...h.h.", O4]],
            [["h..h..l.", O4], ["..h...l.", "..h.h.l.", O4], ["....G...", "l..l..h.", O4], ["H...L.h.", O4]],
        ),
        intro=(("nod", "KEVIN. I CAN FEEL MY FILLINGS."), ("kevin", "THAT'S THE SUB, BRO. WAIT FOR THE DROP."),
               ("nod", "I'VE BEEN WAITING SINCE TUESDAY."), ("kevin", "THEN CATCH THIS ONE!")),
        defeat="...THAT WAS THE CLEANEST DROP I EVER HEARD. IT'S YOURS.",
        victory="UNSUBSCRIBED! NEXT TRACK!"),
    Opponent(
        "bill", "BILL", "4A", "bill", "diy", hp=158, damage=13, color=(252, 200, 56), reward="demolition", reach=82,
        guard=((2, 1, 1), (1, 1, 1)),
        blurb="IT'S ONLY A SHELF. IT HAS BEEN SIX WEEKS.", noise="DRILLING, 104 BPM",
        phrases=(
            [["H.......", "L.......", O4], ["....G...", O4], ["HHH.....", O4], ["HHH.L...", O4]],
            [["HHH.HHH.", "L.......", O4], ["H...G...", O4], ["L..L..G.", O4], ["HHHHHH..", "L...G...", O4]],
        ),
        intro=(("nod", "BILL. WHY ARE YOU DRILLING."), ("bill", "SHELF."), ("nod", "IT'S HALF PAST FOUR."),
               ("bill", "WALL'S STILL SOFT AT HALF PAST FOUR. SO ARE YOU.")),
        defeat="FAIR PLAY. SOLID CONSTRUCTION, THAT. YOU'LL WANT MY DEMOLITION.",
        victory="MEASURE TWICE, HIT ONCE."),
    Opponent(
        "vibrato", "MME VIBRATO", "5D", "vibrato", "waltz", hp=156, damage=11, color=(250, 120, 140), reward="lullaby",
        guard=((2, 1, 1), (1, 2, 2)),
        blurb="COUNTS IN THREES. BREAKS WINDOWS.", noise="OPERA, 138 BPM, IN 3/4",
        phrases=(
            [["H.....", "H.....", O3, O3], ["..h.h.", "..h.h.", O3, O3], ["H.h.h.", O3, O3], ["L.....", "..h.h.", O3, O3]],
            [["h.h.h.", "l.....", O3, O3], ["l..l..", "h..h..", O3, O3], ["..G...", "H.h.h.", O3, O3], ["H..L..", "H.H.L.", O3, O3]],
        ),
        intro=(("nod", "MADAME, IT'S FIVE IN THE MORNING."), ("vibrato", "ART DOES NOT OWN A WATCH."),
               ("nod", "I OWN A WATCH."), ("vibrato", "THEN COUNT, LITTLE MOTH! ONE-TWO-THREE! ONE-TWO-THREE!")),
        defeat="BRAVA... SUCH PHRASING! I GIVE YOU MY LULLABY. IT IS, SADLY, QUIET.",
        victory="ENCORE! ENCORE! OH, SHE IS ASLEEP. RUDE."),
    Opponent(
        "clock", "YOUR ALARM CLOCK", "1A", "bedroom", "alarm", hp=178, damage=12, color=(255, 110, 100),
        guard=((1, 1, 1), (1, 2, 2)),
        blurb="SILENCE AT LAST. AND THEN, 7:00.", noise="BEEPING, 144 BPM",
        phrases=(
            [["H...L...", "H.H.L...", O4], ["h.h.h.h.", "l...G...", O4], ["..h...l.", "....G...", O4], ["HHHH....", "L...L...", O4]],
            [["HHHHH.L.", "..h.l...", O4], ["L..H..L.", "h...G...", O4], ["H.L.H.L.", "H.L.G...", O4], ["h..h..l.", "l..l..h.", O4]],
        ),
        roundNames=("7:00 AM", "SNOOZE: 7:05 AM", "SNOOZE: 7:10 AM"),
        intro=(("nod", "SILENCE. FINALLY. JUST ME AND MY BED..."), ("clock", "BIP BIP BIP BIP."),
               ("nod", "NO."), ("clock", "BIP BIP BIP BIP."), ("nod", "I KNOW EVERY SONG IN THIS BUILDING NOW. COME HERE.")),
        defeat="BIP... BIP... B..",
        victory="BIP BIP BIP BIP. RISE AND SHINE."),
]
FINAL = len(OPPONENTS) - 1


def LearnedRiffs(beaten):
    """Riffs known after beating that many neighbours."""
    keys = ["doorbell"] + [o.reward for o in OPPONENTS[1:beaten + 1] if o.reward]
    return [RIFFS[k] for k in keys]
