# Decides which rows the inspector shows, and what happens when they are clicked.
from editor import theme
from editor.catalog import KIND_BOOL, KIND_SPRITE, KIND_VECTOR, KIND_TEXT
from editor.propertytext import FromText, ShortenReference, ToText
from editor.ui import Row
from engine import constants
from engine.constants import MODE_PLAY
from engine.datatypes.scenefile import FindReference, GetProperty, GetReference
from engine.ecs import Scene

ANCHORS = {name[6:].lower(): value for name, value in vars(constants).items() if name.startswith("ALIGN_") and value is not None}


def _Header(text, onRemove=None, color=theme.COLOR_EDIT, onClick=None, isSelected=False):
    return Row(text, onClick=onClick, onRemove=onRemove, color=color,
               background=theme.COLOR_ROW_SELECTED if isSelected else theme.COLOR_ROW_HEADER)

def _Action(text, onClick):
    return Row("+ " + text if not text.startswith("<") else text, onClick=onClick, color=theme.COLOR_PLAY)

def _FindClass(reference):
    try:
        return FindReference(reference)
    except Exception:
        return None # Renamed or deleted, the rest of the scene should stay editable.


class Inspector:
    # ui is the EditorUISystem, for StartTyping and OpenPicker.
    def __init__(self, scene, ui):
        self.scene = scene
        self.ui = ui

    def GetRows(self):
        scene = self.scene
        if len(scene.selectedIndices) > 1:
            return self.GetMultipleRows()
        if scene.selectedKey or scene.selectedEntity:
            if scene.document and scene.selectedIndex is not None:
                return self.GetFileEntityRows(scene.selectedIndex)
            return self.GetLiveEntityRows(scene.selectedEntity)
        if scene.document:
            return self.GetSystemRows(scene.selectedSystem) if scene.selectedSystem is not None else self.GetSceneRows()
        return self.GetCodeSceneRows()

    # ---- Scene ----

    def GetSceneRows(self):
        data, canEdit = self.scene.document.data, self.scene.CanEdit()
        mapData = data.get("map") or {}
        catalog = self.scene.catalog

        def SetMap(**values):
            def Change(data):
                data["map"] = {**(data.get("map") or {}), **values}
            self.scene.Change(Change)

        # A map needs both to work, so choose a tileset along with the map if there is only one that fits.
        tilesets = [reference for reference, sheet in catalog.sheets.items() if sheet.splitType == "size"]
        def SetMapFile(path):
            tileset = {"tileset": tilesets[0]} if len(tilesets) == 1 and not mapData.get("tileset") else {}
            SetMap(file=path, **tileset)

        rows = [_Header("Map (made in Tiled)")]
        rows.append(self._PickerRow("file", mapData.get("file"), "Map", [(path, path) for path in catalog.maps], SetMapFile, canEdit,
                                    lambda: self.scene.Change(lambda data: data.pop("map", None))))
        if mapData.get("file"):
            rows.append(self._PickerRow("tileset", mapData.get("tileset"), "Tileset", [(sheet, sheet) for sheet in tilesets],
                                        lambda sheet: SetMap(tileset=sheet), canEdit))
            objects = mapData.get("objects", {})
            for name in catalog.GetMapObjectNames(mapData["file"]):
                without = {key: value for key, value in objects.items() if key != name}
                rows.append(self._PickerRow(name, objects.get(name), f"Prefab for {name}", self._GetPrefabItems(),
                                            lambda prefab, name=name: SetMap(objects={**objects, name: prefab}), canEdit,
                                            lambda without=without: SetMap(objects=without)))

        rows.append(_Header("Systems (blue = active in edit mode)"))
        gameScene = self.scene.embedded.GetCurrentScene()
        liveSystems = getattr(gameScene, "fileSystems", [])
        for i, systemData in enumerate(data["systems"]):
            live = liveSystems[i] if i < len(liveSystems) else None
            color = theme.COLOR_ERROR if not _FindClass(systemData["type"]) else \
                theme.COLOR_EDIT if live and live.activeInEditMode else theme.COLOR_TEXT
            rows.append(Row(ShortenReference(systemData["type"]), color=color, onClick=lambda i=i: self._SelectSystem(i),
                            onRemove=(lambda i=i: self.scene.Change(lambda data: data["systems"].pop(i))) if canEdit else None))
        if canEdit:
            used = [systemData["type"] for systemData in data["systems"]]
            items = [(system.__name__, GetReference(system)) for system in catalog.systems if GetReference(system) not in used]
            rows.append(_Action("Add system", lambda: self.ui.OpenPicker("Add system", items, lambda reference: self.scene.Change(
                lambda data: data["systems"].append({"type": reference})))))
        return rows

    def GetSystemRows(self, index):
        systemData = self.scene.document.data["systems"][index]
        liveSystems = getattr(self.scene.embedded.GetCurrentScene(), "fileSystems", [])
        rows = [_Action("< Back to scene", lambda: self._SelectSystem(None)), _Header(ShortenReference(systemData["type"]))]
        return rows + self._GetPropertyRows(_FindClass(systemData["type"]), systemData.get("properties", {}),
                                            liveSystems[index] if index < len(liveSystems) else None,
                                            lambda data: data["systems"][index])

    def _SelectSystem(self, index):
        self.scene.selectedSystem = index
        self.ui.CancelInput()

    # ---- Entities from the scene file ----

    def GetMultipleRows(self):
        scene = self.scene
        rows = [_Header(f"{len(scene.selectedIndices)} entities selected")]
        if not scene.CanEditEntities():
            return rows
        return rows + [_Action("Copy (Ctrl+C)", scene.Copy), _Action("Cut (Ctrl+X)", scene.Cut),
                       _Action("Duplicate (Ctrl+D)", scene.DuplicateSelected),
                       Row("Delete (Del)", onClick=scene.DeleteSelectedEntities, color=theme.COLOR_ERROR)]

    # Starts typing in the name row of the selected entity.
    def RenameSelected(self):
        index = self.scene.selectedIndex
        if self.scene.CanEdit() and index is not None:
            self.scene.SelectIndices([index])
            next(row for row in self.GetFileEntityRows(index) if row.text == "name").onClick()

    def GetFileEntityRows(self, index):
        scene, canEdit = self.scene, self.scene.CanEdit()
        entityData = scene.document.data["entities"][index]
        live = scene.selectedEntity
        gameScene = scene.embedded.GetCurrentScene()

        name = entityData.get("name") or (live.name if live else "")
        position = live.position if live else entityData["position"]
        def SetName(text):
            scene.Change(lambda data: data["entities"][index].update(name=text))
        def SetPosition(text):
            value = FromText(text, KIND_VECTOR, [])
            if len(value) != 2:
                raise ValueError("The position should be x, y")
            scene.Change(lambda data: data["entities"][index].update(position=value))

        prefab = entityData.get("prefab")
        rows = [_Header("Prefab" if scene.IsEditingPrefab() else "Entity"),
                self.GetTypingRow("name", name, ("entity", index, "name"), SetName, canEdit)]
        if not scene.IsEditingPrefab(): # Its position is decided when it is created.
            rows.append(self.GetTypingRow("position", ToText(position), ("entity", index, "position"), SetPosition, canEdit))
        if prefab:
            rows.append(Row("prefab", ShortenReference(prefab), color=theme.COLOR_TEXT_DIM))
            if canEdit and prefab in scene.catalog.prefabFiles:
                rows.append(Row("Edit prefab", onClick=lambda: scene.OpenScene(prefab), color=theme.COLOR_PLAY))

        # The file has the components that were added. For a prefab it also has the properties that were changed on the
        # prefab's own components.
        componentsData = entityData.get("components", [])
        fileComponents = getattr(gameScene, "fileComponents", [])
        liveComponents = fileComponents[index] if index < len(fileComponents) else []
        prefabTypes = scene.GetPrefabTypes(live)

        def GetFileRows(i, component):
            reference = componentsData[i]["type"]
            canRemove = canEdit and reference not in prefabTypes
            rows = [self._ComponentHeader(ShortenReference(reference), component, (lambda: scene.Change(
                lambda data: data["entities"][index]["components"].pop(i))) if canRemove else None, (reference, i))]
            return rows + self._GetPropertyRows(_FindClass(reference), componentsData[i].get("properties", {}), component,
                                                lambda data: data["entities"][index]["components"][i])

        shown = set()
        for component in live.components if live else []:
            i = next((i for i, fileComponent in enumerate(liveComponents) if fileComponent is component), None)
            if i is not None:
                shown.add(i)
                rows += GetFileRows(i, component)
            else:
                reference = GetReference(type(component))
                rows.append(self._ComponentHeader(type(component).__name__, component, None, (reference, None)))
                rows += self._GetPropertyRows(type(component), {}, component,
                                              lambda data, reference=reference: self._GetComponentData(data["entities"][index], reference))
        for i in range(len(componentsData)):
            if i not in shown:
                rows += GetFileRows(i, None) # Couldn't be created

        if canEdit:
            items = [(component.__name__, GetReference(component)) for component in scene.catalog.components]
            rows.append(_Action("Add component", lambda: self.ui.OpenPicker("Add component", items, lambda reference: scene.Change(
                lambda data: data["entities"][index].setdefault("components", []).append({"type": reference})))))
        if scene.CanEditEntities():
            if not prefab:
                rows.append(_Action("Turn into a prefab", lambda: self.ui.OpenPicker("New prefab, type its name", [], None,
                                                                                  scene.CreatePrefabFromSelected)))
            rows.append(_Action("Duplicate (Ctrl+D)", scene.DuplicateSelected))
            rows.append(Row("Delete (Del)", onClick=scene.DeleteSelectedEntities, color=theme.COLOR_ERROR))
        return rows

    def _GetComponentData(self, entityData, reference):
        components = entityData.setdefault("components", [])
        for componentData in components:
            if componentData["type"] == reference:
                return componentData
        components.append({"type": reference})
        return components[-1]

    # Clicking it selects the component, so it can be copied. key is what SelectComponent needs.
    def _ComponentHeader(self, name, component, onRemove, key):
        selecting = {"onClick": lambda: self.scene.SelectComponent(*key), "isSelected": self.scene.selectedComponent == key}
        if not component:
            return _Header(name + " (couldn't be created)", onRemove, theme.COLOR_ERROR, **selecting)
        gameScene = self.scene.embedded.GetCurrentScene()
        if self.scene.IsEditingPrefab():
            return _Header(name, onRemove, **selecting) # The systems are decided by the scenes that use it.
        if not any(Scene.SystemUsesComponent(gameScene, component, system) for system in gameScene.systems):
            return _Header(name + " (no system uses it)", onRemove, theme.COLOR_PAUSED, **selecting)
        return _Header(name, onRemove, **selecting)

    # ---- Entities and scenes made in code ----

    def GetLiveEntityRows(self, entity):
        if not entity:
            return [Row("The selected entity was deleted", color=theme.COLOR_TEXT_DIM)]
        rows = [_Header("Entity (created by code)"), Row("name", entity.name, color=theme.COLOR_TEXT_DIM),
                Row("position", ToText(entity.position), color=theme.COLOR_TEXT_DIM)]
        for component in entity.components:
            rows.append(_Header(type(component).__name__))
            rows += self._GetPropertyRows(type(component), {}, component, None)
        return rows

    def GetCodeSceneRows(self):
        gameScene = self.scene.embedded.GetCurrentScene()
        rows = [Row("This scene is made in code, so it can only", color=theme.COLOR_TEXT_DIM),
                Row("be viewed and played.", color=theme.COLOR_TEXT_DIM),
                _Header("Systems (blue = active in edit mode)")]
        return rows + [Row(type(system).__name__, color=theme.COLOR_EDIT if system.activeInEditMode else theme.COLOR_TEXT)
                       for system in (gameScene.systems if gameScene else [])]

    # ---- Properties ----

    # properties are the ones set in the scene file. getOwner is a function that gets the dict containing them from the scene
    # file's data, or None if they can't be edited.
    def _GetPropertyRows(self, classObject, properties, live, getOwner):
        if not classObject:
            return []
        canEdit = getOwner is not None and self.scene.CanEdit()
        isPlaying = self.scene.embedded.mode == MODE_PLAY
        rows = []
        for prop in self.scene.catalog.GetProperties(classObject):
            isSet = prop.name in properties
            value = properties[prop.name] if isSet and not isPlaying else GetProperty(live, prop.name) if live else prop.default
            if value is None and live and prop.default is not None and GetProperty(live, prop.name) is None and not hasattr(live, prop.name):
                value = prop.default # Only a constructor argument, so the object doesn't know it.

            def SetValue(newValue, name=prop.name):
                self.scene.Change(lambda data: getOwner(data).setdefault("properties", {}).update({name: newValue}))
            def Reset(name=prop.name):
                def Change(data):
                    owner = getOwner(data)
                    owner["properties"].pop(name)
                    if not owner["properties"]:
                        owner.pop("properties")
                self.scene.Change(Change)

            text = ToText(value)
            row = Row(prop.name, text, color=theme.COLOR_TEXT if isSet else theme.COLOR_TEXT_DIM)
            if canEdit:
                if prop.name in ("anchor", "align"):
                    row = self._PickerRow(prop.name, next((name for name, anchor in ANCHORS.items() if anchor == value), text),
                                          prop.name.capitalize(), list(ANCHORS.items()), SetValue, True)
                elif prop.kind == KIND_BOOL:
                    row.onClick = lambda value=value, SetValue=SetValue: SetValue(not value)
                elif prop.kind == KIND_SPRITE:
                    row = self._PickerRow(prop.name, text, "Sprite", self.scene.catalog.sprites, SetValue, True)
                else:
                    initial = "" if value is None and prop.kind == KIND_TEXT else text
                    if not isinstance(value, dict) and not isinstance(value, float):
                        initial = text
                    elif isinstance(value, float):
                        initial = repr(value)
                    row = self.GetTypingRow(prop.name, text, (id(classObject), prop.name),
                                          lambda typed, prop=prop, SetValue=SetValue: SetValue(FromText(typed, prop.kind, prop.default)),
                                          True, initial)
                row.color = theme.COLOR_TEXT if isSet else theme.COLOR_TEXT_DIM
                row.onRemove = Reset if isSet else None
            rows.append(row)
        return rows

    def _GetPrefabItems(self):
        return [(ShortenReference(prefab), prefab) for prefab in self.scene.catalog.prefabs]

    # Click to choose from a list. value is None if nothing was chosen.
    def _PickerRow(self, name, value, title, items, onPick, canEdit, onRemove=None):
        return Row(name, ShortenReference(value) if value else "None", color=theme.COLOR_TEXT_DIM,
                   valueColor=theme.COLOR_TEXT if value else theme.COLOR_TEXT_DIM,
                   onClick=(lambda: self.ui.OpenPicker(title, items, onPick)) if canEdit else None,
                   onRemove=onRemove if canEdit and value else None)

    # Click to type a value. key identifies the row, as rows get recreated every frame.
    def GetTypingRow(self, name, text, key, onCommit, canEdit, initial=None):
        row = Row(name, text, color=theme.COLOR_TEXT_DIM)
        if canEdit:
            row.onClick = lambda: self.ui.StartTyping(key, text if initial is None else initial, onCommit)
            if self.ui.IsTypingIn(key):
                row.value = self.ui.typing.GetShownText()
                row.background = theme.COLOR_ROW_INPUT
                row.isTyping = True
        return row
