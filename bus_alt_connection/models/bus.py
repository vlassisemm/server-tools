# Copyright 2019 Trobz <https://trobz.com>
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

import odoo

from odoo.addons.bus import bus_dispatcher

from ..connection import ModuleProxy, listener_db_connect, with_globals

# Core has no connection factory hook. Keep its listener loop, retry lifecycle,
# worker threads and existing dispatcher singleton; change this method's binding
# alone, without changing odoo.sql_db for any other caller.
_listener = bus_dispatcher.BusDispatcher._listener_loop
if not getattr(_listener, "_bus_alt_connection", False):
    _listener = with_globals(
        _listener,
        odoo=ModuleProxy(
            odoo, sql_db=ModuleProxy(odoo.sql_db, db_connect=listener_db_connect)
        ),
    )
    _listener._bus_alt_connection = True
    bus_dispatcher.BusDispatcher._listener_loop = _listener
