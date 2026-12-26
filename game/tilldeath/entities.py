from engine.components.rendering.spriterenderer import SpriteRenderer


def CreateSprite(scene, name, surface, position, drawOrder=0, screenSpace=False, components=()):
    """An entity drawn straight from a cached surface. Returns (entity, renderer).

    SpriteRenderer(surface) would wrap and copy the image each time, so the surface is assigned afterwards instead."""
    renderer = SpriteRenderer(None, drawOrder, screenSpace)
    renderer.sprite = surface
    entity = scene.CreateEntity(name, list(position), [renderer, *components])
    return entity, renderer


def SafeDelete(scene, entity):
    """Scene.DeleteEntity fails on an entity created this same frame, as its components are still queued."""
    if not entity.IsAlive():
        return
    if any(component in scene._newComponentQueue for component in entity.components):
        scene._newComponentQueue = [c for c in scene._newComponentQueue if c not in entity.components]
        scene.entities.remove(entity)
        entity._alive = False
    else:
        scene.DeleteEntity(entity)
