#Engine splash screen scene
from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.datatypes.sprites import Sprite
from engine.datatypes.spritesheet import SpriteSheet
from engine.ecs import Scene, EntitySystem
from engine.systems.renderer import RenderingSystem
from engine.tools.math import Clamp

SPLASH_BACKGROUND = (31, 28, 61)
SPLASH_SCREEN_FILL = 0.8        # Most of the window's width/height the logo may take up
SPLASH_ICON_SCALE = 2           # Size of the icon's pixels, relative to the wordmark's

# Timeline, in seconds
SPLASH_ICON_IN = 0.3            # How long the icon takes to pop in
SPLASH_LETTERS_START = 0.7      # The letters start flying out of the icon, one to each side at a time
SPLASH_LETTER_TIME = 0.45       # How long each letter flies for
SPLASH_LETTER_STAGGER = 0.15    # Between one pair of letters leaving and the next
SPLASH_ICON_OUT_START = 1.4     # The icon shrinks away, uncovering the last pair already in place behind it
SPLASH_ICON_OUT = 0.25
SPLASH_ENGINE_START = 1.6       # "ENGINE" rises into place under the letters
SPLASH_ENGINE_TIME = 0.25
SPLASH_FADE_OUT = 0.4           # At the end of SPLASH_DURATION
SPLASH_DURATION = 3.2

SPLASH_WORDMARK_SIZE = (187, 64)
# Sprites in logo-letters.png and their top left corner in the wordmark. Each row leaves the icon together, outermost first
# so that no letter has to pass another.
SPLASH_LETTERS = (
    ("letter_m", (0, 8)), ("letter_a", (150, 8)),
    ("letter_e", (37, 8)), ("letter_s", (124, 0)),
    ("letter_d", (64, 8)), ("letter_u", (92, 8)),
)
SPLASH_ENGINE = ("engine", (3, 48))
SPLASH_ENGINE_RISE = 6          # How far it rises, in wordmark pixels


#0 to 1 progress of something that starts at start and lasts duration
def Progress(time, start, duration):
    return Clamp((time - start) / duration, 0, 1)

#Starts fast and slows to a stop, without going past 1
def EaseOut(t):
    return 1 - (1 - t) ** 3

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
        width, height = SPLASH_WORDMARK_SIZE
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

    #Where an entity's center goes for its sprite's top left corner to be at topLeft in the wordmark
    def WordmarkPosition(self, entity, topLeft):
        sprite = entity.GetComponent(SpriteRenderer).sprite
        size = (sprite.get_width(), sprite.get_height())
        screenSize = self.game.display.get_size()
        # Land on whole window pixels (odd window sizes have a half pixel center), so rounding can't misalign the pieces
        return [int(topLeft[i] * self.scale) - int(SPLASH_WORDMARK_SIZE[i] * self.scale / 2) + size[i] / 2 + (screenSize[i] % 2) / 2
                for i in range(2)]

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
            progress = Progress(self.time, SPLASH_LETTERS_START + i // 2 * SPLASH_LETTER_STAGGER, SPLASH_LETTER_TIME)
            entity.GetComponent(SpriteRenderer).enabled = progress > 0
            travelled = EaseOut(progress)
            home = self.WordmarkPosition(entity, SPLASH_LETTERS[i][1])
            entity.position = [home[0] * travelled, home[1] * travelled]

        # "ENGINE"
        progress = Progress(self.time, SPLASH_ENGINE_START, SPLASH_ENGINE_TIME)
        engineText = currentScene.engineEntity.GetComponent(SpriteRenderer)
        engineText.enabled = progress > 0
        home = self.WordmarkPosition(currentScene.engineEntity, SPLASH_ENGINE[1])
        currentScene.engineEntity.position = [home[0], home[1] + SPLASH_ENGINE_RISE * (1 - EaseOut(progress)) * self.scale]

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
        self.letterEntities = []
        self.engineEntity = None

    def Init(self):
        icon = Sprite("engine/art/logo-icon.png")
        letterSheet = SpriteSheet("engine/art/logo-letters.png", -1, "engine/art/logo-letters-map")
        self.iconSize = (icon.get_width(), icon.get_height())

        # The letters come out from behind the icon
        self.iconEntity = self.CreateEntity("Engine Icon", [0,0], [SpriteRenderer(icon, 1)])
        for name, _ in SPLASH_LETTERS:
            self.letterEntities.append(self.CreateEntity("Engine " + name, [0,0], [SpriteRenderer(Sprite(letterSheet[name]), 0)]))
        self.engineEntity = self.CreateEntity("Engine Subtitle", [0,0], [SpriteRenderer(Sprite(letterSheet[SPLASH_ENGINE[0]]), 0)])

        super().Init()

engineSplashScreenScene = EngineSplashScreenScene
