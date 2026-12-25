import os
import shutil
import subprocess
import sys
from pathlib import Path

def RunPygbag():
    """Runs pygbag in this process, with downloads that survive a bad connection.

    pygbag's local server downloads the web runtime while the page loads. It never retries, and reports any failure
    as a 404, which leaves the page stuck on "Loading...". So prefer IPv4 (broken IPv6 is common) and retry.
    """
    import runpy, socket, time, urllib.error, urllib.request

    getAddrInfo = socket.getaddrinfo
    def GetAddrInfoIPv4First(*args, **kwargs):
        return sorted(getAddrInfo(*args, **kwargs), key=lambda info: info[0] != socket.AF_INET)
    socket.getaddrinfo = GetAddrInfoIPv4First

    urlRetrieve = urllib.request.urlretrieve
    def UrlRetrieveWithRetries(url, *args, **kwargs):
        attempts = 4
        for attempt in range(1, attempts + 1):
            try:
                return urlRetrieve(url, *args, **kwargs)
            except urllib.error.HTTPError:
                raise # The server answered, so the file really isn't there.
            except OSError as error:
                print(f"Download failed ({attempt}/{attempts}): {url} {error}")
                if attempt == attempts:
                    raise
                time.sleep(0.5 * attempt)
    urllib.request.urlretrieve = UrlRetrieveWithRetries

    runpy.run_module("pygbag", run_name="__main__", alter_sys=True)

if "--runPygbag" in sys.argv: # This script starts itself again with this, see ConstructCL
    sys.argv.remove("--runPygbag")
    RunPygbag()
    sys.exit(0)

def FindPython():
    for venv in ("venv", ".venv"):
        python = Path(venv, "Scripts", "python.exe")
        if python.exists():
            return str(python)
    return sys.executable

skipAll = True if "--skipAll" in sys.argv else False

def GetAnswer(text, default):
    if(skipAll):
        return default

    while True:
        print(text + " (Y/N): ")
        val = input().upper()[0]
        if val == "Y" or val == "N":
            return True if val[0] == "Y" else False
        else:
            print("Invalid answer. Please respond Y or N")

workingDirectory = Path.cwd()
templatePath = str(workingDirectory) + "\\build\\medusaweb.tmpl"

shouldUMEBlock = GetAnswer("Enable ume_block?", True)
getArchive = GetAnswer("Archive? (Y for itch.io uploads..., etc)", False)

def ConstructCL():
    cl = [FindPython(), "build\\buildweb.py", "--runPygbag"]
    if shouldUMEBlock == False:
        cl.append("--ume_block")
        cl.append("0")
    if getArchive:
        cl.append("--archive")
    cl.append("--disable-sound-format-error") # Web builds only support OGG files, but sometimes you have both...
    cl.append("--template") # Web builds only support OGG files, but sometimes you have both...
    cl.append(templatePath) # Web builds only support OGG files, but sometimes you have both...
    cl.append("build\\webtemp\\main.py")
    return cl

if os.path.exists("build\\webtemp"):
    shutil.rmtree("build\\webtemp")
os.mkdir("build\\webtemp")
shutil.copytree("game", "build\\webtemp\\game")
shutil.copytree("engine", "build\\webtemp\\engine")
shutil.copy2("main.py", "build\\webtemp")
shutil.copy2("favicon.png", "build\\webtemp")

cl = ConstructCL()
print(f"Building with: {cl}")
sys.exit(subprocess.run(cl).returncode)