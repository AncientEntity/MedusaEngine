"""Everything that can stand, roll or crawl on a course."""
from engine.components.rendering.spriterenderer import SpriteRenderer
from game import assets
from game.components.battlecomponents import BallComponent, BeetleComponent, CupComponent, StructureComponent
from game.course import Pin, CUP_REACH, CUP_SPEED, NEST_REACH, NEST_SPEED, NONE

# What is drawn above what. OverlaySystem fills in the gaps.
ORDER_COURSE, ORDER_GROUND, ORDER_NEST, ORDER_QUEEN, ORDER_TEE, ORDER_BEETLE, ORDER_ROCK, ORDER_PLANT, ORDER_DRIVER, ORDER_FLAG, ORDER_BALL, \
    ORDER_MOWER, ORDER_OVERLAY, ORDER_HUD, ORDER_PANEL, ORDER_BUTTON, ORDER_TEXT, ORDER_CURTAIN = range(0, 180, 10)

TEE_HEALTH, SPITTER_HEALTH, NEST_HEALTH = 7, 16, 100


def CreateBall(scene, roll, kind, commander):
    ball = BallComponent(roll, kind, commander)
    scene.CreateEntity("Ball", [roll.x, roll.y], [ball, SpriteRenderer(assets.Frames("balls", 9, 9)[0], ORDER_BALL)])
    return ball

def CreateBeetle(scene, team, x, y, heading=0.0):
    beetle = BeetleComponent(team, heading)
    sprite = assets.Frames("beetle_" + assets.TEAM_NAMES[team], 17, 17)[assets.Facing(heading)]
    scene.CreateEntity("Beetle", [x, y], [beetle, SpriteRenderer(sprite, ORDER_BEETLE)])
    return beetle

def CreateTee(scene, team, x, y):
    tee = StructureComponent("tee", team, TEE_HEALTH, 6)
    renderer = SpriteRenderer(assets.Image("tee_" + assets.TEAM_NAMES[team]), ORDER_TEE)
    renderer.offset = [1, -5]
    scene.CreateEntity("Tee", [x, y], [tee, renderer])
    return tee

def CreateSpitter(scene, team, x, y):
    plant = StructureComponent("spitter", team, SPITTER_HEALTH, 8)
    renderer = SpriteRenderer(assets.Frames("spitter_" + assets.TEAM_NAMES[team], 23, 27)[0], ORDER_PLANT)
    renderer.offset = [0, -8]
    scene.CreateEntity("Spitter", [x, y], [plant, renderer])
    return plant

def CreateNest(scene, team, x, y):
    nest = StructureComponent("nest", team, NEST_HEALTH, 18)
    nest.pin = Pin(x, y, NEST_REACH, NEST_SPEED, team, nest)
    scene.course.pins.append(nest.pin)
    scene.CreateEntity("Nest", [x, y], [nest, SpriteRenderer(assets.Image("nest_" + assets.TEAM_NAMES[team]), ORDER_NEST)])
    return nest

def CreateCup(scene, x, y):
    cup = CupComponent(Pin(x, y, CUP_REACH, CUP_SPEED, NONE))
    cup.pin.component = cup
    scene.course.pins.append(cup.pin)
    renderer = SpriteRenderer(assets.Frames("flag_none", 22, 32)[0], ORDER_FLAG)
    renderer.offset = [3, -13]
    scene.CreateEntity("Cup", [x, y], [cup, renderer])
    return cup

def CreateObstacle(scene, x, y, kind, seed):
    if kind == "rock":
        renderer = SpriteRenderer(assets.Frames("boulders", 28, 26)[seed % 3], ORDER_ROCK)
    else:
        renderer = SpriteRenderer(assets.Frames("mushroom", 26, 26)[0], ORDER_ROCK)
    renderer.offset = [0, -2]
    scene.CreateEntity(kind.capitalize(), [x, y], [renderer])
    return renderer
