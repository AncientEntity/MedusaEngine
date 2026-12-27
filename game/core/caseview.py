"""Where each letter's compartment is, in the order the player chose in the settings."""
from game.core.save import Save
from game.data.shop import LAYOUTS


def CaseCells(x, y, cellW, cellH, width):
    """Letter to the top left corner of its cell. Rows are centred within width."""
    cells = {}
    for row, letters in enumerate(LAYOUTS[Save.Get("layout")]):
        left = x + (width - len(letters) * cellW) // 2
        for column, letter in enumerate(letters):
            cells[letter] = (left + column * cellW, y + row * cellH)
    return cells
