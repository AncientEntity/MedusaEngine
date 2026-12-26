---
name: medusa-multiplayer
description: Multiplayer in MedusaEngine - hosting and connecting, NetworkEntity ownership, NetInstantiate, NetworkVar replication, @RPC functions, networked input and connection hooks. Use when adding or debugging anything that must sync between server and clients, including spawning, player state, RPCs, joins and disconnects, or a dedicated headless server.
---

# Multiplayer

Client/server. The game loop talks to a separate network process, and 25 times a second (`NET_TICKRATE`) each side sends a snapshot of entities, queued RPCs and input. The server sends every networked entity; a client sends only changes to entities it owns. Web builds have no multiplayer.

Working example: `game/systems/playersystem.py`.

## Who am I?

`NetworkState` (`engine.networking.networkstate`) is global:

| State | `NetworkState.identity` | `clientId` |
|---|---|---|
| Offline | `NET_NONE` (0) | -1 |
| Dedicated server | `NET_HOST` | -1 |
| Client | `NET_CLIENT` | 0 or higher, once connected |
| Listen server (host that also plays) | `NET_HOST \| NET_CLIENT` | 0 or higher, once connected |

`identity` is a set of flags, so test it with `&`: `if NetworkState.identity & NET_HOST:`.

## Hosting and connecting

From a system:

```python
self.game.NetworkHostStart("0.0.0.0", 25565)
self.game.NetworkClientConnect("127.0.0.1", 25565)   # on the host too, for a listen server
self.game.NetworkClientDisconnect()
self.game.NetworkHostStop()
self.game.NetworkServerKick(clientId)
```

The transport is set by `transportClass` in the `Game` subclass. TCP is the default; the UDP one is marked experimental.

**Scenes are not synced.** Every machine must load the same scene itself, and `LoadScene` on the server does not move clients. Use an RPC for that.

## Connection hooks

These are dicts on `NetworkState`. Use a unique string key, and note that reusing a key replaces the old hook.

| Hook | Runs on | Arguments |
|---|---|---|
| `serverOnTransportOpen` / `serverOnTransportOpenFail` | server | `transportName` |
| `onClientConnect` / `onClientDisconnect` | server | `clientId` |
| `onConnectSuccess` | client | none |
| `onConnectFail` | client | one: the connection info (the comment in the code says none) |
| `onDisconnect` | client | `reason, transportName` |

- Hooks outlive scenes. Add them in `OnEnable` and remove them in `OnDisable` (`NetworkState.onDisconnect.pop("mykey", None)`), unless the next scene reuses the key.
- `onDisconnect` can fire **twice** for one lost connection, so make it safe to run again.
- After a lost or failed connection, `identity` still contains `NET_CLIENT`. Call `self.game.NetworkClientDisconnect()` to return to offline.

## Spawning and ownership

```python
assets.NetInstantiate("skeleton", self.currentScene, position=[x, y])   # owned by the caller
```

- Only entities made with `NetInstantiate` replicate. `Instantiate` is local to one machine.
- Every machine builds the entity by running the **same prefab function**, so the prefab must be registered everywhere. Random values chosen inside it differ per machine; put anything that must match in a network variable.
- Whoever calls it owns the entity, unless you pass `ownerId`. Clients spawn their own player in `onConnectSuccess`; the server should spawn enemies and shared objects.
- The server rejects a client's attempt to create, change or delete entities it doesn't own.
- Check ownership with `entity.HasAuthority()`. Plain `Entity` objects don't have that method, so use `isinstance(entity, NetworkEntity)` first in code that also handles local entities.
- Delete with `scene.DeleteEntity(entity)`, as the owner or on the server. When a client leaves, the server must delete its entities, in `onClientDisconnect`.

## Network variables

Make one an attribute of a component and it replicates:

```python
class HealthComponent(Component):
    def __init__(self):
        super().__init__()
        self.health = NetworkVarInt(100)

health.health.Get()
health.health.Set(50)
health.health.Add(-10)
health.health.AddHook(lambda var: print(var.Get()), triggerOnAdd=True)
```

- Types, in `engine/networking/variables/`: `NetworkVarInt`, `NetworkVarFloat`, `NetworkVarVector` (floats, at least 2 values), `NetworkVarVectorInterpolate` (smoothed on machines that don't own it). There is no string or bool type: use an int, or send text by RPC.
- Always change them through `Set`/`Add`. Don't assign over the attribute (`health.health = 50`) or edit `.value`; neither is marked as changed.
- Hooks run on local changes and on received ones. Use them for visuals such as tint or sound.
- Only the owner or the server should call `Set`. Changes a client makes to someone else's entity are never sent, and get corrected.
- An owning client can write any variable on its own entity, health included. For values that must not be cheated, put them on a server-owned entity.
- `position` and physics `velocity` already replicate and have `prioritizeOwner = True`: **the owner ignores the server's values**. For the server to teleport a player, send that client an RPC and have it move itself.
- On entities you don't own, `position` is smoothed. Use `entity.get_exact_position()` for the latest received value.
- To add a type, subclass `NetworkVarBase` and implement `Set`, `Add`, `Get`, `SetFromBytes` and `GetAsBytes`. Update your value before calling `super()`, because that triggers the hooks.

## RPCs

Methods on an `EntitySystem`, from `engine.networking.rpc`:

```python
@RPC(serverAuthorityRequired=False, targetCallers=NET_HOST)
def RequestSpawn(self, ownerId, x, y):
    assets.NetInstantiate("skeleton", self.currentScene, position=[x, y])

@RPC(targetCallers=NET_CLIENT)
def ShowMessage(self, text):
    ...

self.RequestSpawn(NetworkState.clientId, 10, 20)   # call it normally
```

| `targetCallers` | Body runs on |
|---|---|
| `NET_HOST` | The server |
| `NET_CLIENT` | Every client, including the caller if it is one |
| `NET_ALL` (default) | Everyone |
| `NET_HOST \| NET_CALLER`, etc. | The server, plus whoever called it |

- Always write the brackets: `@RPC()`, never bare `@RPC`.
- `serverAuthorityRequired` defaults to `True`, meaning the server refuses calls from clients. Set it to `False` for anything a client calls. A refused call may still have run on the calling client.
- Arguments are sent as JSON and must be **positional**. Tuples arrive as lists. Pass IDs, not entities or components: `scene.networkedEntities.get(entityId)` finds the entity again.
- Return values are lost.
- To reach one client, pass its ID and return early on the others: `if clientId != NetworkState.clientId: return`.
- The system must be in the receiving machine's scene, or the call is dropped with a warning. A headless server drops systems with `removeOnHeadless`, so don't put `NET_HOST` RPCs in those.
- Client arguments can't be trusted, including an `ownerId` they pass. Validate on the server.
- RPCs are for events. Clients who join later never see past ones, so lasting state belongs in network variables.
- Offline, the function just runs locally, so the same code works in single player.

## Input

`Input.ActionPressed/ActionDown/ActionUp(name, clientId)` reads another machine's actions, so a server can simulate players from input. Only `Game.inputActions` are sent, not raw keys or the mouse. Every machine needs the same action list.

For owner-driven movement (what this game does):

```python
if player.parentEntity.ownerId == NetworkState.clientId or not NetworkState.identity:
    self.PlayerMovement(player)
```

## Testing

1. In one terminal, `python main.py headless`. `PlayerSystem` starts hosting on port 25565.
2. In another, `python main.py`, then press `]` to connect. `[` hosts from a windowed game, and `\` disconnects.
3. Test with **two** clients, since ownership bugs often don't show with one. Also test joining late and closing a client abruptly.

Logs go to `logging/`, one file per process. `LOG_LEVEL` in `engine/logging.py` hides `LOG_NETWORKPROCESS` messages by default. For an on-screen view, add a `DebugSystem` and a `DebugComponent` with a collector from `engine/debug/debugcollector/`.
