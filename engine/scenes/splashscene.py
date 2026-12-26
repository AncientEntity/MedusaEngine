#Engine splash screen scene
import pygame

from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.datatypes.sprites import Sprite
from engine.ecs import Scene, EntitySystem
from engine.systems.renderer import RenderingSystem
from engine.tools.math import Clamp

SPLASH_BACKGROUND = (31, 28, 61)
SPLASH_SCREEN_FILL = 0.8        # Most of the window's width/height the logo may take up
SPLASH_ICON_SCALE = 2           # Size of the icon's pixels, relative to the wordmark's

# Timeline, in seconds
SPLASH_ICON_IN = 0.3            # How long the icon takes to pop in
SPLASH_LETTERS_START = 0.8      # The letters start flying out of the icon
SPLASH_LETTER_TIME = 0.5        # How long each letter flies for
SPLASH_LETTER_STAGGER = 0.06    # Between one letter leaving and the next
SPLASH_ICON_OUT_START = 0.95    # The icon shrinks away, uncovering the letters behind it
SPLASH_ICON_OUT = 0.3
SPLASH_ENGINE_START = 1.35      # "ENGINE" drops out from under the letters
SPLASH_ENGINE_TIME = 0.25
SPLASH_FADE_OUT = 0.4           # At the end of SPLASH_DURATION
SPLASH_DURATION = 3.0

# Areas of logo-wordmark.png (x, y, width, height) that move together, in the order they leave the icon.
SPLASH_LETTERS = (
    ((0, 0, 39, 48),),                          # M
    ((152, 23, 39, 25), (161, 0, 30, 23)),      # A, around the wrench on the S
    ((39, 0, 25, 48),),                         # E
    ((123, 0, 29, 48), (152, 0, 9, 23)),        # S
    ((64, 0, 28, 48),),                         # D
    ((92, 0, 31, 48),),                         # U
)
SPLASH_ENGINE = ((0, 48, 191, 18),)
SPLASH_ENGINE_DROP = 12         # How far it drops, in wordmark pixels


#0 to 1 progress of something that starts at start and lasts duration
def Progress(time, start, duration):
    return Clamp((time - start) / duration, 0, 1)

#Shoots slightly past 1 then settles back on it
def EaseOutBack(t, overshoot=1.4):
    t -= 1
    return 1 + t * t * ((overshoot + 1) * t + overshoot)


#Animates the logo, then loads the starting scene of the game after SPLASH_DURATION seconds
class EngineSplashScreenSystem(EntitySystem):
    def __init__(self):
        super().__init__()
        self.removeOnHeadless = True
        self.time = 0
        self.scale = 1 # Window pixels per wordmark pixel
        self.finished = False

    def OnEnable(self, currentScene : Scene):
        self.UpdateScale(currentScene)
        RenderingSystem.instance.onScreenUpdated.append(lambda : self.UpdateScale(currentScene))

    #Makes the logo as large as fits the window.
    def UpdateScale(self, currentScene : Scene):
        width, height = currentScene.wordmarkSize
        height = max(height, currentScene.iconSize[1] * SPLASH_ICON_SCALE)

        self.scale = min(self.game.display.get_width() * SPLASH_SCREEN_FILL / width,
                         self.game.display.get_height() * SPLASH_SCREEN_FILL / height)
        if self.scale >= 1:
            self.scale = int(self.scale) # Whole numbers keep every pixel of the art the same size

        for entity in [*currentScene.letterEntities, currentScene.engineEntity]:
            entity.GetComponent(SpriteRenderer).sprite.SetScale((self.scale, self.scale))
        self.Animate(currentScene)

    def Update(self, currentScene: Scene):
        self.time += self.game.deltaTime
        self.Animate(currentScene)

        if self.time >= SPLASH_DURATION and not self.finished:
            self.finished = True
            self.game.LoadScene(self.game._game.startingScene)

    #Poses everything for the current time
    def Animate(self, currentScene : Scene):
        # Icon
        iconScale = EaseOutBack(Progress(self.time, 0, SPLASH_ICON_IN))
        iconScale *= 1 - Progress(self.time, SPLASH_ICON_OUT_START, SPLASH_ICON_OUT) ** 2
        iconScale *= self.scale * SPLASH_ICON_SCALE
        icon = currentScene.iconEntity.GetComponent(SpriteRenderer)
        icon.enabled = iconScale * currentScene.iconSize[0] >= 1
        if icon.enabled:
            icon.sprite.SetScale((iconScale, iconScale))

        # Letters, from the middle of the icon to their place in the wordmark
        for i, entity in enumerate(currentScene.letterEntities):
            progress = Progress(self.time, SPLASH_LETTERS_START + i * SPLASH_LETTER_STAGGER, SPLASH_LETTER_TIME)
            entity.GetComponent(SpriteRenderer).enabled = progress > 0
            remaining = (1 - EaseOutBack(progress)) * self.scale
            entity.position = [-currentScene.letterCenters[i][0] * remaining, -currentScene.letterCenters[i][1] * remaining]

        # "ENGINE"
        progress = Progress(self.time, SPLASH_ENGINE_START, SPLASH_ENGINE_TIME)
        engineText = currentScene.engineEntity.GetComponent(SpriteRenderer)
        engineText.enabled = progress > 0
        currentScene.engineEntity.position = [0, -SPLASH_ENGINE_DROP * (1 - EaseOutBack(progress)) * self.scale]

        # Fade everything out at the end. Set on the scaled surfaces, as Sprite.SetAlpha would rescale each one every frame
        fadeOut = 1 - Progress(self.time, SPLASH_DURATION - SPLASH_FADE_OUT, SPLASH_FADE_OUT)
        for entity in currentScene.letterEntities:
            entity.GetComponent(SpriteRenderer).sprite.GetSprite().set_alpha(int(255 * fadeOut))
        engineText.sprite.GetSprite().set_alpha(int(255 * min(progress, fadeOut)))

class EngineSplashScreenScene(Scene):
    def __init__(self):
        super().__init__()
        self.name = "Medusa Splash Scene"

        renderEngine = RenderingSystem()
        renderEngine.overrideRenderScale = 1
        renderEngine.backgroundColor = SPLASH_BACKGROUND
        self.systems.append(renderEngine)
        self.systems.append(EngineSplashScreenSystem())

        self.iconEntity = None
        self.iconSize = None
        self.wordmarkSize = None
        self.letterEntities = []
        self.letterCenters = []     # From the middle of the wordmark, in wordmark pixels
        self.engineEntity = None

    def Init(self):
        icon = pygame.image.load("engine/art/logo-icon.png")
        wordmark = pygame.image.load("engine/art/logo-wordmark.png")
        self.iconSize = icon.get_size()
        self.wordmarkSize = wordmark.get_size()

        # Everything comes out from behind the icon, and "ENGINE" from behind the letters
        self.iconEntity = self.CreateEntity("Engine Icon", [0,0], [SpriteRenderer(Sprite(icon), 2)])
        for areas in SPLASH_LETTERS:
            piece, center = self.CutOut(wordmark, areas)
            self.letterEntities.append(self.CreateEntity("Engine Wordmark Letter", [0,0], [SpriteRenderer(Sprite(piece), 1)]))
            self.letterCenters.append(center)
        engineText, _ = self.CutOut(wordmark, SPLASH_ENGINE)
        self.engineEntity = self.CreateEntity("Engine Wordmark Subtitle", [0,0], [SpriteRenderer(Sprite(engineText), 0)])

        super().Init()

    #Copies areas of the wordmark onto an empty surface of the same size, so that every piece lines up at the same position.
    #Also returns the center of what was copied, relative to the center of the wordmark.
    def CutOut(self, wordmark : pygame.Surface, areas):
        piece = pygame.Surface(wordmark.get_size(), pygame.SRCALPHA)
        for area in areas:
            piece.blit(wordmark, area[:2], area)
        bounds = piece.get_bounding_rect()
        return piece, (bounds.centerx - wordmark.get_width() / 2, bounds.centery - wordmark.get_height() / 2)

engineSplashScreenScene = EngineSplashScreenScene
