# Runs the scripts in /build as a separate process, so the editor stays usable during a build.
import importlib.util
import os
import subprocess
import sys
import threading
import time
import webbrowser

from engine.logging import Log, LOG_WARNINGS

TARGET_WINDOWS = "Windows"
TARGET_WEB = "Web"
TARGET_CLEAN = "Clean"

LOG_FILE = "build/build.log"
WINDOWS_OUTPUT = "build/WindowsOutput"
WEB_OUTPUT = "build/webtemp/build/web"
REQUIRED_MODULES = {TARGET_WINDOWS: "cx_Freeze", TARGET_WEB: "pygbag"}


class Builder:
    def __init__(self):
        self.target = None # Of the current or last build.
        self.lastLine = ""
        self.isServing = False # The web build is finished, and is being served to the browser.
        self.finishedMessage = None # Set once when a build finishes. (message, whether it worked)
        self._process = None
        self._thread = None
        self._runAfter = False
        self._isCancelled = False
        self._startTime = 0
        self.servedPort = 0
        self._settings = {}

    def IsRunning(self):
        return self._process is not None

    def GetSeconds(self):
        return int(time.time() - self._startTime)

    # Raises ValueError if it can't be started.
    def Start(self, target, settings, run=False):
        if self.IsRunning():
            raise ValueError("Something is already being built")
        module = REQUIRED_MODULES.get(target)
        if module and not importlib.util.find_spec(module):
            raise ValueError(f"{module} isn't installed, run: pip install -r requirements.txt")

        if target == TARGET_WINDOWS:
            arguments = ["build/buildwindows.py", "build"]
        elif target == TARGET_WEB:
            arguments = ["build/buildweb.py", "--skipAll"] + (["--serve"] if run else ["--build"])
        else:
            arguments = ["build/buildclean.py"]

        self.target = target
        self.lastLine = ""
        self.isServing = False
        self.finishedMessage = None
        self._settings = dict(settings)
        self.servedPort = settings["webPort"]
        self._runAfter = run
        self._isCancelled = False
        self._startTime = time.time()
        try:
            self._process = subprocess.Popen([sys.executable] + arguments, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                             stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace",
                                             env={**os.environ, "PYTHONUNBUFFERED": "1", "PYTHONIOENCODING": "utf-8"},
                                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except OSError as error:
            raise ValueError(f"Couldn't start the build: {error}")
        self._thread = threading.Thread(target=self._ReadOutput, args=(self._process,), daemon=True)
        self._thread.start()

    def _ReadOutput(self, process):
        try:
            logFile = open(LOG_FILE, "w", encoding="utf-8")
        except OSError as error: # Keep reading, as the build waits when nobody reads its output.
            Log(f"Couldn't create {LOG_FILE}: {error}", LOG_WARNINGS)
            logFile = None
        for line in process.stdout:
            if logFile:
                logFile.write(line)
                logFile.flush()
            if line.strip():
                self.lastLine = line.strip()
            if self.target == TARGET_WEB and line.startswith("Serving HTTP"):
                self.isServing = True
        if logFile:
            logFile.close()

    # Called every frame.
    def Update(self):
        if not self._process:
            return
        if self.isServing and self._runAfter:
            self._runAfter = False
            webbrowser.open(f"http://localhost:{self.servedPort}")
        if self._process.poll() is None or self._thread.is_alive():
            return

        exitCode, self._process = self._process.returncode, None
        wasServing, self.isServing = self.isServing, False
        if self._isCancelled:
            self.finishedMessage = ("Stopped the web server" if wasServing else f"{self.target} build cancelled", True)
        elif exitCode != 0:
            self.finishedMessage = (f"{self.target} build failed: {self.lastLine}", False)
        elif self.target == TARGET_CLEAN:
            self.finishedMessage = ("Deleted the builds", True)
        else:
            self.finishedMessage = (f"{self.target} build finished in {self.GetSeconds()}s: {self.GetOutputFolder(self.target)}", True)
            if self.target == TARGET_WINDOWS and self._runAfter:
                self._RunWindowsBuild()

    def _RunWindowsBuild(self):
        folder = os.path.abspath(WINDOWS_OUTPUT)
        try:
            subprocess.Popen([os.path.join(folder, self._settings["windowsExecutable"] + ".exe")], cwd=folder)
        except OSError as error:
            self.finishedMessage = (f"Couldn't run the build: {error}", False)

    # Also stops the web server.
    def Cancel(self):
        if not self._process:
            return
        self._isCancelled = True
        if os.name == "nt": # The scripts start processes of their own.
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(self._process.pid)], stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
        else:
            self._process.terminate()

    @staticmethod
    def GetOutputFolder(target):
        return WINDOWS_OUTPUT if target == TARGET_WINDOWS else os.path.dirname(WEB_OUTPUT)
