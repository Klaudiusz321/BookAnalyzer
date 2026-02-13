"""
Backward-compatibility shim.
All code that used to call get_client() now gets the SQLite database module
or None (the callers already handle None gracefully).

For the migration, endpoint code is rewritten to use utils.database directly,
so this file is only kept for any straggling imports.
"""

from utils.database import get_db

def get_client():
    """Return the SQLite connection (used as a compat shim)."""
    return get_db()

