from cx_Freeze import setup,Executable
import os, shutil, sys

# Scene files refer to components and systems by name, so cx_Freeze can't find those by looking at the imports.
def FindModules(directory):
    modules = []
    for root, dirs, files in os.walk(directory):
        for file in files:
            if file.endswith(".py"):
                modules.append(os.path.join(root, file)[:-3].replace(os.sep, "."))
    return modules

build_options = {"include_files" : ["engine","game"],
                 "path" : [os.getcwd()] + sys.path, # Scripts only search their own folder (build) by default.
                 "includes" : FindModules(os.path.join("engine","components")) + FindModules(os.path.join("engine","systems")) + FindModules("game"),
                 "build_exe" : "build/WindowsOutput"}

setup(name = "Unnamed MedusaEngine Game",
      version = "0.1",
      description = "",
      options = {"build_exe" : build_options},
      executables=[Executable("main.py", base="GUI")])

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