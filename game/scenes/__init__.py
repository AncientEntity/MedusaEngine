def Scenes():
    """Every scene by name. A function, because the scenes and the systems that change scene need each other."""
    from game.scenes.menuscene import MenuScene
    from game.scenes.roomscene import RoomScene
    from game.scenes.storyscene import StoryScene
    return {"menu": MenuScene, "room": RoomScene, "story": StoryScene}
