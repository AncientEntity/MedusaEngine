"""Relics and heroes. Relic effects live where they apply: search for run.Has("name")."""

# id: (name, description, rare)
RELICS = {
    "whetstone": ("Whetstone", "+1 damage on every hit.", False),
    "overload": ("Overload", "Hold up to 6 charge, not 3. Bumpers give 2.", True),
    "thunder": ("Thunder Rune", "Bumpers zap the nearest monster for 1.", False),
    "ember": ("Ember Oil", "Hits set monsters alight: 1 damage a turn, twice.", True),
    "hourglass": ("Hourglass", "Every 4th flip takes no turn.", False),
    "twin": ("Twin Soul", "Launch with a second ball. Only the last drain hurts.", True),
    "gargoyle": ("Gargoyle Pact", "Outlane gargoyles wake again every 5 turns.", False),
    "fang": ("Vampire Fang", "Heal a heart every 10 kills.", False),
    "iron": ("Iron Heart", "+1 max heart. Heal 2.", False),
    "longarm": ("Longswords", "Longer flippers. The drain is narrower.", False),
    "lucky": ("Lucky Coin", "Monsters drop 50% more gold.", False),
    "dagger": ("Backstabber", "+2 damage when you hit from above.", False),
    "keg": ("Powder Keg", "Two more kegs in every room. Bigger blasts.", False),
    "breath": ("Monk's Breath", "Time slows as the ball falls to the flippers.", False),
    "phoenix": ("Phoenix Quill", "Cheat death once, with 3 hearts.", True),
    "net": ("Spider Net", "The first drain in each room is free.", False),
    "berserk": ("Berserker", "Each kill adds +1 damage until you touch a flipper.", False),
    "moat": ("Spiked Moat", "The first 2 monsters to break through each room die.", False),
    "frost": ("Frost Orb", "Monsters you hit miss their next turn.", True),
    "boots": ("Lead Boots", "+2 nudges per room. Nudges add 1 charge.", False),
}

# id: name, title, hearts, damage, radius, starting relic, description, how to unlock
HEROES = {
    "knight": dict(name="Sir Rolland", hearts=6, power=1, radius=5, relic=None,
                   text="A brave knight, now rather round.", unlock=""),
    "golem": dict(name="Cobble", hearts=5, power=2, radius=6, relic=None,
                  text="Big and heavy. Hits for 2, but has fewer hearts.", unlock="Beat the Gaoler"),
    "imp": dict(name="Pip & Pop", hearts=4, power=1, radius=5, relic="twin",
                text="Twins: two balls at every launch, but few hearts.", unlock="Beat the Brood Mother"),
    "witch": dict(name="Hexa", hearts=5, power=1, radius=5, relic="thunder",
                  text="Her bumpers throw lightning. Fewer hearts.", unlock="Beat the Pinball Wizard"),
}

CURSES = ["No curse", "Bigger waves", "Bosses are tougher", "One heart fewer", "Monsters +1 health", "All prices double"]
