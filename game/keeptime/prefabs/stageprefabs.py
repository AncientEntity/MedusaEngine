"""The things that stand on the page."""
import random

from engine.components.rendering.spriterenderer import SpriteRenderer
from game.keeptime.components.notecomponent import NoteComponent
from game.keeptime.components.restcomponent import RestComponent
from game.keeptime.components.stackcomponent import StackComponent
from game.keeptime.constants import CellCentre, FromTopLeft, ORDER_STACKS
from game.keeptime.datatypes.inkstack import InkStack


def CreateStack(scene, name, model, position, angle=0.0, sway=0.0, spin=0.0, extra=()):
    renderer = SpriteRenderer(InkStack(model), ORDER_STACKS)
    renderer.offset = [0, renderer.sprite.lift]
    stack = StackComponent(renderer, angle, sway, spin)
    stack.phase = random.uniform(0, 1)
    return scene.CreateEntity(name, position, [renderer, stack, *extra])


def CreateNote(scene, kind, column, row, level=1):
    note = NoteComponent(kind, column, row, level)
    CreateStack(scene, "Note", f"{kind}{level}", CellCentre(column, row), sway=14, extra=[note])
    return note


def CreateRest(scene, kind, path, healthScale=1.0):
    rest = RestComponent(kind, path, healthScale)
    entity = CreateStack(scene, "Rest", kind, CellCentre(*path[0]), sway=6 if kind == "whole" else 24, extra=[rest])
    if rest.info.offbeat:
        rest.shieldEntity = CreateStack(scene, "Shield", "shield", entity.position, spin=90)
    return rest


def CreateProp(scene, model, x, y, angle=0.0, sway=0.0, spin=0.0):
    return CreateStack(scene, "Prop", model, FromTopLeft(x, y), angle, sway, spin)
