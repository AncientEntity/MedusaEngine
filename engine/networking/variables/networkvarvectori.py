from engine.networking.variables.networkvarvector import NetworkVarVector, WrappedList
from engine.tools.math import Distance, MoveTowards

class NetworkVarVectorInterpolate(NetworkVarVector):
    def __init__(self, defaultValue=[0,0]):
        super().__init__(defaultValue)

        self.interpolateSpeed = 0.45
        self.interpolateMaxDistance = 50
        self.interpolateMinDistance = 5
        self._interpolatePosition = list(defaultValue)

        self.minByteChangeDifference = None

    def Set(self, value : list, modified=True):
        super().Set(value, modified)
        self._interpolatePosition = self.value[:]

    # Reading never moves the interpolation, only Tick does.
    def Get(self):
        currentValue = self.value if self.hasAuthority else self._interpolatePosition
        return WrappedList(currentValue, currentValue, self)

    def Tick(self, deltaTime : float):
        if self.hasAuthority:
            return

        distance = Distance(self._interpolatePosition, self.value)
        if distance > self.interpolateMaxDistance:
            self._interpolatePosition = self.value[:]
            return

        step = self.interpolateSpeed * deltaTime * max(distance, self.interpolateMinDistance)
        self._interpolatePosition = MoveTowards(self._interpolatePosition, self.value, step)

if __name__ == '__main__':
    t = NetworkVarVectorInterpolate()
    t.Set([-2.100,5.0,-2.9])
    s = t.GetAsBytes()
    print(s)
    t.SetFromBytes(s)
    print(t.value)