from cx_Freeze import setup,Executable
import os, shutil, struct, sys

import buildsettings

settings = buildsettings.Load()

# Scene files refer to components and systems by name, so cx_Freeze can't find those by looking at the imports.
def FindModules(directory):
    modules = []
    for root, dirs, files in os.walk(directory):
        for file in files:
            if file.endswith(".py"):
                modules.append(os.path.join(root, file)[:-3].replace(os.sep, "."))
    return modules

# Windows needs an .ico file, which can simply contain a .png file.
def CreateIcon(pngPath, icoPath):
    with open(pngPath, "rb") as pngFile:
        png = pngFile.read()
    width, height = struct.unpack(">II", png[16:24])
    if png[:8] != b"\x89PNG\r\n\x1a\n" or width > 256 or height > 256:
        print(f"Building without an icon, {pngPath} should be a .png of at most 256x256")
        return None
    with open(icoPath, "wb") as icoFile: # A size of 256 is stored as 0.
        icoFile.write(struct.pack("<HHHBBBBHHII", 0, 1, 1, width % 256, height % 256, 0, 0, 1, 32, len(png), 22) + png)
    return icoPath

build_options = {"include_files" : ["engine","game"],
                 "path" : [os.getcwd()] + sys.path, # Scripts only search their own folder (build) by default.
                 "includes" : FindModules(os.path.join("engine","components")) + FindModules(os.path.join("engine","systems")) + FindModules("game"),
                 "build_exe" : "build/WindowsOutput"}

setup(name = settings["name"] or "Unnamed MedusaEngine Game",
      version = settings["version"],
      description = settings["description"] or settings["name"],
      options = {"build_exe" : build_options},
      executables=[Executable("main.py", base="console" if settings["windowsConsole"] else "GUI",
                              target_name=settings["windowsExecutable"] + ".exe",
                              icon=CreateIcon(settings["icon"], "build/icon.ico"))])

def RemoveFiles(directory):
    # Remove Source Files
    for root, dirs, files in os.walk(directory):
        for file in files:
            if file.endswith(".py") or file.endswith(".pyc"):
                os.remove(os.path.join(root,file))
                print(f"Removed Source File: {file}")

    # Remove Empty Folders
    for root, dirs, files in os.walk(directory, topdown=False):
        for dir in dirs:
            joinedPath = os.path.join(root,dir)
            if not os.listdir(joinedPath):
                shutil.rmtree(joinedPath)
                print(f"Removed Empty Folder: {joinedPath}")

RemoveFiles("build/WindowsOutput/engine")
RemoveFiles("build/WindowsOutput/game")

if settings["windowsZip"]:
    shutil.make_archive("build/WindowsOutput", "zip", "build/WindowsOutput")
    print("Created build/WindowsOutput.zip")
