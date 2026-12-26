import os
import shutil
import subprocess
import sys
from pathlib import Path

import buildsettings

settings = buildsettings.Load()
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

shouldUMEBlock = GetAnswer("Enable ume_block?", settings["webUmeBlock"])
# --serve always runs it in a local server, and --build never does.
getArchive = False if "--serve" in sys.argv else GetAnswer("Archive? (Y for itch.io uploads..., etc)", settings["webArchive"])
buildOnly = "--build" in sys.argv

def ConstructCL():
    cl = [sys.executable, "-m", "pygbag"]
    if shouldUMEBlock == False:
        cl.append("--ume_block")
        cl.append("0")
    if getArchive:
        cl.append("--archive")
    if buildOnly:
        cl.append("--build")
    if settings["name"]:
        cl.append("--title")
        cl.append(settings["name"])
    cl.append("--icon")
    cl.append(settings["icon"])
    cl.append("--port")
    cl.append(str(settings["webPort"]))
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
