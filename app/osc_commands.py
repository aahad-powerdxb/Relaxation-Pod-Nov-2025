"""Centralized OSC command definitions.

Expose a mapping of short keys to OSC addresses and optional metadata so
frontend pages can fetch commands by key instead of hardcoding addresses.
"""
from typing import Dict

COMMANDS: Dict[str, Dict] = {
    # Navigation
    "navigate_selection": {
        "address": "/nav/lang",
        "description": "Tell clients to navigate to the selection page"
    },
    # Arabic navigation variant
    "navigate_selection_arabic": {
        "address": "/nav/lang",
        "description": "Tell clients to navigate to the selection page (Arabic variant)"
    },

    # Mode selection (requires one arg: mode slug)
    "mode_select": {
        "address": "/modes",
        "description": "Select a pod mode by slug (args: [slug] like ground, calm, boost)"
    },

    # Diagnostic ping
    "ping": {
        "address": "/ping",
        "description": "Diagnostic ping with optional args (buffer osc command)"
    },

    # Cancel/back command for returning from session
    "cancel_session": {
        "address": "/nav/back",
        "description": "Cancel current session and return to selection page"
    },

    # Cancel/back command for returning from selection
    "cancel_selection": {
        "address": "/home",
        "description": "Cancel and return to start when in selection page"
    }
}

def get_commands():
    """Return a JSON-serializable copy of the commands mapping."""
    # Return shallow copy to avoid accidental mutation
    return {k: dict(v) for k, v in COMMANDS.items()}
