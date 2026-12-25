from engine.constants import NET_NONE


class NetworkState:
    identity = NET_NONE
    clientId = -1

    # Server Events
    serverOnTransportOpen = {} #func(transportName : str)
    serverOnTransportOpenFail = {} #func(transportName : str)
    onClientConnect = {} #func(clientId : int)
    onClientDisconnect = {} #func(clientId : int)

    # Client Events
    onConnectSuccess = {} #func()
    onConnectFail = {} # func()
    onDisconnect = {} # func(reason : str, transportName : str)

    # RPCs
    rpcQueue = []

    @staticmethod
    def TriggerHook(hookList, args):
        if isinstance(hookList, dict):
            hookList = list(hookList.values())
        for hook in hookList:
            hook(*args)