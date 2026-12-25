"""Run a scenario file on a real server and clients on this computer. See SKILL.md for usage."""
import argparse
import os
import socket
import subprocess
import sys
import threading
import time
import traceback
from pathlib import Path

import harness


def RunRole(scenarioPath, role, port, seconds):
    sys.argv = [sys.argv[0], "headless"]
    harness.Setup()
    os.environ["MEDUSA_ROLE"] = role

    import importlib.util
    from engine.game import Game
    from engine.networking.networkstate import NetworkState
    spec = importlib.util.spec_from_file_location("scenario", scenarioPath)
    scenario = importlib.util.module_from_spec(spec)
    sys.modules["scenario"] = scenario
    spec.loader.exec_module(scenario)

    game = Game()
    game.startingScene = scenario.startingScene
    NetworkState.serverOnTransportOpen["nettest"] = lambda transportName: print("READY", flush=True)
    startTime = time.time()

    def OnFrame(engine, frame):
        if frame == 1:  # The scene is loaded during frame 0.
            if role == "host":
                engine.NetworkHostStart("127.0.0.1", port)
            else:
                engine.NetworkClientConnect("127.0.0.1", port)
        if time.time() - startTime <= seconds:
            return False
        print("DONE", flush=True)
        return True

    try:
        harness.RunEngine(game, OnFrame)
    except Exception:
        traceback.print_exc()
        print("CHECK FAIL crashed", flush=True)
        sys.exit(1)


def Main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", nargs="?", default=str(Path(__file__).with_name("example_scenario.py")))
    parser.add_argument("--clients", type=int, default=2)
    parser.add_argument("--seconds", type=float, default=8, help="how long each client runs")
    parser.add_argument("--verbose", action="store_true", help="also show engine logs")
    parser.add_argument("--role", nargs=2, help=argparse.SUPPRESS)
    args = parser.parse_args()
    scenario = str(Path(args.scenario).resolve())

    if args.role:
        RunRole(scenario, args.role[0], int(args.role[1]), args.seconds)
        return

    with socket.socket() as s:  # Pick a free port.
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]

    results, ready, readers, processes = [], threading.Event(), [], []

    def Start(role, seconds):
        process = subprocess.Popen([sys.executable, "-u", __file__, scenario, "--seconds", str(seconds),
                                    "--role", role, str(port)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                   text=True, encoding="utf-8", errors="replace")
        processes.append(process)

        def Read():
            done = False  # Closing sockets makes the engine print errors that don't matter.
            for line in process.stdout:
                line = line.rstrip()
                if line == "READY":
                    ready.set()
                elif line.startswith("CHECK "):
                    results.append((role, line))
                elif line == "DONE":
                    done = True
                if args.verbose or not done and not line.startswith(("[Logging]", "[NET]", "[NETPROCESS]", "pygame-ce", "READY")):
                    print(f"{role}: {line}", flush=True)
        reader = threading.Thread(target=Read, daemon=True)
        reader.start()
        readers.append(reader)

    try:
        # The server outlives the clients, so they never see it disappear.
        Start("host", args.seconds + 5)
        deadline = time.time() + 20
        while not ready.wait(0.2) and processes[0].poll() is None and time.time() < deadline:
            pass
        if not ready.is_set():
            readers[0].join(2)
            print("NETTEST FAILED: the server never started")
            sys.exit(1)
        for i in range(args.clients):
            Start(f"client{i + 1}", args.seconds)
        for process in processes:
            try:
                process.wait(args.seconds + 30)
            except subprocess.TimeoutExpired:
                results.append((process.args[-2], "CHECK FAIL hung"))
                print(f"{process.args[-2]}: CHECK FAIL hung")
        for reader in readers:
            reader.join(5)
    finally:
        for process in processes:
            if process.poll() is None:
                process.kill()

    failed = [r for r in results if r[1].startswith("CHECK FAIL")]
    silent = [role for role in ["host"] + [f"client{i + 1}" for i in range(args.clients)]
              if role not in [r[0] for r in results]]
    if failed or silent:
        print(f"NETTEST FAILED: {len(failed)} failed checks, no checks from: {silent or 'none'}")
        sys.exit(1)
    print(f"NETTEST OK: {len(results)} checks passed")


if __name__ == "__main__":
    Main()
