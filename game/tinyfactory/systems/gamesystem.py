import pygame

from engine.components.recttransformcomponent import RectTransformComponent
from engine.components.rendering.particlecomponent import ParticleEmitterComponent
from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.components.rendering.textrenderer import TextRenderer
from engine.components.rendering.tilemaprenderer import TilemapRenderer
from engine.components.ui.buttoncomponent import ButtonComponent
from engine.constants import CURSOR_PRESSED, ALIGN_TOPLEFT, ALIGN_BOTTOMLEFT, ALIGN_CENTERLEFT, ALIGN_CENTERRIGHT, \
    ALIGN_CENTERBOTTOM, ALIGN_CENTER, ALIGN_CENTERTOP, ALIGN_TOPRIGHT, ALIGN_BOTTOMRIGHT
from engine.datatypes.font import Font
from engine.ecs import EntitySystem
from engine.engine import Input
from engine.prefabs.audio.AudioSinglePrefab import CreateAudioSingle
from engine.prefabs.ui.ButtonPrefab import CreateButtonPrefab
from engine.scenes.levelscene import LevelScene
from engine.systems.renderer import RenderingSystem
from engine.tools.platform import IsPlatformWeb
from engine.tools.web import GetLocalStorage, SetLocalStorage
from game.arcade.launcher import OpenArcade
from game.tinyfactory.components.ConsumerComponent import ConsumerComponent
from game.tinyfactory.components.GeneratorComponent import GeneratorComponent
from game.tinyfactory.components.ItemComponent import ItemComponent
from game.tinyfactory.constants import ConveyorPlaceable, UndergroundEntrance, UndergroundExit, worldSpriteSheet, \
    UNDERGROUND_BELT_UNLOCK_LEVEL
from game.tinyfactory.datatypes.Placeable import Placeable
from game.tinyfactory.prefabs.Generator import CreateGenerator, CreateConsumer
from game.tinyfactory.systems.notificationsystem import NotificationSystem


class GameSystem(EntitySystem):
    def __init__(self):
        super().__init__()
        self._tileMapLayer : TilemapRenderer = None
        self._renderer : RenderingSystem = None
        self.previousHoverIndex = (0,0)
        self.placeRotation = 0
        self._money = 160

        self.mainMenu = True
        self.alive = False
        self._level = 1
        self.levelDelay = 15
        self._levelTimeRemaining = self.levelDelay

        self.quitNotification = None    # While it's showing, Esc leaves the game.

        self.placeables = [ConveyorPlaceable,UndergroundEntrance,UndergroundExit]
        self.currentlyPlacing : Placeable = self.placeables[0]

        if IsPlatformWeb():
            self._highScore = int(GetLocalStorage("tiny_factory_high_score", 0, int))
        else:
            self._highScore = 0
    def OnEnable(self, currentScene : LevelScene):
        self.LoadGame(currentScene)

        currentScene.GetSystemByClass(RenderingSystem).backgroundColor = (100,30,30)

        self.mainFont = Font("game/tinyfactory/art/PixeloidMono-d94EV.ttf")
        self.titleText = Font("game/tinyfactory/art/PixeloidMono-d94EV.ttf")

        topContainer = RectTransformComponent(ALIGN_CENTERTOP,(0,0),(240.0 / 256.0,16.0 / 272.0))
        self.topContainerEnt = currentScene.CreateEntity("UI-TopContainer",(0,0),components=[
            topContainer
        ])

        self.moneyText = TextRenderer("$160",10,self.mainFont)
        self.moneyText.enabled = False
        self.levelText = TextRenderer("Level: 1",10,self.mainFont)
        self.levelText.enabled = False
        self.nextOrderText = TextRenderer("Next Order: 20s",10,self.mainFont)
        self.nextOrderText.enabled = False

        self.highScoreText = TextRenderer(f"High Score: {self._highScore}", 10, self.mainFont)
        self.highScoreText.SetAlign(ALIGN_CENTERRIGHT)
        self.highScoreText.enabled = False
        self.highScoreEnt = currentScene.CreateEntity("HighScoreText",[0,0],components=[self.highScoreText,
                                                      RectTransformComponent(ALIGN_BOTTOMRIGHT, (-5,-12),(0.5,0.05))])
        self.highScoreEnt.GetComponent(TextRenderer).SetColor((255,255,255))
        self.highScoreEnt.GetComponent(TextRenderer).SetAntialiased(False)

        self.moneyTextEnt = currentScene.CreateEntity("MoneyText",[-90,-128],components=[self.moneyText,
                                                      RectTransformComponent(ALIGN_TOPLEFT, (0,0),(60.0 / 256.0,1),topContainer
                                                                             )])
        self.moneyTextEnt.GetComponent(TextRenderer).SetColor((255,255,255))
        self.moneyTextEnt.GetComponent(TextRenderer).SetAntialiased(False)

        self.levelTextEnt = currentScene.CreateEntity("LevelText",[-30,-128],components=[self.levelText,
                                                     RectTransformComponent(ALIGN_CENTER, (-30,0),(60.0 / 256.0,1),topContainer)])
        self.levelTextEnt.GetComponent(TextRenderer).SetColor((255,255,255))
        self.levelTextEnt.GetComponent(TextRenderer).SetAntialiased(False)

        self.nextOrderTextEnt = currentScene.CreateEntity("NextOrderText",[65,-128],components=[self.nextOrderText,
                                                          RectTransformComponent(ALIGN_CENTERRIGHT, (0,0),(110.0 / 256.0,1),topContainer)])
        self.nextOrderTextEnt.GetComponent(TextRenderer).SetColor((255,255,255))
        self.nextOrderTextEnt.GetComponent(TextRenderer).SetAntialiased(False)

        self.placementPreviewRenderer = SpriteRenderer(worldSpriteSheet[ConveyorPlaceable.tiles[0]])
        self.placementPreviewRenderer.enabled = False
        self.placementPreviewIcon = currentScene.CreateEntity("PlacementPreviewIcon",[100,118],components=[self.placementPreviewRenderer])

        self.conveyorButton = None
        self.undergroundEntranceButton = None
        self.undergroundExitButton = None

        self._renderer = currentScene.GetSystemByClass(RenderingSystem)
        self._tileMapLayer = currentScene.tileMapLayersObjectsByName["Main"].GetComponent(TilemapRenderer)

        self.creditsText = TextRenderer("Demo game for Medusa Engine",10, self.mainFont)
        self.creditsText.enabled = True
        self.creditsTextEnt = currentScene.CreateEntity("CreditsText",[0,118],components=[self.creditsText])
        self.creditsText.SetColor((255,255,255))
        self.creditsText.SetAntialiased(False)
        self.creditsText.SetShadow(True,(0,0,0),2)
        self.creditsText.rectFitSize = 0.35
        currentScene.AddComponent(RectTransformComponent(ALIGN_CENTERBOTTOM,bounds=(200.0 / 256.0,30.0 / 272.0)), self.creditsText.parentEntity)

        self.allGamesText = TextRenderer("Esc for All Games",10, self.mainFont)
        self.allGamesText.SetColor((255,255,255))
        self.allGamesText.SetAntialiased(False)
        self.allGamesText.SetShadow(True,(0,0,0),2)
        currentScene.CreateEntity("AllGamesText",[0,0],components=[self.allGamesText,
                                  RectTransformComponent(ALIGN_CENTERBOTTOM,(0,-20),(110.0 / 256.0,14.0 / 272.0))])

        loseContainerRect = RectTransformComponent(ALIGN_CENTER,(0,-15),(0.8,150.0 / 272.0))
        self.loseContainer = currentScene.CreateEntity("UI-LoseContainer", (0,0),components=[
            loseContainerRect
        ])

        self.lostText = TextRenderer("You Lost!",20 , self.titleText)
        self.lostText.enabled = False
        self.lostTextEnt = currentScene.CreateEntity("LostText",[0,-75], components=[self.lostText,
                                                     RectTransformComponent(ALIGN_CENTERTOP,(0,15),(150.0 / 200.0,30.0 / 150.0),loseContainerRect)])
        self.lostText.SetColor((255,255,255))
        self.lostText.SetAntialiased(False)
        self.lostText.SetShadow(True,(0,0,0),2)

        self.pressRestartText = TextRenderer("Press Space to Restart",10 , self.mainFont)
        self.pressRestartText.enabled = False
        self.pressRestartText.SetRectMargin(0.9)
        self.pressRestartTextEnt = currentScene.CreateEntity("RestartText",[0,-30],components=[self.pressRestartText,
                                                           RectTransformComponent(ALIGN_CENTERTOP,(0,50),(150.0 / 200.0,30.0 / 150.0),loseContainerRect)])
        self.pressRestartText.SetColor((255,255,255))
        self.pressRestartText.SetAntialiased(False)
        self.pressRestartText.SetShadow(True,(0,0,0),2)

        self.resultLevelText = TextRenderer("Level: 1",10 , self.mainFont)
        self.resultLevelText.enabled = False
        self.resultLevelText.SetAlign(ALIGN_CENTERLEFT)
        self.resultLevelText.SetRectMargin(None)
        self.resultLevelTextEnt = currentScene.CreateEntity("resultLevelText",[-80,-10],components=[self.resultLevelText,
                                    RectTransformComponent(ALIGN_BOTTOMLEFT,(0,-40),(1,15.0 / 150.0),loseContainerRect)])
        self.resultLevelText.SetColor((255,255,255))
        self.resultLevelText.SetAntialiased(False)

        self.resultMoneyText = TextRenderer("Money: 628",10, self.mainFont)
        self.resultMoneyText.enabled = False
        self.resultMoneyText.SetAlign(ALIGN_CENTERLEFT)
        self.resultMoneyText.SetRectMargin(None)
        self.resultMoneyTextEnt = currentScene.CreateEntity("resultMoneyText",[-80,5],components=[self.resultMoneyText,
                                    RectTransformComponent(ALIGN_BOTTOMLEFT,(0,-25),(1,15.0 / 150.0),loseContainerRect)])
        self.resultMoneyText.SetColor((255,255,255))
        self.resultMoneyText.SetAntialiased(False)

        self.resultReasonText = TextRenderer("Reason: Generator Jammed",10, self.mainFont)
        self.resultReasonText.enabled = False
        self.resultReasonText.SetAlign(ALIGN_CENTERLEFT)
        self.resultReasonText.SetRectMargin(None)
        self.resultReasonTextEnt = currentScene.CreateEntity("resultMoneyText",[-80,20],components=[self.resultReasonText,
                                            RectTransformComponent(ALIGN_BOTTOMLEFT,(0,-10),(1,15.0 / 150.0),loseContainerRect)])
        self.resultReasonText.SetColor((255,255,255))
        self.resultReasonText.SetAntialiased(False)

        self.resultScoreText = TextRenderer("Score: 0",10, self.mainFont)
        self.resultScoreText.enabled = False
        self.resultScoreText.SetAlign(ALIGN_CENTERLEFT)
        self.resultScoreText.SetRectMargin(None)
        self.resultReasonTextEnt = currentScene.CreateEntity("resultScoreText",[-80,20],components=[self.resultScoreText,
                                            RectTransformComponent(ALIGN_BOTTOMLEFT,(0,5),(1,15.0 / 150.0),loseContainerRect)])
        self.resultScoreText.SetColor((255,255,255))
        self.resultScoreText.SetAntialiased(False)

        mainContainerRect = RectTransformComponent(ALIGN_CENTERTOP,(0,40),(200.0 / 256.0,120.0 / 272.0))
        self.mainContainer = currentScene.CreateEntity("UI-MainContainer",(0,0),components=[
            mainContainerRect])

        self.gameTitleText = TextRenderer("Tiny Factory",20, self.titleText)
        self.gameTitleText.enabled = True
        self.gameTitleText.rectFitSize = 0.6
        self.gameTitleTextEnt = currentScene.CreateEntity("Game Title Text",[0,-80],components=[self.gameTitleText,
                                                RectTransformComponent(ALIGN_CENTERTOP,(0,5),(220.0 / 256.0,35.0 / 64.0),
                                                                       mainContainerRect)])
        self.gameTitleText.SetColor((255,255,255))
        self.gameTitleText.SetAntialiased(False)
        self.gameTitleText.SetShadow(True,(0,0,0),2)


        self.pressStartText = TextRenderer("Press Space to Start",10, self.mainFont)
        self.pressStartText.enabled = True
        self.pressStartTextEnt = currentScene.CreateEntity("RestartText",[0,-50],components=[self.pressStartText,
                                                           RectTransformComponent(ALIGN_CENTERBOTTOM,(0,-45),(180.0 / 256.0,18.0 / 64.0),
                                                                       mainContainerRect)])
        self.pressStartText.SetColor((255,255,255))
        self.pressStartText.SetAntialiased(False)
        self.pressStartText.SetShadow(True,(0,0,0),2)

    def Update(self, currentScene: LevelScene):
        if Input.KeyDown(pygame.K_ESCAPE) and self.ConfirmQuit(currentScene):
            OpenArcade(self.game)
            return

        if(not self.alive):
            if Input.KeyDown(pygame.K_SPACE):
                if self.mainMenu:
                    self.StartGame(currentScene)
                else:
                    self.StopGame(currentScene)
                    #self.game.LoadScene(self.game._game.startingScene)
            return

        self.WorldInteraction(currentScene)
        self.Controls()
        self.HandleRound(currentScene)

    def ConfirmQuit(self, currentScene : LevelScene):
        if not self.alive or (self.quitNotification and self.quitNotification.IsAlive()):
            return True
        self.quitNotification = currentScene.GetSystemByClass(NotificationSystem).CreateNotification(currentScene, "Press Esc again to quit")
        return False

    def HandleRound(self,currentScene : LevelScene):
        self.SetLevelTimeRemaining(self._levelTimeRemaining - self.game.deltaTime)
        if(self._levelTimeRemaining <= 0):
            self._level += 1
            self.levelText.SetText("Level: "+str(self._level))
            currentScene.GetSystemByClass(NotificationSystem).CreateNotification(currentScene,
                                                                                 "Level "+str(self._level-1)+ " Completed!")
            self._levelTimeRemaining = self.levelDelay
            CreateGenerator(currentScene)
            if(self._level == UNDERGROUND_BELT_UNLOCK_LEVEL):
                self.UnlockUndergroundBelts(currentScene)

    def StartGame(self, currentScene):
        self.mainMenu = False
        self.ClearMap(currentScene)
        self.alive = True
        self._money = 160
        self.moneyText.SetText("$" + str(self._money))
        self._level = 1

        self.moneyText.enabled = True
        self.levelText.enabled = True
        self.nextOrderText.enabled = True
        if IsPlatformWeb():
            self.highScoreText.enabled = True
        self.gameTitleText.enabled = False
        self.pressStartText.enabled = False
        self.creditsText.enabled = False
        self.allGamesText.enabled = False

        CreateGenerator(currentScene)

        self.conveyorButton : ButtonComponent = CreateButtonPrefab(currentScene, worldSpriteSheet[(1,3)], "", self.mainFont).GetComponent(ButtonComponent)
        conveyorIconSprite = SpriteRenderer(pygame.transform.scale(worldSpriteSheet[6],(8,8)),5,True)
        conveyorIconSprite.rectMargin = (0.5,0.5)
        currentScene.AddComponent(conveyorIconSprite,
                                    self.conveyorButton.parentEntity)
        self.conveyorButton._anchor = ALIGN_BOTTOMLEFT
        self.conveyorButton._anchorOffset = (0.065, -12)
        self.conveyorButton.SetBounds([0.07,None])

    def StopGame(self, currentScene):
        self.mainMenu = True
        self.moneyText.enabled = False
        self.levelText.enabled = False
        self.nextOrderText.enabled = False
        self.highScoreText.enabled = False
        self.gameTitleText.enabled = True
        self.pressStartText.enabled = True
        self.creditsText.enabled = True
        self.allGamesText.enabled = True

        self.lostText.enabled = False
        self.pressRestartText.enabled = False
        self.resultLevelText.enabled = False
        self.resultMoneyText.enabled = False
        self.resultReasonText.enabled = False
        self.resultScoreText.enabled = False

    def ClearMap(self, currentScene):

        for generator in currentScene.components[GeneratorComponent][:]:
            currentScene.DeleteEntity(generator.parentEntity)
        for consumer in currentScene.components[ConsumerComponent][:]:
            currentScene.DeleteEntity(consumer.parentEntity)
        for item in currentScene.components[ItemComponent][:]:
            currentScene.DeleteEntity(item.parentEntity)
        for particle in currentScene.components[ParticleEmitterComponent][:]:
            currentScene.DeleteEntity(particle.parentEntity)

        currentScene.ClearTileLayer("HoverLayer")
        currentScene.ClearTileLayer("PreviewLayer")
        currentScene.ClearTileLayer("Objects")
        currentScene.ClearTileLayer("GeneratorLayer")

    def SetLostScreen(self, currentScene : LevelScene, value : bool, reason : str):
        self.alive = not value
        CreateAudioSingle(currentScene, "PlaceSoundSingle", "game/tinyfactory/sound/loss.ogg", 1)
        self.creditsText.enabled = value
        self.allGamesText.enabled = value
        self.lostText.enabled = value
        self.highScoreText.enabled = not value
        self.pressRestartText.enabled = value
        self.resultLevelText.enabled = value
        self.resultLevelText.SetText("Level: "+str(self._level))
        self.resultMoneyText.enabled = value
        self.resultMoneyText.SetText("Money: "+str(self._money))
        self.resultReasonText.enabled = value
        self.resultReasonText.SetText("Reason: "+reason)
        score = 2**self._level + self._money
        self.resultScoreText.enabled = value
        self.resultScoreText.SetText(f"Score: {score}")

        currentScene.SetTile(self.previousHoverIndex, "PreviewLayer", -1)
        currentScene.SetTile(self.previousHoverIndex, "HoverLayer", -1)
        if self.conveyorButton:
            currentScene.DeleteEntity(self.conveyorButton.parentEntity)
        if(self.undergroundEntranceButton):
            currentScene.DeleteEntity(self.undergroundEntranceButton.parentEntity)
        if(self.undergroundExitButton):
            currentScene.DeleteEntity(self.undergroundExitButton.parentEntity)
        currentScene.DeleteEntity(self.placementPreviewIcon)

        if IsPlatformWeb() and value and score > self._highScore:
            self._highScore = 2**self._level + self._money
            SetLocalStorage("tiny_factory_high_score", self._highScore)
            self.highScoreText.SetText(f"High Score: {self._highScore}")


    def WorldInteraction(self, currentScene : LevelScene):

        # Uncomment this to save a new main menu.
        #if(Input.KeyDown(pygame.K_t)):
        #    self.SaveGame(currentScene)

        currentHoverIndex = self._tileMapLayer.WorldPointToTileIndexSafe(self._renderer.worldMousePosition)
        if currentHoverIndex != None:
            currentScene.ClearTileLayer("HoverLayer")
            currentScene.SetTile(self.previousHoverIndex,"PreviewLayer",-1)
            self.previousHoverIndex = currentHoverIndex

            #Highlighting and Placing
            if(currentHoverIndex[0] >= 1 and currentHoverIndex[1] >= 1 and currentHoverIndex[0] <= 14 and currentHoverIndex[1] <= 14):
                # Handle special underground belt preview.
                if (self.currentlyPlacing == UndergroundEntrance):
                    self.UndergroundBeltPreview(currentHoverIndex, currentScene, False)
                elif (self.currentlyPlacing == UndergroundExit):
                    self.UndergroundBeltPreview(currentHoverIndex, currentScene, True)

                if(Input.MouseButtonPressed(0)):
                    currentScene.SetTile(currentHoverIndex,"HoverLayer",10)

                    #Attempt place
                    if(currentScene.GetTile(currentHoverIndex,"Objects") == -1 and self._money >= self.currentlyPlacing.cost):
                        self.AddMoney(-self.currentlyPlacing.cost)
                        currentScene.SetTile(currentHoverIndex,"Objects",self.GetPlacingTileIndex())
                        CreateAudioSingle(currentScene, "PlaceSoundSingle", "game/tinyfactory/sound/place.ogg", 1)
                elif(Input.MouseButtonPressed(2)):
                    currentScene.SetTile(currentHoverIndex,"HoverLayer",10)
                    if (currentScene.GetTile(currentHoverIndex, "Objects") != -1):
                        currentScene.SetTile(currentHoverIndex,"Objects",-1)
                else:
                    currentScene.SetTile(currentHoverIndex,"HoverLayer",9)
                    currentScene.SetTile(currentHoverIndex,"PreviewLayer", self.GetPlacingTileIndex())

    def Controls(self):
        if(Input.KeyDown(pygame.K_r)):
            self.placeRotation += 1
            self.placementPreviewRenderer.sprite = worldSpriteSheet[self.GetPlacingTileIndex()]
        if(Input.KeyDown(pygame.K_1) or self.conveyorButton.cursorState == CURSOR_PRESSED):
            self.currentlyPlacing = self.placeables[0]
            self.placementPreviewRenderer.sprite = worldSpriteSheet[self.GetPlacingTileIndex()]
        elif(self._level >= UNDERGROUND_BELT_UNLOCK_LEVEL and (Input.KeyDown(pygame.K_2) or self.undergroundEntranceButton.cursorState == CURSOR_PRESSED)):
            self.currentlyPlacing = self.placeables[1]
            self.placementPreviewRenderer.sprite = worldSpriteSheet[self.GetPlacingTileIndex()]
        elif(self._level >= UNDERGROUND_BELT_UNLOCK_LEVEL and (Input.KeyDown(pygame.K_3) or self.undergroundExitButton.cursorState == CURSOR_PRESSED)):
            self.currentlyPlacing = self.placeables[2]
            self.placementPreviewRenderer.sprite = worldSpriteSheet[self.GetPlacingTileIndex()]

    def AddMoney(self,moneyToAdd):
        self._money += moneyToAdd
        self.moneyText.SetText("$"+str(self._money))
    def SetLevelTimeRemaining(self,levelTime):
        self._levelTimeRemaining = levelTime
        self.nextOrderText.SetText("Next Order: "+str(int(self._levelTimeRemaining))+"s")

    def GetPlacingTileIndex(self):
        return self.currentlyPlacing.tiles[self.placeRotation % len(self.currentlyPlacing.tiles)]
    def UndergroundBeltPreview(self,hoverPos,currentScene : LevelScene, reverse):
        lookDirection = (0,0)
        if (self.GetPlacingTileIndex() == UndergroundEntrance.tiles[0] or self.GetPlacingTileIndex() == UndergroundExit.tiles[0]):  # move right
            lookDirection = (1, 0)
        elif(self.GetPlacingTileIndex() == UndergroundEntrance.tiles[1] or self.GetPlacingTileIndex() == UndergroundExit.tiles[1]): #move down
            lookDirection = (0,1)
        elif(self.GetPlacingTileIndex() == UndergroundEntrance.tiles[2] or self.GetPlacingTileIndex() == UndergroundExit.tiles[2]): #move left
            lookDirection = (-1,0)
        elif(self.GetPlacingTileIndex() == UndergroundEntrance.tiles[3] or self.GetPlacingTileIndex() == UndergroundExit.tiles[3]): #move up
            lookDirection = (0,-1)

        if(reverse):
            lookDirection = (-lookDirection[0],-lookDirection[1])

        position = list(hoverPos)
        for i in range(3):
            position[0] += lookDirection[0]
            position[1] += lookDirection[1]
            if(position[0] < 1 or position[0] > 14):
                return
            if(position[1] < 1 or position[1] > 14):
                return
            currentScene.SetTile(position, "HoverLayer", 9, True)
    def UnlockUndergroundBelts(self, currentScene): # I don't like this solution but for a remake/example game it's not an issue.

        self.undergroundEntranceButton : ButtonComponent = CreateButtonPrefab(currentScene, worldSpriteSheet[(1,3)], "", self.mainFont).GetComponent(ButtonComponent)
        conveyorIconSprite = SpriteRenderer(pygame.transform.scale(worldSpriteSheet[2], (8, 8)), 5,True)
        conveyorIconSprite.rectMargin = (0.5,0.5)
        currentScene.AddComponent(conveyorIconSprite,
                                  self.undergroundEntranceButton.parentEntity)
        self.undergroundEntranceButton._anchor = ALIGN_BOTTOMLEFT
        self.undergroundEntranceButton._anchorOffset = (0.14, -12)
        self.undergroundEntranceButton.SetBounds([0.07,None])


        self.undergroundExitButton : ButtonComponent = CreateButtonPrefab(currentScene, worldSpriteSheet[(1,3)], "", self.mainFont).GetComponent(ButtonComponent)
        conveyorIconSprite = SpriteRenderer(pygame.transform.scale(worldSpriteSheet[3], (8, 8)), 5,True)
        conveyorIconSprite.rectMargin = (0.5,0.5)
        currentScene.AddComponent(conveyorIconSprite,
                                  self.undergroundExitButton.parentEntity)
        self.undergroundExitButton._anchor = ALIGN_BOTTOMLEFT
        self.undergroundExitButton._anchorOffset = (0.212, -12)
        self.undergroundExitButton.SetBounds([0.07,None])

        currentScene.GetSystemByClass(NotificationSystem).CreateNotification(currentScene, "Underground Belts Unlocked!")

    def SaveGame(self, currentScene : LevelScene):
        import pickle

        objLayerFile = open("game/tinyfactory/data/objlayer.dat","wb")
        genLayerFile = open("game/tinyfactory/data/genlayer.dat","wb")
        consumerFile = open("game/tinyfactory/data/consumers.dat","wb")
        generatorFile = open("game/tinyfactory/data/generators.dat","wb")

        pickle.dump(currentScene.tileMapLayersByName["Objects"].tileMap.map,objLayerFile)
        pickle.dump(currentScene.tileMapLayersByName["GeneratorLayer"].tileMap.map,genLayerFile)

        consumers = []
        consumer : ConsumerComponent
        for consumer in currentScene.components[ConsumerComponent]:
            consumers.append((consumer.parentEntity.position, consumer.itemID))
        pickle.dump(consumers, consumerFile)
        generators = []
        generator : GeneratorComponent
        for generator in currentScene.components[GeneratorComponent]:
            generators.append((generator.parentEntity.position,generator.itemID))
        pickle.dump(generators, generatorFile)

        objLayerFile.close()
        genLayerFile.close()
        consumerFile.close()
        generatorFile.close()
        print("Saved Main Menu")
    def LoadGame(self, currentScene : LevelScene):
        import pickle
        currentScene.tileMapLayersByName["Objects"].tileMap.map = pickle.load(open("game/tinyfactory/data/objlayer.dat","rb"))
        currentScene.tileMapLayersByName["GeneratorLayer"].tileMap.map = pickle.load(open("game/tinyfactory/data/genlayer.dat","rb"))
        consumers = pickle.load(open("game/tinyfactory/data/consumers.dat","rb"))
        for consumer in consumers:
            CreateConsumer(currentScene,consumer[1],consumer[0])
        generators = pickle.load(open("game/tinyfactory/data/generators.dat","rb"))
        for generator in generators:
            CreateGenerator(currentScene,generator[1],generator[0])

        print("Loaded Main Menu")