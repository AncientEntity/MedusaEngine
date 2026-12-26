import pygame

import engine.tools.platform
from engine.components.physicscomponent import PhysicsComponent
from engine.datatypes.assetmanager import assets
from engine.datatypes.timedevents import TimedEvent
from engine.ecs import EntitySystem, Scene, Component
from engine.engine import Input
from engine.systems.renderer import SpriteRenderer, RenderingSystem
from engine.tools.web import SetLocalStorage, GetLocalStorage
from game.components.npccomponent import NPCComponent
from game.components.playercomponent import PlayerComponent

WASD_CONTROLS = {'up' : pygame.K_w, 'down' : pygame.K_s, 'left' : pygame.K_a, 'right' : pygame.K_d}
ARROW_CONTROLS = {'up' : pygame.K_UP, 'down' : pygame.K_DOWN, 'left' : pygame.K_LEFT, 'right' : pygame.K_RIGHT}

class PlayerSystem(EntitySystem):
    def __init__(self):
        super().__init__([PlayerComponent])
        self.tintTest = -1
    def OnNewComponent(self,component : Component):
        if isinstance(component, PlayerComponent):
            component.parentEntity.GetComponent(PhysicsComponent).onTriggerStart.append(self.OnPlayerTrigger)
            if engine.tools.platform.IsPlatformWeb():
                r = GetLocalStorage("me_tts_tint", False, "listint")
                if r:
                    component.idleAnim.SetTint(r)
                    component.runAnim.SetTint(r)

    # Players destroy the enemies they touch.
    def OnPlayerTrigger(self, player : PhysicsComponent, other : PhysicsComponent):
        if other.parentEntity.GetComponent(NPCComponent):
            self.game.GetCurrentScene().DeleteEntity(other.parentEntity)

    def Update(self, currentScene: Scene):
        if len(currentScene.components[PlayerComponent]) == 0:
            return

        for player in currentScene.components[PlayerComponent]:
            self.PlayerMovement(player)
            RenderingSystem.instance.cameraPosition = player.parentEntity.position

        if Input.KeyPressed(pygame.K_g):
            assets.Instantiate("game/prefabs/skeleton.prefab", currentScene,
                               position=[player.parentEntity.position[0],player.parentEntity.position[1]-100])
        if Input.KeyDown(pygame.K_q):
            if player._tintEvent == None:
                player._tintEvent = TimedEvent(self.DoTint,args=(player,),startDelay=0.25,repeatDelay=0.25,repeatCount=None)
                self.StartTimedEvent(player._tintEvent)
            else:
                player._tintEvent.repeatCount = 0
                player._tintEvent = None
    def PlayerMovement(self,player : PlayerComponent):
        controls = ARROW_CONTROLS if player.useArrowKeys else WASD_CONTROLS
        moved = False
        if (Input.KeyPressed(controls["up"]) and player.parentEntity.GetComponent(PhysicsComponent).touchingDirections['bottom']):
            player.parentEntity.GetComponent(PhysicsComponent).velocity[1] -= 200
            moved = True
        if (Input.KeyPressed(controls["left"])):
            player.parentEntity.GetComponent(PhysicsComponent).AddVelocity((-self.game.deltaTime * player.speed,0))
            playerSprite = player.parentEntity.GetComponent(SpriteRenderer).sprite
            if playerSprite:
                playerSprite.SetFlipX(True)
            moved = True
        elif(Input.KeyPressed(controls["right"])):
            player.parentEntity.GetComponent(PhysicsComponent).AddVelocity((self.game.deltaTime * player.speed,0))
            playerSprite = player.parentEntity.GetComponent(SpriteRenderer).sprite
            if playerSprite:
                playerSprite.SetFlipX(False)
            moved = True
        if(moved):
            RenderingSystem.instance.cameraPosition = player.parentEntity.position
            player.parentEntity.GetComponent(SpriteRenderer).sprite = player.runAnim
            if engine.tools.platform.IsPlatformWeb():
                SetLocalStorage("me_tts_pos", player.parentEntity.position)
                #SetCookie("me_tts_pos_x",str(player.parentEntity.position[0]))
                #SetCookie("me_tts_pos_y",str(player.parentEntity.position[1]))
        else:
            player.parentEntity.GetComponent(SpriteRenderer).sprite = player.idleAnim
        if(Input.KeyDown(pygame.K_r)):
            self.game.LoadScene("game/scenes/sidescrolling.scene")
        if (Input.KeyDown(pygame.K_t) or player.parentEntity.position[1] >= 200):
            self.game.LoadScene("game/scenes/tiledtest.scene")

    def DoTint(self, player):
        import random
        r = (random.randint(0, 255), random.randint(0, 255), random.randint(0, 255), random.randint(0, 255))
        player.idleAnim.SetTint(r)
        player.runAnim.SetTint(r)
        if engine.tools.platform.IsPlatformWeb():
            SetLocalStorage("me_tts_tint", list(r))