from engine.ecs import EntitySystem, Scene
from game.jellylinks.components.actorcomponent import ActorComponent
from game.jellylinks.components.ballcomponent import BALL_MOVING, BallComponent
from game.jellylinks.course.physics import STEP, StepBall


class BallSystem(EntitySystem):
    """Runs the course's physics at a fixed rate. What happened is left in currentScene.events for the HoleSystem."""
    def __init__(self):
        super().__init__([BallComponent, ActorComponent])
        self.leftover = 0.0
        self.courseTime = 0.0
        self.paused = False
        self.steer = 0

    def Update(self, currentScene: Scene):
        if self.paused:
            return
        course = currentScene.course
        actors = currentScene.components[ActorComponent]
        balls = currentScene.components[BallComponent]
        patrolling = [actor for actor in actors if actor.patrol and actor.active]
        self.leftover += self.game.deltaTime
        while self.leftover >= STEP:
            self.leftover -= STEP
            self.courseTime += STEP
            for actor in patrolling:
                actor.UpdatePatrol(self.courseTime, course)
            for ball in balls:
                if ball.state == BALL_MOVING:
                    StepBall(course, ball, actors, currentScene.events, STEP, self.steer)
