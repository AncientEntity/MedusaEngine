import queue, threading, time, traceback
from collections import namedtuple

import zmq

from engine.constants import NET_PROCESS_SHUTDOWN, NET_PROCESS_OPEN_SERVER_TRANSPORT, \
    NET_PROCESS_CLOSE_SERVER_TRANSPORT, NET_PROCESS_CONNECT_CLIENT_TRANSPORT, NET_PROCESS_CLOSE_CLIENT_TRANSPORT, \
    NET_PROCESS_CLIENT_SEND_MESSAGE, NET_PROCESS_SERVER_SEND_MESSAGE, NET_CLIENT, NET_PROCESS_RECEIVE_MESSAGE, NET_HOST, \
    NET_SAFE_PROCESS_DELAY, NET_PROCESS_CLIENT_CONNECT, NET_PROCESS_CONNECT_SUCCESS, NET_PROCESS_CONNECT_FAIL, \
    NET_PROCESS_CLIENT_DISCONNECT, NET_USER_DISCONNECTED, NET_PROCESS_DISCONNECT, NET_CONNECTION_LOST, \
    NET_PROCESS_KICK_CLIENT, NET_PROCESS_EVENT_ON_TRANSPORT_OPEN, NET_PROCESS_OPEN_FAIL, NET_TICKRATE
from engine.logging import Log, LOG_NETWORKPROCESS, LOG_WARNINGS
from engine.networking.connections.clientconnectionbase import ClientConnectionBase
from engine.networking.networkclientbase import NetworkClientBase
from engine.networking.networkevent import NetworkEventFromBytes
from engine.networking.networkserverbase import NetworkServerBase


class NetworkProcessMessage:
    def __init__(self, id, data, expiryDelay=None):
        self.id : int = id
        self.data = data
        self.requestMade : float = time.time()
        self.expiryDelay : float = expiryDelay

NetworkUpdateTransport = namedtuple('NetworkUpdateTransport', ['name', 'transport', 'ipandport'])

NetworkSendMessage = namedtuple('NetworkSendMessage', ['transportName', 'target', 'msgBytes', 'ignoreTarget'])

NetworkConnectionStatus = namedtuple('NetworkConnectionStatus', ['referenceId', 'isConnected', 'nickname'])

NetworkDisconnect = namedtuple('NetworkDisconnect', ['reason', 'transportName'])

active = True
networkServer: NetworkServerBase = None
networkClient: NetworkClientBase = None
serverReceiveThread : threading.Thread = None
clientReceiveThread : threading.Thread = None
processSocket = []
connections = {}
context: zmq.Context = zmq.Context()

# zmq sockets are not thread safe, so only the main thread touches processSocket. Any thread can call SendToEngine, which
# queues the message and wakes the main thread to send it.
_engineQueue : queue.Queue = queue.Queue()
_wakeLock = threading.Lock()
_wakeSender : zmq.Socket = None

def SendToEngine(message : NetworkProcessMessage):
    _engineQueue.put(message)
    with _wakeLock:
        try:
            _wakeSender.send(b"", zmq.NOBLOCK)
        except zmq.ZMQError:
            pass # Either wake ups are already pending or we are shutting down.

# Main thread only. Returns the message that couldn't be sent yet (if any), it should be passed back in on the next call.
def _FlushToEngine(unsentMessage):
    while True:
        if unsentMessage is None:
            try:
                unsentMessage = _engineQueue.get_nowait()
            except queue.Empty:
                return None
        try:
            processSocket.send_pyobj(unsentMessage, zmq.NOBLOCK)
        except zmq.Again:
            return unsentMessage # Engine isn't keeping up, retry later rather than blocking.
        unsentMessage = None

def NetworkProcessMain(portUsed : int):
    global active, processSocket, _wakeSender
    #todo log files should have a different prefix set like log-net-* right now 2 files are generated.
    Log("Network Process Main Started", LOG_NETWORKPROCESS)

    wakeReceiver = context.socket(zmq.PULL)
    wakeReceiver.bind("inproc://networkprocesswake")
    _wakeSender = context.socket(zmq.PUSH)
    _wakeSender.connect("inproc://networkprocesswake")

    processSocket = context.socket(zmq.PAIR)
    processSocket.connect(f"tcp://localhost:{portUsed}")
    processSocket.send(b"ack")

    poller = zmq.Poller()
    poller.register(processSocket, zmq.POLLIN)
    poller.register(wakeReceiver, zmq.POLLIN)

    pollTimeout = round((1.0 / NET_TICKRATE) * 1000)
    unsentMessage = None

    active = True
    while active:
        unsentMessage = _FlushToEngine(unsentMessage)

        readySockets = dict(poller.poll(pollTimeout))
        if wakeReceiver in readySockets:
            try:
                while True:
                    wakeReceiver.recv(zmq.NOBLOCK)
            except zmq.Again:
                pass
        if processSocket not in readySockets:
            continue

        # One bad message (ie a client that just left) must not take down networking for everyone.
        try:
            HandleProcessMessage(processSocket.recv_pyobj())
        except Exception:
            Log(f"Network process failed to handle a message:\n{traceback.format_exc()}", LOG_WARNINGS)

    processSocket.close()

def HandleProcessMessage(nextMessage : NetworkProcessMessage):
    global active

    processDelay = time.time() - nextMessage.requestMade
    if nextMessage.expiryDelay and processDelay > nextMessage.expiryDelay:
        Log(f"Dropped stale message. {processDelay}, {nextMessage.expiryDelay}", LOG_NETWORKPROCESS)
        return
    if processDelay > NET_SAFE_PROCESS_DELAY:
        Log(f"Warning process delay above safe constant. Process Delay: {processDelay}", LOG_NETWORKPROCESS)

    if nextMessage.id == NET_PROCESS_SHUTDOWN:
        active = False

        if networkServer:
            for layer in list(networkServer.transportHandlers.keys()):
                networkServer.Close(layer)
        if networkClient:
            for layer in list(networkClient.transportHandlers.keys()):
                networkClient.Close(layer)

        processSocket.close()
        Log("Network Process Main Shutdown", LOG_NETWORKPROCESS)
        exit(0)

    # open close server transport
    elif nextMessage.id == NET_PROCESS_OPEN_SERVER_TRANSPORT:
        OpenServerTransport(nextMessage)
    elif nextMessage.id == NET_PROCESS_CLOSE_SERVER_TRANSPORT:
        CloseServerTransport(nextMessage)

    # connect / close client transport
    elif nextMessage.id == NET_PROCESS_CONNECT_CLIENT_TRANSPORT:
        ConnectClientTransport(nextMessage)
    elif nextMessage.id == NET_PROCESS_CLOSE_CLIENT_TRANSPORT:
        CloseClientTransport(nextMessage)

    # server kick user
    elif nextMessage.id == NET_PROCESS_KICK_CLIENT:
        connection = connections.get(nextMessage.data)
        if not connection or not networkServer:
            return

        for layer in list(networkServer.transportHandlers.values()):
            layer.Kick(connection)
        NetworkClientDisconnect(connection)
        Log(f"Client {nextMessage.data} kicked")

    # send messages
    elif nextMessage.id == NET_PROCESS_CLIENT_SEND_MESSAGE:
        sendMessageInfo : NetworkSendMessage = nextMessage.data
        if not networkClient or sendMessageInfo.transportName not in networkClient.transportHandlers:
            Log(f"No transport handler called {sendMessageInfo.transportName} for client", LOG_NETWORKPROCESS)
            return

        try:
            networkClient.Send(sendMessageInfo.msgBytes, sendMessageInfo.transportName)
        except Exception as e:
            Log(f"Networking connection lost: {e}", LOG_NETWORKPROCESS)
            CloseClientTransport(NetworkProcessMessage(NET_PROCESS_CLOSE_CLIENT_TRANSPORT,
                                                       NetworkUpdateTransport(sendMessageInfo.transportName, None, None)), e)

    elif nextMessage.id == NET_PROCESS_SERVER_SEND_MESSAGE:
        sendMessageInfo : NetworkSendMessage = nextMessage.data
        if not networkServer or sendMessageInfo.transportName not in networkServer.transportHandlers:
            Log(f"No transport handler called {sendMessageInfo.transportName} for server", LOG_NETWORKPROCESS)
            return

        if sendMessageInfo.target is None: # Client ids start at 0, so don't just check truthiness.
            networkServer.SendAll(sendMessageInfo.msgBytes, sendMessageInfo.transportName, [sendMessageInfo.ignoreTarget])
            return

        connection = connections.get(sendMessageInfo.target)
        if not connection:
            Log(f"Client {sendMessageInfo.target} left before a message could be sent to it", LOG_NETWORKPROCESS)
            return
        try:
            networkServer.Send(sendMessageInfo.msgBytes, connection, sendMessageInfo.transportName)
        except Exception as e:
            Log(f"Error sending to client {sendMessageInfo.target}, possibly disconnected? {e}", LOG_NETWORKPROCESS)
    else:
        Log(f"Networking Unknown message type received: {nextMessage.id}", LOG_NETWORKPROCESS)

def OpenServerTransport(nextMessage : NetworkProcessMessage):
    global networkServer, serverReceiveThread
    openTransportInfo: NetworkUpdateTransport = nextMessage.data
    if not networkServer:
        networkServer = NetworkServerBase()
    # Hooks go on before opening, otherwise a client could connect without us hearing about it.
    transport = openTransportInfo.transport()
    transport.onClientConnect.append(NetworkClientConnect)
    transport.onClientDisconnect.append(NetworkClientDisconnect)
    try:
        networkServer.Open(openTransportInfo.name, transport, openTransportInfo.ipandport)
    except Exception as e:
        Log(f"Failed to open server transport {openTransportInfo.name} on ipandport={openTransportInfo.ipandport}: {e}",
            LOG_WARNINGS)
        SendToEngine(NetworkProcessMessage(NET_PROCESS_OPEN_FAIL, openTransportInfo.name))
        return
    Log(f"STransport Opened {openTransportInfo.name} on ipandport={openTransportInfo.ipandport}", LOG_NETWORKPROCESS)
    if not serverReceiveThread or not serverReceiveThread.is_alive():
        serverReceiveThread = threading.Thread(target=NetworkProcessServerRecvThread, args=(), daemon=True)
        serverReceiveThread.start()
    SendToEngine(NetworkProcessMessage(NET_PROCESS_EVENT_ON_TRANSPORT_OPEN, openTransportInfo.name))
def CloseServerTransport(nextMessage : NetworkProcessMessage):
    global networkServer
    if not networkServer:
        Log(f"Network Server doesnt exist while trying to close server transport {nextMessage.data}",
            LOG_NETWORKPROCESS)
        return
    closeTransportInfo: NetworkUpdateTransport = nextMessage.data
    if closeTransportInfo.name not in networkServer.transportHandlers:
        Log(f"STransport doesnt exist while trying to close transport {nextMessage.data}", LOG_NETWORKPROCESS)
        return
    networkServer.Close(closeTransportInfo.name)
    Log(f"STransport Closed {closeTransportInfo.name} on ipandport={closeTransportInfo.ipandport}", LOG_NETWORKPROCESS)

def ConnectClientTransport(nextMessage : NetworkProcessMessage):
    global networkClient, clientReceiveThread
    openTransportInfo: NetworkUpdateTransport = nextMessage.data
    if not networkClient:
        networkClient = NetworkClientBase()
    try:
        networkClient.Connect(openTransportInfo.name, openTransportInfo.transport(), openTransportInfo.ipandport)
    except Exception:
        Log(f"Failed to open transport {openTransportInfo.name} on ipandport={openTransportInfo.ipandport}",
            LOG_NETWORKPROCESS)
        SendToEngine(NetworkProcessMessage(NET_PROCESS_CONNECT_FAIL, nextMessage.data))
        networkClient.Close(openTransportInfo.name)
        return

    networkClient.transportHandlers[openTransportInfo.name].onDisconnect.append(NetworkConnectionLost(openTransportInfo.name))
    SendToEngine(NetworkProcessMessage(NET_PROCESS_CONNECT_SUCCESS, nextMessage.data))
    if not clientReceiveThread or not clientReceiveThread.is_alive():
        clientReceiveThread = threading.Thread(target=NetworkProcessClientRecvThread, args=(), daemon=True)
        clientReceiveThread.start()
    Log(f"Transport Opened {openTransportInfo.name} on ipandport={openTransportInfo.ipandport}", LOG_NETWORKPROCESS)
def CloseClientTransport(nextMessage : NetworkProcessMessage, disconnectReason=NET_USER_DISCONNECTED):
    global networkClient
    if not networkClient:
        Log(f"CNetwork Server doesnt exist while trying to close server transport {nextMessage.data}",
            LOG_NETWORKPROCESS)
        return
    closeTransportInfo: NetworkUpdateTransport = nextMessage.data
    if closeTransportInfo.name not in networkClient.transportHandlers:
        Log(f"CTransport doesnt exist while trying to close transport {nextMessage.data}", LOG_NETWORKPROCESS)
        return
    networkClient.Close(closeTransportInfo.name)
    SendToEngine(NetworkProcessMessage(NET_PROCESS_DISCONNECT, NetworkDisconnect(disconnectReason,
                                                                                                    closeTransportInfo.name)))

def NetworkClientConnect(connection : ClientConnectionBase):
    global connections
    connections[connection.referenceId] = connection
    SendToEngine(NetworkProcessMessage(NET_PROCESS_CLIENT_CONNECT,
                                                   NetworkConnectionStatus(connection.referenceId,
                                                                           True, connection.nickname)))
    Log(f"New client connection: {connection.referenceId}", LOG_NETWORKPROCESS)
def NetworkClientDisconnect(connection : ClientConnectionBase):
    global connections
    if connections.pop(connection.referenceId, None) is None:
        return # Already handled, ie kicked and then the transport noticed the closed socket.
    SendToEngine(NetworkProcessMessage(NET_PROCESS_CLIENT_DISCONNECT,
                                                   NetworkConnectionStatus(connection.referenceId,
                                                                           False, connection.nickname)))
    Log(f"Client disconnected: {connection.referenceId}", LOG_NETWORKPROCESS)

def NetworkConnectionLost(transportName : str):
    def _ConnectionLost():
        CloseClientTransport(NetworkProcessMessage(NET_PROCESS_CLOSE_CLIENT_TRANSPORT,
                                                   NetworkUpdateTransport(transportName, None, None)),
                             NET_CONNECTION_LOST)
        SendToEngine(NetworkProcessMessage(NET_PROCESS_DISCONNECT, NetworkDisconnect(NET_CONNECTION_LOST,
                                                                                                 transportName)))

    return _ConnectionLost

# Gets created when networkServer is created and remains till networkServer is gone
# Usually gets removed when server is stopped.
def NetworkProcessServerRecvThread():
    global networkServer

    Log("NetworkProcessServerRecvThread Started", LOG_NETWORKPROCESS)
    while networkServer:
        nextMessageBytes = networkServer.GetNextMessage()
        if nextMessageBytes:
            nextMessage = NetworkEventFromBytes(nextMessageBytes[0])
            nextMessage.processAs = NET_HOST
            nextMessage.sender = nextMessageBytes[1].referenceId

            SendToEngine(NetworkProcessMessage(NET_PROCESS_RECEIVE_MESSAGE, nextMessage))
    Log("NetworkProcessServerRecvThread Ended", LOG_NETWORKPROCESS)


# Gets created when networkClient is created and exists while it does.
# usually this will remain till end of program...
def NetworkProcessClientRecvThread():
    global networkClient

    Log("NetworkProcessClientRecvThread Started", LOG_NETWORKPROCESS)
    while networkClient:
        nextMessageBytes = networkClient.GetNextMessage()
        if nextMessageBytes:
            nextMessage = NetworkEventFromBytes(nextMessageBytes[0])
            nextMessage.processAs = NET_CLIENT
            SendToEngine(NetworkProcessMessage(NET_PROCESS_RECEIVE_MESSAGE, nextMessage))
    Log("NetworkProcessClientRecvThread Ended", LOG_NETWORKPROCESS)
