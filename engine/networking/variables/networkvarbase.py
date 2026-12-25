from engine.logging import Log


class NetworkVarBase:
    def __init__(self):
        self._modified = False
        self.hasAuthority = False
        self.prioritizeOwner = False # If true, the server's incoming values wont modify the owner's variable value

        self._hooks = [] # func(self) passes in self
        self._lastReceivedBytes = None


    # Get/Set/Add as intended values
    def Set(self, value, modified=True):
        self._modified = modified
        self.TriggerHooks()
    def Add(self, value, modified=True):
        self._modified = modified
        self.TriggerHooks()
    def Get(self):
        pass


    # Serialized Get/Setters. Used for sending over network
    def SetFromBytes(self, byteValue, modified=True):
        self._modified = modified
        self.TriggerHooks()
        self._lastReceivedBytes = bytes(byteValue)

    def GetAsBytes(self):
        pass

    # Compares against the current value, so a value that was changed locally still gets corrected.
    def AreBytesEqual(self, otherBytes : bytearray):
        return bytes(otherBytes) == bytes(self.GetAsBytes())

    # Whether an incoming value should be applied, isOwner is whether we own the entity this variable is on.
    def ShouldApplyBytes(self, incomingBytes : bytearray, isOwner : bool):
        if not isOwner:
            return not self.AreBytesEqual(incomingBytes)
        if self.prioritizeOwner:
            return False

        # The server keeps sending the old value until it hears about our change, so only accept values that are new
        # from the server, and never replace a change that hasn't been sent yet.
        isNew = bytes(incomingBytes) != self._lastReceivedBytes
        self._lastReceivedBytes = bytes(incomingBytes)
        return isNew and not self._modified and not self.AreBytesEqual(incomingBytes)

    # Ran once per frame by the engine.
    def Tick(self, deltaTime : float):
        pass

    def AddHook(self, func, triggerOnAdd=False):
        self._hooks.append(func)
        if triggerOnAdd:
            func(self)
    def TriggerHooks(self):
        for func in self._hooks:
            func(self)

    def __str__(self):
        return f"{str(type(self))}(value={self.Get()})"