"""List or invoke named buttons in the active application through OS accessibility."""
import json
import sys


def windows(action, name, expected):
    import uiautomation as ui
    top = ui.GetForegroundControl()
    key = str(top.NativeWindowHandle)
    buttons = []
    stack = [top]
    for _ in range(2500):
        if not stack:
            break
        item = stack.pop()
        if item.ControlTypeName in {"ButtonControl", "MenuItemControl"} and item.IsEnabled and not item.IsOffscreen:
            if item.Name:
                buttons.append((item.Name, item))
        stack.extend(reversed(item.GetChildren()))
    return operate(key, buttons, action, name, expected, lambda b: b.GetInvokePattern().Invoke())


def active_accessibles():
    import gi
    gi.require_version("Atspi", "2.0")
    from gi.repository import Atspi
    desktop = Atspi.get_desktop(0)
    active = []
    for i in range(desktop.get_child_count()):
        app = desktop.get_child_at_index(i)
        if app is None:
            continue
        for j in range(app.get_child_count()):
            window = app.get_child_at_index(j)
            if window and window.get_state_set().contains(Atspi.StateType.ACTIVE):
                active.append(window)
    candidates = []
    for window in active:
        stack, nodes = [window], []
        focused = False
        while stack and len(nodes) < 2500:
            item = stack.pop()
            if item is None:
                continue
            state = item.get_state_set()
            nodes.append((item, state))
            focused |= state.contains(Atspi.StateType.FOCUSED)
            stack.extend(item.get_child_at_index(i) for i in reversed(range(min(item.get_child_count(), 300))))
        candidates.append((window, nodes, focused))
    # A window-manager helper can also claim ACTIVE. Keyboard focus identifies the real target.
    choices = [c for c in candidates if c[2]] or candidates
    if len(choices) != 1:
        raise ValueError("No unique focused window")
    return choices[0][:2]


def linux(action, name, expected):
    top, nodes = active_accessibles()
    from gi.repository import Atspi
    key = f"{top.get_process_id()}/{top.path}"
    buttons = []
    for item, state in nodes:
        if item.get_role() in (Atspi.Role.PUSH_BUTTON, Atspi.Role.MENU_ITEM) and state.contains(
                Atspi.StateType.SHOWING) and state.contains(Atspi.StateType.SENSITIVE):
            if item.get_name() and item.get_n_actions():
                buttons.append((item.get_name(), item))
    def invoke(button):
        if not button.do_action(0):
            raise ValueError("Control did not accept action")
    return operate(key, buttons, action, name, expected, invoke)


def operate(key, buttons, action, name, expected, invoke):
    if action == "list":
        return {"buttons":list(dict.fromkeys(n for n, _ in buttons))[:24]}
    matches = [(n,b) for n,b in buttons if n.casefold() == name.casefold()]
    if len(matches) != 1:
        return {"error":"match"}
    if action == "inspect":
        return {"window":key, "name":matches[0][0]}
    if action != "click" or expected != key:
        return {"error":"focus"}
    invoke(matches[0][1])
    return {"clicked":True}


if __name__ == "__main__":
    action, name, window = json.load(sys.stdin)
    func = windows if sys.platform == "win32" else linux
    print(json.dumps(func(action, name, window)))
