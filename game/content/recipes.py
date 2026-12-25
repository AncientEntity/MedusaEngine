"""Ingredients and dishes.

An ingredient is written as its name, or name + "*" once chopped. A recipe is the sorted set of those.
"""


class Ingredient:
    def __init__(self, label, chops=False):
        self.label = label
        self.chops = chops  # Must be chopped before it can go in a pan.


class Dish:
    def __init__(self, label, ingredients, cookTime, smell, nap, points):
        self.label = label
        self.ingredients = tuple(sorted(ingredients))
        self.cookTime = cookTime    # Seconds with the lid off.
        self.smell = smell          # How strongly it smells while cooking. 1 is a sardine.
        self.nap = nap              # Seconds a dog sleeps after eating it.
        self.points = points


INGREDIENTS = {
    "fish": Ingredient("Fish"),
    "corn": Ingredient("Cornmeal"),
    "tomato": Ingredient("Tomato", chops=True),
    "garlic": Ingredient("Garlic", chops=True),
    "cheese": Ingredient("Cheese"),
    "steak": Ingredient("Steak"),
    "shroom": Ingredient("Mushroom", chops=True),
}

DISHES = {
    "hushpuppy": Dish("Hush Puppies", ["corn"], 5, 1.0, 32, 60),
    "sardine": Dish("Grilled Fish", ["fish"], 8, 1.0, 16, 100),
    "soup": Dish("Tomato Soup", ["tomato*", "tomato*"], 9, 0.7, 14, 160),
    "melt": Dish("Tuna Melt", ["fish", "cheese"], 11, 1.2, 18, 170),
    "fondue": Dish("Stinky Fondue", ["cheese", "garlic*"], 11, 2.0, 18, 220),
    "steak": Dish("Shroom Steak", ["steak", "shroom*"], 13, 1.5, 22, 230),
    "stew": Dish("Harbour Stew", ["fish", "tomato*", "garlic*"], 15, 1.5, 20, 300),
    "feast": Dish("Midnight Feast", ["steak", "cheese", "shroom*"], 17, 1.8, 26, 360),
}

BURN_DELAY = 11.0       # Seconds a finished dish sits on the heat before it burns.
LID_SPEED = 0.5
LID_SMELL = 0.18
CARRY_SMELL = 0.3       # Smell of a dish off the heat, as a fraction of its cooking smell.


def _Contains(outer, inner):
    outer = list(outer)
    for name in inner:
        if name not in outer:
            return False
        outer.remove(name)
    return True


def DishFor(contents):
    """The dish made by exactly these ingredients, or None."""
    key = tuple(sorted(contents))
    for name, dish in DISHES.items():
        if dish.ingredients == key:
            return name
    return None


def CanAdd(contents, ingredient):
    wanted = list(contents) + [ingredient]
    return any(_Contains(dish.ingredients, wanted) for dish in DISHES.values())


class Item:
    """Something a paw can hold: an ingredient, or a finished dish."""
    def __init__(self, name, isDish=False, chopped=False):
        self.name = name
        self.isDish = isDish
        self.chopped = chopped

    @property
    def key(self):
        return self.name + ("*" if self.chopped else "")

    @property
    def label(self):
        if self.isDish:
            return DISHES[self.name].label
        return ("Chopped " if self.chopped else "") + INGREDIENTS[self.name].label

    @property
    def sprite(self):
        return SpriteName(self.key, self.isDish)

    @property
    def smell(self):
        return DISHES[self.name].smell * CARRY_SMELL if self.isDish else 0

    def NeedsChop(self):
        return not self.isDish and INGREDIENTS[self.name].chops and not self.chopped


def SpriteName(key, isDish=False):
    if isDish:
        return "dish_" + key
    return "food_" + key.replace("*", "_cut")
