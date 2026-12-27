"""Insert literal text into a focused AT-SPI editable control on Linux."""
import sys
import gi

gi.require_version("Atspi", "2.0")
from gi.repository import Atspi


def main():
    text = sys.stdin.read()
    pending = [Atspi.get_desktop(0)]
    visited = 0
    while pending and visited < 5000:
        item = pending.pop()
        visited += 1
        if item is None:
            continue
        try:
            state = item.get_state_set()
            if state.contains(Atspi.StateType.FOCUSED) and state.contains(Atspi.StateType.EDITABLE):
                if item.get_role() == Atspi.Role.PASSWORD_TEXT:
                    return 2
                return 0 if item.insert_text(item.get_caret_offset(), text, len(text.encode("utf-8"))) else 1
            pending.extend(item.get_child_at_index(i) for i in range(min(item.get_child_count(), 300)))
        except Exception:
            continue
    return 1


if __name__ == "__main__":
    sys.exit(main())
