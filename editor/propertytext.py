# Turns property values into text for the inspector, and typed text back into encoded values for the scene file.
import ast

import pygame

from editor.catalog import KIND_ANY, KIND_NUMBER, KIND_RECT, KIND_TEXT, KIND_VECTOR
from engine.datatypes.scenefile import EncodeValue
from engine.datatypes.sprites import Sprite


def _FormatNumber(value):
    return f"{value:.3f}".rstrip("0").rstrip(".") if isinstance(value, float) and abs(value) >= 0.01 else str(value)

# value is either encoded (a dict for sprites and tuples), or taken from a component.
def ToText(value):
    if isinstance(value, dict):
        if "$sprite" in value:
            return ShortenReference(value["$sprite"])
        if "$animation" in value:
            return ShortenReference(value["$animation"][0]) + f" x{len(value['$animation'])}"
        return ToText(next(iter(value.values()), None))
    if isinstance(value, Sprite):
        return "(default)"
    if isinstance(value, (list, tuple, pygame.Rect, pygame.FRect)):
        return ", ".join(ToText(item) for item in value)
    if isinstance(value, bool) or value is None or isinstance(value, str):
        return str(value)
    if isinstance(value, (int, float)):
        return _FormatNumber(value)
    return type(value).__name__

# "game.assets:sheet[name]" is shown as "name", "game/art/crate.png" as "crate.png", and "game/prefabs/player.prefab" as "player"
def ShortenReference(reference):
    if reference.endswith("]"):
        return reference[:-1].split("[", 1)[1]
    return reference.split("/")[-1].split(":")[-1].removesuffix(".scene").removesuffix(".prefab")

# Raises ValueError if the text isn't valid for the property.
def FromText(text, kind, default):
    if kind == KIND_TEXT:
        return text
    try:
        if kind == KIND_NUMBER:
            value = ast.literal_eval(text.strip())
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError
            return value
        if kind in (KIND_VECTOR, KIND_RECT):
            value = ast.literal_eval(f"[{text}]")
            if any(isinstance(item, bool) or not isinstance(item, (int, float)) for item in value):
                raise ValueError
            if kind == KIND_RECT:
                if len(value) != 4:
                    raise ValueError
                return {"$rect": value}
            return EncodeValue(type(default)(value))
    except (ValueError, SyntaxError, TypeError):
        expected = {KIND_NUMBER: "a number", KIND_VECTOR: "numbers separated by commas", KIND_RECT: "x, y, width, height"}[kind]
        raise ValueError(f"\"{text}\" should be {expected}")
    if kind == KIND_ANY: # Anything that isn't a Python value is text.
        try:
            return EncodeValue(ast.literal_eval(text.strip()))
        except (ValueError, SyntaxError, TypeError):
            return text
    raise ValueError(f"Can't type a value for this ({kind})")
