from engine.ecs import Scene


class SafeScene(Scene):
    """Scene.RemoveComponent fails for a component added in the same frame, which its systems haven't met yet. Entities
    deleted that early are kept for one more frame here, and then deleted normally."""
    def __init__(self):
        super().__init__()
        self._doomed = []

    def DeleteEntity(self, entity, appendDeletionQueue=True):
        if entity.IsAlive() and any(not component._registered for component in entity.components):
            if entity not in self._doomed:
                self._doomed.append(entity)
            return
        super().DeleteEntity(entity, appendDeletionQueue)

    def HandleNewComponents(self):
        super().HandleNewComponents()
        doomed, self._doomed = self._doomed, []
        for entity in doomed:
            self.DeleteEntity(entity)
