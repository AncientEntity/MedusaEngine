"""Runs a case from first clue to last lap."""
import math
import random

from engine.ecs import EntitySystem, Scene
from game.deadheat.cases import CAMPAIGN, GenerateCase
from game.deadheat.citymap import *
from game.deadheat.city import City
from game.deadheat.components.car import CarComponent
from game.deadheat.controls import Controls
from game.deadheat.driver import PathDriver
from game.deadheat.palette import *
from game.deadheat.save import Save
from game.deadheat.session import Session
from game.deadheat.sound import Audio, SoundSystem
from game.deadheat.systems.driving import DrivingSystem, Knock
from game.deadheat.systems.effects import EffectsSystem
from game.deadheat.systems.leads import BURNT, LeadComponent, LeadSystem, OPEN, PlayerComponent, PlayerSystem, TAKEN
from game.deadheat.systems.panels import *
from game.deadheat.systems.traffic import CleanerComponent, CleanerSystem, LanePoint, STREETS, TrafficComponent, TrafficSystem
from game.deadheat.systems.world import WorldSystem

LAPS = 3
STOP_RADIUS = 66


class CaseDirector(EntitySystem):
    CHASE_HITS = 6
    CHASE_TIME = 80

    def __init__(self, clock):
        super().__init__()
        self.clock = clock
        self.phase = "start"      # start, leads, countdown, lap, chase, over
        self.night = Session.night
        self.case = GenerateCase(self.night["seed"] + self.night["level"] * 7919, self.night["level"]) if self.night else CAMPAIGN[Session.caseIndex]
        self.found = list(self.case.file)
        self.crossed = set()
        self.known = []           # Shortcuts marked on the map
        self.lapsLeft = self.night["laps"] if self.night else LAPS
        self.lapsDriven = 0
        self.leadClock = float(self.case.leadTime)
        self.accused = None
        self.car = None
        self.stops, self.stopIndex, self.window, self.elapsed, self.countdown = [], 0, 0, 0, 0
        self.message = None       # [who, text, age]
        self.messages = []
        self.recording, self.ghosts = [], {}
        self.chaseHits = 0
        self.runaway = None
        self.runner = None
        self.outOfTime = False
        self.wasBusy = False
        self.hinted = set()
        self.lastTick = 0

    # ------------------------------------------------------------------ setting up
    def OnEnable(self, currentScene : Scene):
        self.scene = currentScene
        self.panels = currentScene.GetSystemByClass(PanelSystem)
        self.effects = currentScene.GetSystemByClass(EffectsSystem)
        self.traffic = currentScene.GetSystemByClass(TrafficSystem)
        self.leads = currentScene.GetSystemByClass(LeadSystem)
        self.cleaners = currentScene.GetSystemByClass(CleanerSystem)
        self.driving = currentScene.GetSystemByClass(DrivingSystem)
        self.world = currentScene.GetSystemByClass(WorldSystem)
        self.sound = currentScene.GetSystemByClass(SoundSystem)
        currentScene.GetSystemByClass(PlayerSystem).effects = self.effects
        self.city = City.Get()
        self.city.SetBridgeRaised(self.case.bridgeUp)
        self.traffic.closed = self.cleaners.closed = self.city.closedRoads
        self.effects.rain = self.driving.wet = self.case.rain
        self.sound.rain = 1.0 if self.case.rain else 0.0
        self.leads.onTaken.append(self.LeadTaken)
        self.cleaners.leads = self.CleanerOptions
        self.cleaners.onTarget.append(self.CleanerTargets)
        self.cleaners.onBurn.append(self.CleanerBurns)
        self.driving.onCarHit.append(self.CarsHit)
        self.effects.onSmash.append(self.Smashed)

        start = self._StreetBeside(self.case.scene)
        self.SpawnPlayer("SPECIAL", "YELLOW", start[0], start[1])
        for clue in self.case.clues:
            self._PlaceLead(clue)
        Audio.Music("think")
        number = f"NIGHT SHIFT, CASE {self.night['level'] + 1}" if self.night else f"CASE FILE {Session.caseIndex + 1} OF {len(CAMPAIGN)}"
        self.panels.Push(BriefPanel(self.case, number, self.BeginLeads))
        if not Save.seenHelp and not self.night and Session.caseIndex == 0:
            self.panels.Push(HelpPanel())

    def _StreetBeside(self, node, towards=None):
        """A lane position just out of a junction, and the heading along it."""
        streets = [n for n in STREETS[node] if not self.traffic.Closed(node, n)]
        other = towards if towards in streets else streets[0]
        ax, ay = NODES[node]
        bx, by = NODES[other]
        return list(LanePoint(node, other, 30)), math.atan2(by - ay, bx - ax)

    def SpawnPlayer(self, kind, colour, position, heading):
        if self.car:
            self.scene.DeleteEntity(self.car.parentEntity)
        self.car = CarComponent(kind, colour, heading)
        entity = self.scene.CreateEntity("Player", list(position), [self.car, PlayerComponent()])
        self.playerControl = entity.GetComponent(PlayerComponent)
        self.effects.player = self.leads.player = self.traffic.centre = self.car
        self.effects.SnapCamera()

    def _PlaceLead(self, clue):
        ride = None
        position = list(clue.pos)
        if clue.moving:
            a = NearestNode(position)
            b = min(STREETS[a], key=lambda n: math.dist(NODES[n], position))
            spot = LanePoint(a, b, GRAPH[a][b][0] * 0.5)
            ride = CarComponent("TAXI", "CREAM", math.atan2(NODES[b][1] - NODES[a][1], NODES[b][0] - NODES[a][0]))
            driver = TrafficComponent(a, b, keep=True)
            driver.cruise = 0.40
            self.scene.CreateEntity("Witness taxi", list(spot), [ride, driver])
        self.scene.CreateEntity("Lead", position, [LeadComponent(clue, ride)])

    # ------------------------------------------------------------------ things panels and HUD ask for
    def OpenLeads(self):
        return self.leads.Open()

    def playerPosition(self):
        return self.car.parentEntity.position if self.car and self.phase == "leads" else None

    def ToggleCross(self, index):
        self.crossed ^= {index}
        Audio.Play("scratch" if index in self.crossed else "tick", 0.7)

    def Say(self, text, who=None):
        if who is None:
            who = "LAPP" if self.case.key == "c5" else "MABEL"
        self.messages.append([who, text, 0.0])

    def Hint(self, key, text, who=None):
        if key not in self.hinted:
            self.hinted.add(key)
            self.Say(text, who)

    # ------------------------------------------------------------------ leads
    def BeginLeads(self):
        self.phase = "leads"
        Audio.Music("leads")
        Audio.Play("ignition", 0.8)
        key = self.case.key
        if key == "c1":
            self.Say("Evening, dear. Three leads, all on your map. WASD drives. Go through the pins.")
            self.Say("Hold SPACE in the corners to slide. Sliding builds NERVE, and SHIFT spends it.")
        elif key == "c5":
            self.Say("No dispatch tonight. Just me, the rain and five people I trust.")
        elif self.case.cleaner:
            lines = {"c2": "Five leads, dear. If you see that black car, RAM it. That usually slows people down.",
                     "c3": "Mind the wet, dear, it slides. And somebody swapped cars, so do check who drove what.",
                     "c4": "One of tonight's clues is a plant, they say. I couldn't tell you which, dear."}
            self.Say(lines.get(key, random.choice(("Black car's out again, dear. Be quick.", "Five leads and somebody else wants them. Off you go.", "Drive carefully, dear. Not slowly. Carefully."))))
        else:
            self.Say("Five leads, dear. The usual sort of night.")

    def CleanerOptions(self):
        """The Cleaner may never burn so much that a careful detective is left guessing, and never the way the killer drove."""
        safe = self.found + [lead.clue for lead in self.OpenLeads()]
        return [lead for lead in self.OpenLeads() if not lead.ride and not lead.clue.shortcuts
                and self.case.Solvable([clue for clue in safe if clue is not lead.clue])]

    def SpawnCleaner(self):
        x, y = self.car.parentEntity.position
        spots = [n for n in NODES if 1000 < math.dist(NODES[n], (x, y)) < 2100 and STREETS[n]] or ["A6"]
        node = random.choice(spots)
        position, heading = self._StreetBeside(node)
        car = CarComponent("CLEANER", "BLACK", heading)
        car.topScale = self.case.cleaner
        self.scene.CreateEntity("The Cleaner", position, [car, CleanerComponent()])
        self.Hint("cleaner", "Black car on the move. It's after your evidence, dear." if self.case.key != "c5" else "There it is. The black car. Out in front of me, as usual.")
        Audio.Play("sting_low", 0.7)

    def CleanerTargets(self, target):
        for lead in self.scene.components[LeadComponent]:
            lead.targeted = lead is target

    def CleanerBurns(self, lead):
        lead.state = BURNT
        x, y = lead.parentEntity.position
        self.effects.Burst(x, y, 40, (AMBER, RED, (255, 214, 140), STEEL), 120, 0.9, 4, 2, 30)
        self.effects.Float("EVIDENCE BURNT", x, y - 20, RED)
        Audio.Play("burn", 0.8)
        self.Say(f"The {lead.clue.title.lower()} is gone. The Cleaner got there first.", "LAPP")

    def LeadTaken(self, lead):
        clue = lead.clue
        x, y = lead.parentEntity.position
        self.found.append(clue)
        self.effects.Burst(x, y, 24, (AMBER, CREAM, WHITE), 160, 0.6, 3)
        self.effects.flash = 0.7
        self.car.nerve = min(1, self.car.nerve + 0.25)
        for key in clue.shortcuts:
            if key not in self.known:
                self.known.append(key)
        Audio.Play("clue", 0.9)
        self.panels.Push(CluePanel(self, clue))

    def ClueClosed(self):
        if self.case.key == "c1" and len(self.found) == 1:
            self.Hint("notebook", "TAB opens your notebook, dear. When only one name is left, accuse them.")
        if len(self.crossed) == len(self.case.suspects) - 1:
            self.Hint("sure", "One name left. TAB, then ENTER, if you are sure. Time left on the clock is only pride.", "LAPP" if self.case.key == "c5" else None)
        if not self.OpenLeads():
            self.LeadsOver("THAT IS EVERYTHING. TIME TO ACCUSE SOMEONE.")

    def LeadsOver(self, why):
        self.leadClock = max(0.0, self.leadClock)
        self.outOfTime = True
        self.forcedText = why
        Audio.Music("think")
        self.panels.Push(NotebookPanel(self, why))

    # ------------------------------------------------------------------ the lap
    def BeginLap(self, index):
        self.accused = index
        self.panels.Cut(self.SetUpLap)

    def SetUpLap(self):
        self.panels.Clear()
        self.phase = "countdown"
        self.outOfTime = True
        self.messages, self.message = [], None
        suspect = self.case.suspects[self.accused]
        for component in (LeadComponent, CleanerComponent):
            for item in self.scene.components.get(component, [])[:]:
                self.scene.DeleteEntity(item.parentEntity)
        self.traffic.Clear(self.scene)
        self.effects.ResetProps()
        self.stops = self.case.Stops(suspect)[1:]
        self.stopIndex, self.window, self.elapsed, self.countdown = 0, suspect.window, 0.0, 3.0
        self.recording = []
        route, _ = FindRoute(suspect.alibi, self.stops[0], tuple(self.known), self.city.closedRoads)
        x, y = NODES[suspect.alibi]
        ahead = EdgePoints(route[0], route[1])[0]
        self.SpawnPlayer(*suspect.driven, [x, y], math.atan2(ahead[1] - y, ahead[0] - x))
        self.car.nerve = 0.5
        self.playerControl.locked = True
        self.traffic.count = 9
        Audio.Music("lap")
        Audio.Play("ignition", 0.8)
        if self.lapsDriven == 0 and self.case.key == "c1":
            self.Hint("lap", "This is their car and their alibi, dear. Beat the clock and it falls apart.")
            if "PARK" in self.known:
                self.Hint("cut", "The red marks show the PARK TRACK. The fence at the gate is only boards.")

    def FinishLap(self, arrived):
        suspect = self.case.suspects[self.accused]
        self.phase = "over"
        self.playerControl.locked = True
        self.lapsLeft -= 1
        self.lapsDriven += 1
        margin = self.window - self.elapsed
        if arrived and (self.accused not in self.ghosts or self.elapsed < self.ghosts[self.accused][0]):
            self.ghosts[self.accused] = (self.elapsed, self.recording)
        guilty = self.accused == self.case.killer
        if arrived and margin >= 0 and guilty:
            self.Solve(margin)
            return
        Audio.Music("think")
        Audio.Play("fail", 0.9)
        if self.night:
            self.night["laps"] = self.lapsLeft
        if self.lapsLeft <= 0:
            self.GoCold()
            return
        if arrived and margin >= 0:
            text = "You made it, somehow. But the evidence points at somebody else, and the captain won't sign."
            self.panels.Push(LapFailPanel(self, self.accused, None, text))
        elif arrived:
            over = -margin
            if over < 3:
                text = "So close. Somebody who knew the road could have done it."
            elif over < 6.5:
                text = "A few seconds short. Is there a quicker way across town, or is it the wrong driver?"
            else:
                text = "Not even close. Maybe they are telling the truth."
            self.panels.Push(LapFailPanel(self, self.accused, over, text))
        else:
            self.panels.Push(LapFailPanel(self, self.accused, None, "They would have been here ages ago. Wrong road, or wrong driver?"))

    def Solve(self, margin):
        Audio.Music("silence")
        Audio.Play("win", 1.0)
        self.clock.Hit(0.25)
        self.effects.flash = 1.0
        clean, first = margin >= 2.0, self.lapsDriven == 1
        stars = 1 + first + clean
        notes = [("SOLVED", True), ("FIRST LAP", first), ("2s TO SPARE", clean)]
        key = self.case.key
        if self.night:
            points = 100 + (50 if first else 0) + int(margin * 10) + int(self.leadClock) * 2
            self.night["score"] += points
            self.night["level"] += 1
            self.night["laps"] = min(LAPS, self.lapsLeft + (2 if first else 1))
            Save.nightBest = max(Save.nightBest, self.night["level"])
            Save.nightScore = max(Save.nightScore, self.night["score"])
        else:
            Save.stars[key] = max(Save.stars.get(key, 0), stars)
            Save.best[key] = max(Save.best.get(key, 0.0), round(margin, 1))
        Save.Write()
        self.panels.Push(SolvedPanel(self, self.accused, margin, stars, notes, self.AfterSolved))

    def AfterSolved(self):
        if self.night:
            n = self.night
            self.panels.Push(ChoicePanel("NEXT CASE", AMBER_DARK, [f"Score {n['score']}. Cases closed: {n['level']}.", f"Attempts in hand: {n['laps']}. Every case closed earns one back, two for a first lap."],
                                         [("KEEP DRIVING", self.Reload), ("CLOCK OFF", self.ToMenu)]))
        elif self.case.chase:
            self.panels.Cut(self.SetUpChase)
        else:
            Session.StartCampaign(Session.caseIndex + 1)
            self.panels.Push(ChoicePanel("CASE CLOSED", RED, [f"Next: {CAMPAIGN[Session.caseIndex].title}"], [("NEXT CASE", self.Reload), ("QUIT TO MENU", self.ToMenu)]))

    def GoCold(self):
        killer = self.case.suspects[self.case.killer]
        if self.night:
            n = self.night
            lines = ["No attempts left. Somebody in this city is sleeping soundly.", f"It was {killer.name}, from {PLACES[killer.alibi][0]}.",
                     f"Cases closed: {n['level']}. Score: {n['score']}. Best: {Save.nightScore}."]
            self.panels.Push(ChoicePanel("SHIFT OVER", STEEL, lines, [("ANOTHER SHIFT", self.NewShift), ("QUIT TO MENU", self.ToMenu)]))
        else:
            right = self.accused == self.case.killer
            lines = ["Three attempts, three failures. The captain takes you off it."]
            lines.append("You had the right name. You were just too slow." if right else "And somebody out there is laughing. Look at the clues again.")
            self.panels.Push(ChoicePanel("COLD CASE", STEEL, lines, [("REOPEN THE CASE", self.Reload), ("QUIT TO MENU", self.ToMenu)]))

    # ------------------------------------------------------------------ the last chase
    def SetUpChase(self):
        self.panels.Clear()
        self.phase = "countdown_chase"
        self.traffic.Clear(self.scene)
        self.effects.ResetProps()
        self.messages, self.message = [], None
        if self.runaway:
            self.scene.DeleteEntity(self.runaway.parentEntity)
        self.chaseHits, self.leadClock = 0, float(self.CHASE_TIME)
        position, heading = self._StreetBeside("F6", "F5")
        self.SpawnPlayer("SPECIAL", "YELLOW", position, heading)
        self.car.nerve = 1.0
        ux, uy = math.cos(heading), math.sin(heading)
        self.runaway = CarComponent("CLEANER", "BLACK", heading)
        self.scene.CreateEntity("Mabel", [position[0] + ux * 170, position[1] + uy * 170], [self.runaway])
        self.runner = PathDriver([position, NODES["F5"], NODES["E5"], NODES["D5"], NODES["C5"]])
        self.runnerAt = "C5"
        self.traffic.count = 10
        self.phase = "chase"
        Audio.Music("chase")
        Audio.Play("ignition", 1.0)
        self.Say("You always were my favourite, dear. Do try to keep up.", "MABEL")

    def UpdateChase(self, dt):
        car, position = self.runaway, self.runaway.parentEntity.position
        x, y = self.car.parentEntity.position
        gap = math.dist(position, (x, y))
        car.topScale = 1.14 if gap < 160 else (0.96 if gap < 380 else 0.62)
        self.hitRest = max(0.0, getattr(self, "hitRest", 0.0) - dt)
        if self.runner.done or self.runner.index >= len(self.runner.points) - 1:
            here = self.runnerAt
            options = [n for n in NODES if 900 < math.dist(NODES[n], position) < 2600 and STREETS[n]]
            best = max(random.sample(options, min(6, len(options))), key=lambda n: math.dist(NODES[n], (x, y)))
            nodes, _ = FindRoute(here, best)
            self.runner = PathDriver([position[:]] + RoutePoints(nodes), 1.0)
            self.runnerAt = best
        self.runner.Drive(car, position, dt)
        self.leadClock -= dt
        if self.leadClock <= 0:
            self.phase = "over"
            Audio.Music("think")
            Audio.Play("fail", 0.9)
            self.panels.Push(ChoicePanel("SHE GOT AWAY", STEEL, ["The black car crosses the city line with its lights off.", "The radio clicks. \"Goodnight, dear.\""],
                                         [("CHASE HER AGAIN", lambda: self.panels.Cut(self.SetUpChase)), ("QUIT TO MENU", self.ToMenu)]))

    def HitRunaway(self, force, x, y):
        if self.hitRest > 0 or force < 60:
            return
        self.hitRest = 1.1
        self.chaseHits += 1
        self.effects.Float(f"HIT {self.chaseHits} OF {self.CHASE_HITS}", x, y - 16, AMBER)
        self.car.nerve = min(1, self.car.nerve + 0.3)
        lines = {1: "Mind the paint, dear.", 3: "Eleven years, and you never once checked the switchboard log.", 5: "Oh, you ARE good."}
        if self.chaseHits in lines:
            self.Say(lines[self.chaseHits], "MABEL")
        if self.chaseHits >= self.CHASE_HITS:
            self.phase = "over"
            self.playerControl.locked = True
            Knock(self.runaway, 0, 0, 3)
            self.clock.Hit(0.4)
            self.effects.Shake(14)
            self.effects.flash = 1
            self.effects.Burst(x, y, 90, (AMBER, RED, WHITE, STEEL), 260, 1.2, 4)
            Audio.Music("silence")
            Audio.Play("crash_big", 1)
            Audio.Play("win", 1)
            self.endTimer = 1.8

    # ------------------------------------------------------------------ hits
    def Smashed(self, prop):
        self.car.nerve = min(1, self.car.nerve + 0.05)

    def CarsHit(self, a, b, force, x, y):
        if self.car not in (a, b):
            return
        other = b if a is self.car else a
        self.effects.Burst(x, y, int(6 + force / 14), (AMBER, WHITE, FOG), 80 + force, 0.4, 2, 4)
        self.effects.Shake(force / 26)
        Audio.Play("crash_big" if force > 170 else "crash", min(1, 0.3 + force / 260))
        if force > 110:
            self.clock.Hit(0.05)
        cleaner = other.parentEntity.GetComponent(CleanerComponent)
        if cleaner and force > 70 and cleaner.resting <= 0 and other.spin <= 0:
            cleaner.hits += 1
            cleaner.burning = 0
            Knock(other, 0, 0, 1.5)
            self.car.nerve = min(1, self.car.nerve + 0.35)
            if cleaner.hits % 3 == 0:
                cleaner.resting = 14
                self.effects.Float("KNOCKED OUT", x, y - 16, AMBER)
                self.Say("That will hold them for a while.", "LAPP")
            else:
                self.effects.Float("RAMMED!", x, y - 16, AMBER)
        elif other is self.runaway and self.phase == "chase":
            self.HitRunaway(force, x, y)
        else:
            traffic = other.parentEntity.GetComponent(TrafficComponent)
            if traffic:
                self.traffic.Honk(traffic)
                if force > 150:
                    Knock(other, 0, 0, 0.8)

    # ------------------------------------------------------------------ scene changes
    def Reload(self):
        from game.deadheat.scenes.casescene import CaseScene
        self.panels.Cut(lambda: self.game.LoadScene(CaseScene))

    def NewShift(self):
        Session.StartNight()
        self.Reload()

    def Restart(self):
        if self.night:  # Starting the same case again would hand back the laps already spent.
            Session.StartNight()
        self.Reload()

    def ToMenu(self):
        from game.deadheat.scenes.menuscene import MenuScene
        self.panels.Cut(lambda: self.game.LoadScene(MenuScene))

    # ------------------------------------------------------------------ every frame
    def Update(self, currentScene : Scene):
        if self.panels.panels or self.panels.whenShut:
            self.wasBusy = True
            return
        if self.wasBusy:  # The key that closed a panel must not also open the next one.
            self.wasBusy = False
            return
        dt = self.clock.dt
        if Controls.Back() and self.phase in ("leads", "countdown", "lap", "chase"):
            Audio.Play("paper", 0.6)
            self.panels.Push(PausePanel(self.case.title, "NEW SHIFT" if self.night else "RESTART CASE", self.Restart, self.ToMenu))
            return
        if self.message:
            self.message[2] += dt
            if self.message[2] > 2.2 + len(self.message[1]) * 0.045:
                self.message = None
        elif self.messages:
            self.message = self.messages.pop(0)
            Audio.Play("radio", 0.4)

        if self.phase == "leads":
            self.UpdateLeads(dt)
        elif self.phase == "countdown":
            before = math.ceil(self.countdown)
            self.countdown -= dt
            if math.ceil(self.countdown) != before:
                Audio.Play("beep" if self.countdown > 0 else "go", 0.8)
            if self.countdown <= 0:
                self.phase = "lap"
                self.playerControl.locked = False
        elif self.phase == "lap":
            self.UpdateLap(dt)
        elif self.phase == "chase":
            self.UpdateChase(dt)
        elif self.phase == "over" and self.chaseHits >= self.CHASE_HITS:
            self.endTimer -= dt
            if self.endTimer <= 0:
                self.chaseHits = 0
                Audio.Music("menu")
                self.panels.Cut(lambda: (self.panels.Clear(), self.panels.Push(EndingPanel(self.ToMenu))))

    def UpdateLeads(self, dt):
        self.leadClock -= dt
        if self.leadClock <= 10 and int(self.leadClock) != self.lastTick:
            self.lastTick = int(self.leadClock)
            Audio.Play("clock", 0.6)
        if self.case.cleaner and self.leadClock < self.case.leadTime - 3 and "cleaner" not in self.hinted:
            self.SpawnCleaner()
        if self.leadClock <= 0:
            self.LeadsOver("THE LEADS HAVE GONE COLD. ACCUSE SOMEONE.")
        elif Controls.Notebook():
            Audio.Play("paper", 0.7)
            self.panels.Push(NotebookPanel(self))

    def UpdateLap(self, dt):
        self.elapsed += dt
        position = self.car.parentEntity.position
        if len(self.recording) < self.elapsed * 20:
            self.recording.append((position[0], position[1], self.car.heading))
        ghost = self.ghosts.get(self.accused)
        spot = int(self.elapsed * 20)
        self.world.ghost = (*self.case.suspects[self.accused].driven, *ghost[1][spot]) if ghost and spot < len(ghost[1]) else None
        left = self.window - self.elapsed
        if left < 6 and int(left * 2) != self.lastTick:
            self.lastTick = int(left * 2)
            if left > 0:
                Audio.Play("heart", 0.9)
        if not self.car.air and math.dist(position, NODES[self.stops[self.stopIndex]]) < STOP_RADIUS:
            self.stopIndex += 1
            self.effects.Burst(*position, 30, (AMBER, WHITE, CYAN), 170, 0.6, 3)
            if self.stopIndex >= len(self.stops):
                self.world.ghost = None
                self.FinishLap(True)
                return
            Audio.Play("clue", 0.7)
            self.effects.Float("GOT IT. NOW THE BODY!", position[0], position[1] - 20, CYAN)
        if left < -12:
            self.world.ghost = None
            self.FinishLap(False)

