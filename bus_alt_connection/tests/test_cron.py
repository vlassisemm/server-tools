# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
import os
from unittest.mock import patch

from odoo import sql_db
from odoo.service import server
from odoo.tests.common import BaseCase

from .. import connection


class TestCronListenerConnection(BaseCase):
    def setUp(self):
        super().setUp()
        self.enterContext(patch.dict(os.environ, {}, clear=True))
        self.enterContext(
            patch.object(connection, "config", {"db_system": "custom_system"})
        )

    def test_separate_cron_options_and_per_key_bus_fallback(self):
        connection.config.update(
            imdispatcher_db_host="bus-host",
            imdispatcher_db_port=5432,
            cron_db_host="cron-ini",
        )
        with (
            patch.dict(os.environ, {"ODOO_CRON_DB_HOST": "cron-env"}),
            patch.object(
                sql_db,
                "connection_info_for",
                return_value=(
                    "custom_system",
                    {"database": "custom_system", "host": "pooled", "port": 6432},
                ),
            ),
            patch.object(sql_db, "Connection") as connect,
        ):
            connection.cron_db_connect("custom_system")
        self.assertEqual(
            connect.call_args.args[2],
            {"database": "custom_system", "host": "cron-env", "port": 5432},
        )

    def test_cron_no_options_keeps_core_connection(self):
        with patch.object(sql_db, "db_connect") as connect:
            result = connection.cron_db_connect("custom_system")
        self.assertIs(result, connect.return_value)
        connect.assert_called_once_with("custom_system")

    def test_both_modes_preserve_core_code_and_super_closure(self):
        for function in (server.ThreadedServer.cron_thread, server.WorkerCron.start):
            self.assertIs(function.__code__, function.__wrapped__.__code__)
            self.assertIs(function.__closure__, function.__wrapped__.__closure__)
            self.assertIs(
                function.__globals__["sql_db"].db_connect, connection.cron_db_connect
            )
            self.assertIsNot(function.__globals__["sql_db"], sql_db)

    def test_job_and_database_listing_bindings_stay_ordinary(self):
        from odoo.addons.base.models.ir_cron import IrCron

        self.assertIs(server.cron_database_list.__globals__["sql_db"], sql_db)
        self.assertIs(IrCron._process_jobs.__globals__["sql_db"], sql_db)
        self.assertIs(IrCron._notifydb.__globals__["sql_db"], sql_db)
