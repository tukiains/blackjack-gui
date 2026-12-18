import tkinter
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest

from blackjack_gui.gui import _bind_shortcuts


def bind_keys(menu, system="x11"):
    """Capture the window's callbacks without requiring a display."""
    root = Mock()
    root.tk.call.return_value = system
    with patch("blackjack_gui.gui.tkinter.Label"):
        _bind_shortcuts(root, menu)
    callbacks = {
        call.args[0]: call.args[1] for call in root.bind.call_args_list
    }
    return root, callbacks


@pytest.mark.parametrize(
    "key, action",
    [
        ("h", "hit"),
        ("S", "stay"),
        ("d", "double"),
        ("p", "split"),
        ("u", "surrender"),
        ("i", "insurance"),
        ("e", "even-money"),
        ("n", "deal"),
    ],
)
def test_shortcuts_invoke_the_corresponding_button(key, action):
    button = Mock()
    _, callbacks = bind_keys({action: button})
    callbacks["<KeyPress>"](SimpleNamespace(keysym=key, state=0))
    button.invoke.assert_called_once_with()


def test_unbound_keys_and_unavailable_surrender_do_nothing():
    hit = Mock()
    _, callbacks = bind_keys({"hit": hit})
    for key in ("Tab", "space", "Return", "u"):
        callbacks["<KeyPress>"](SimpleNamespace(keysym=key, state=0))
    hit.invoke.assert_not_called()


@pytest.mark.parametrize(
    "system, state, expected",
    [
        ("x11", 0x10, True),  # Num Lock
        ("x11", 0x04, False),  # Control
        ("x11", 0x08, False),  # Alt
        ("win32", 0x08, True),  # Num Lock
        ("win32", 0x20000, False),  # Alt
        ("aqua", 0x01, True),  # Shift
        ("aqua", 0x08, False),  # Command
        ("aqua", 0x10, False),  # Option
    ],
)
def test_shortcut_modifiers(system, state, expected):
    hit = Mock()
    _, callbacks = bind_keys({"hit": hit}, system)
    callbacks["<KeyPress>"](SimpleNamespace(keysym="H", state=state))
    assert hit.invoke.called is expected


def test_holding_hit_does_not_draw_another_card():
    hit = Mock()
    root, callbacks = bind_keys({"hit": hit})
    loop = tkinter.Tcl()
    root.after_idle = loop.after_idle
    root.after_cancel = loop.after_cancel
    event = SimpleNamespace(keysym="h", state=0)
    press = callbacks["<KeyPress>"]
    press(event)
    press(event)
    callbacks["<KeyRelease>"](event)
    press(event)
    loop.update_idletasks()
    press(event)
    hit.invoke.assert_called_once_with()
    callbacks["<KeyRelease>"](event)
    loop.update_idletasks()
    press(event)
    assert hit.invoke.call_count == 2
