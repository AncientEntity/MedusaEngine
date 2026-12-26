import queue, socket, time

from engine.constants import NET_CLIENT_SEND_QUEUE_SIZE
from engine.networking.connections.clientconnectionbase import ClientConnectionBase


class ClientConnectionSocket(ClientConnectionBase):
    def __init__(self, ip, port):
        super().__init__()

        self.address = (ip,port)
        self.tcpConnection : socket.socket = None
        self.sendQueue = queue.Queue(NET_CLIENT_SEND_QUEUE_SIZE) # Only used by servers with TCP.
        self.nickname = f"{ip}:{port}"

        self.udpHeartbeat = time.time()

    def Close(self):
        if self.tcpConnection:
            self.tcpConnection.close()
        self.active = False