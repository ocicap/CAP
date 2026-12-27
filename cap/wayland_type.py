"""Insert literal text into a focused AT-SPI editable control on Linux."""
import sys
import gi

gi.require_version("Atspi", "2.0")
from gi.repository import Atspi


def main():
    text = sys.stdin.read()
    from controls import active_accessibles
    _, nodes = active_accessibles()
    for item, state in nodes:
        if state.contains(Atspi.StateType.FOCUSED) and state.contains(Atspi.StateType.EDITABLE):
            if item.get_role() == Atspi.Role.PASSWORD_TEXT:
                return 2
            return 0 if item.insert_text(item.get_caret_offset(), text, len(text.encode("utf-8"))) else 1
    return 1


if __name__ == "__main__":
    sys.exit(main())
