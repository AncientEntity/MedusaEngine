import pygame


# Maps between a rect of the window, and the display of a game that is drawn (and scaled) into that rect.
class Viewport:
    def __init__(self, displaySize):
        self.rect = pygame.Rect(0, 0, *displaySize)
        self.displaySize = displaySize

    # Makes the viewport as big as possible inside of area, while keeping the aspect ratio of the display.
    def FitInside(self, area : pygame.Rect):
        scale = min(area.width / self.displaySize[0], area.height / self.displaySize[1])
        self.rect.size = (max(1, int(self.displaySize[0] * scale)), max(1, int(self.displaySize[1] * scale)))
        self.rect.center = area.center

    def Contains(self, windowPosition):
        return self.rect.collidepoint(windowPosition)

    def WindowToDisplay(self, windowPosition):
        return ((windowPosition[0] - self.rect.x) * self.displaySize[0] / self.rect.width,
                (windowPosition[1] - self.rect.y) * self.displaySize[1] / self.rect.height)
