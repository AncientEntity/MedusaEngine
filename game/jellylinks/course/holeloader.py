from game.jellylinks.components.actorcomponent import ActorComponent
from game.jellylinks.course.coursemap import CourseMap
from game.jellylinks.course.physics import OpenHole


def BuildHole(hole):
    """Returns the course and its actors, without needing a scene."""
    course = CourseMap(hole)
    patrols = hole.get("patrol", {})
    actors = []
    for kind, x, y, z, thing in course.things:
        patrol = patrols.get(f"{int(x)},{int(y)}")
        actors.append(ActorComponent(kind, (x, y, z), patrol, thing if kind == "portal" else None))
    OpenHole(actors, [])    # A hole with a single enemy starts with the hole already open
    return course, actors
