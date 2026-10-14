# Copyright 2019 Trobz <https://trobz.com>
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

import odoo

from odoo.addons.bus.models import bus

from ..connection import ModuleProxy, listener_db_connect, with_globals

# Keep native subscriptions, existing singleton, retry loop and stop lifecycle.
# Core has no connection factory hook; override only this method's binding.
_listener = bus.ImDispatch.loop
if not getattr(_listener, "_bus_alt_connection", False):
    _listener = with_globals(
        _listener,
        odoo=ModuleProxy(
            odoo, sql_db=ModuleProxy(odoo.sql_db, db_connect=listener_db_connect)
        ),
    )
    _listener._bus_alt_connection = True
    bus.ImDispatch.loop = _listener
