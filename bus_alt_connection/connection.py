# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Private connection adapters for core functions without a connection hook."""

import os
from functools import update_wrapper
from types import FunctionType

from odoo import sql_db
from odoo.tools import config


class ModuleProxy:
    """Override selected attributes without mutating a shared module."""

    def __init__(self, module, **overrides):
        self._module = module
        self.__dict__.update(overrides)

    def __getattr__(self, name):
        return getattr(self._module, name)


class _Globals(dict):
    """Keep unmodified global lookups live, including core stop/retry state."""

    def __init__(self, source, overrides):
        super().__init__(overrides)
        self["__builtins__"] = source["__builtins__"]
        self._source = source

    def __missing__(self, name):
        return self._source[name]


def with_globals(function, **overrides):
    """Retain core bytecode/closures while changing only its connection binding."""
    adapted = FunctionType(
        function.__code__,
        _Globals(function.__globals__, overrides),
        function.__name__,
        function.__defaults__,
        function.__closure__,
    )
    adapted.__kwdefaults__ = function.__kwdefaults__
    return update_wrapper(adapted, function)


class ListenerConnectionPool(sql_db.ConnectionPool):
    """Never retain a listener session after its cursor closes."""

    def give_back(self, connection, keep_in_pool=True):
        return super().give_back(connection, keep_in_pool=False)


def _listener_db_connect(db_name, listener, **kwargs):
    """Route only a listener's system connection to its configured endpoint."""
    overrides = {}
    for parameter in ("host", "port"):
        value = os.environ.get(
            f"ODOO_{listener.upper()}_DB_{parameter.upper()}"
        ) or config.get(f"{listener}_db_{parameter}")
        if not value and listener == "cron":
            value = os.environ.get(
                f"ODOO_IMDISPATCHER_DB_{parameter.upper()}"
            ) or config.get(f"imdispatcher_db_{parameter}")
        if value:
            overrides[parameter] = value
    if db_name != config["db_system"] or not overrides:
        return sql_db.db_connect(db_name, **kwargs)
    database, info = sql_db.connection_info_for(db_name)
    info = dict(info, **overrides)
    return sql_db.Connection(ListenerConnectionPool(maxconn=1), database, info)


def listener_db_connect(db_name, **kwargs):
    return _listener_db_connect(db_name, "imdispatcher", **kwargs)


def cron_db_connect(db_name, **kwargs):
    return _listener_db_connect(db_name, "cron", **kwargs)
