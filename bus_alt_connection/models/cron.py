# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import sql_db
from odoo.service import server

from ..connection import ModuleProxy, cron_db_connect, with_globals

# Only these core entry points open the long-lived cron LISTEN connection.
# Their callees retain their own original globals: job execution, database
# listing and notification sending continue using the ordinary database pool.
for _class, _name in (
    (server.ThreadedServer, "cron_thread"),
    (server.WorkerCron, "start"),
):
    _method = getattr(_class, _name)
    if not getattr(_method, "_bus_alt_cron_connection", False):
        _method = with_globals(
            _method, sql_db=ModuleProxy(sql_db, db_connect=cron_db_connect)
        )
        _method._bus_alt_cron_connection = True
        setattr(_class, _name, _method)
