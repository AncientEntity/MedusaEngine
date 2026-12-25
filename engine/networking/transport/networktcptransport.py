import queue
import socket
import threading
import time
import select

from engine.constants import NET_MAX_MESSAGE_SIZE
from engine.logging import Log, LOG_WARNINGS, LOG_ERRORS
from engine.networking.connections.clientconnectionbase import ClientConnectionBase
from engine.networking.connections.clientconnectionsocket import ClientConnectionSocket
from engine.networking.transport.networktransportbase import NetworkTransportBase


class NetworkTCPTransport(NetworkTransportBase):
    def __init__(self):
        super().__init__()
        self._socket : socket.socket = None

        self._messageQueue = []
        self._queueLock : threading.Lock = threading.Lock()
        self._messagesAvailable = threading.Semaphore(0)

        self.clientReceiveThread = None


    def Open(self, ip: str, port: int, listenCount=10) -> None:
        if self._socket:
            Log("Socket already exists.", LOG_WARNINGS)
            return

        self._socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            self._socket.bind((ip,port))
            self._socket.listen(listenCount)
        except OSError:
            self._socket.close()
            self._socket = None
            raise
        self.active = True

        acceptThread = threading.Thread(target=self.ThreadAccept, daemon=True)
        acceptThread.name = "SNetThreadAccept"
        acceptThread.start()

    def Connect(self, targetServer : (str, int)):
        if self._socket:
            Log("Socket already exists.", LOG_WARNINGS)
            return
        self._socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._socket.connect(targetServer)
        self.active = True

        self.clientReceiveThread = threading.Thread(target=self.ThreadReceiveClient, daemon=True)
        self.clientReceiveThread.start()

    def Close(self):
        if not self._socket:
            Log("Socket doesnt exist.", LOG_ERRORS)
            return

        self.active = False

        self._socket.close()
        self._socket = None

        connection : ClientConnectionSocket
        for connection in self.clientConnections:
            connection.Close()

    def Kick(self, clientConnection : ClientConnectionBase):
        if clientConnection in self.clientConnections:
            clientConnection.Close()

    def Send(self, message, clientConnection : ClientConnectionSocket) -> None:
        if clientConnection:
            # Sent by ThreadSendListener, so a client that is slow to read can't hold up everyone else.
            try:
                clientConnection.sendQueue.put_nowait(len(message).to_bytes(4, byteorder='big')+message)
            except queue.Full:
                Log(f"Client {clientConnection.referenceId} is too far behind, disconnecting it.", LOG_WARNINGS)
                self._shutdown_connection(clientConnection)
        else:
            self._socket.sendall(len(message).to_bytes(4, byteorder='big')+message) # Probably client not server
            #self._socket.send(message) # Probably client not server

    def ThreadAccept(self):
        while self.active:
            try:
                c, addr = self._socket.accept()
            except Exception as e:
                if not self.active:
                    return
                else:
                    raise e
            clientConnection = ClientConnectionSocket(*addr)
            clientConnection.tcpConnection = c
            self.clientConnections.append(clientConnection)
            self.CallHook(self.onClientConnect, (clientConnection,))
            receiveThread = threading.Thread(target=self.ThreadReceiveListener, args=(clientConnection,), daemon=True)
            receiveThread.start()
            sendThread = threading.Thread(target=self.ThreadSendListener, args=(clientConnection,), daemon=True)
            sendThread.start()

    def ThreadSendListener(self, connection : ClientConnectionSocket) -> None:
        while connection.active:
            try:
                message = connection.sendQueue.get(timeout=1.0)
            except queue.Empty:
                continue # Recheck if the connection is still active.
            try:
                connection.tcpConnection.sendall(message)
            except OSError:
                self._shutdown_connection(connection)
                return

    # Makes ThreadReceiveListener fail, which then handles the disconnect in one place.
    def _shutdown_connection(self, connection : ClientConnectionSocket) -> None:
        try:
            connection.tcpConnection.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass # Already closed

    def ThreadReceiveListener(self, connection : ClientConnectionSocket) -> None:
        while connection.active:
            try:
                messageSize = int.from_bytes(self._safe_socket_recv(connection.tcpConnection, 4),byteorder='big')
                if messageSize > NET_MAX_MESSAGE_SIZE:
                    raise ConnectionError(f"Message too large: {messageSize}")
                message = self._safe_socket_recv(connection.tcpConnection, messageSize)
            except Exception:
                Log(f"Error receiving from client: {connection.referenceId}, assuming disconnect.")
                if connection.active:
                    self.CallHook(self.onClientDisconnect, (connection,))
                connection.Close()
                if connection in self.clientConnections:
                    self.clientConnections.remove(connection)
                return
            self._queueLock.acquire()
            self._messageQueue.append((message, connection))
            self._queueLock.release()
            self._messagesAvailable.release()

    def ThreadReceiveClient(self):
        while self._socket:
            try:
                messageSize = int.from_bytes(self._safe_socket_recv(self._socket, 4),byteorder='big')
                message = self._safe_socket_recv(self._socket, messageSize)
            except Exception as e:
                Log(f"Error receiving from server, assuming connection lost. {e}")
                if self._socket:
                    self.CallHook(self.onDisconnect, ())
                return
            self._queueLock.acquire()
            self._messageQueue.append((message, None))
            self._queueLock.release()
            self._messagesAvailable.release()

    def _safe_socket_recv(self, socket, size):
        buffer = bytearray()
        while len(buffer) < size:
            ready, _, _ = select.select([socket], [], [], 0.15)
            if ready:
                chunk = socket.recv(size - len(buffer))
                if not chunk:
                    raise ConnectionError("Socket closed")
                buffer += chunk
        return buffer

    def Receive(self, buffer=2048):
        self._messagesAvailable.acquire()
        if not self.active:
            return None

        self._queueLock.acquire()
        message = self._messageQueue.pop(0)
        self._queueLock.release()
        return message