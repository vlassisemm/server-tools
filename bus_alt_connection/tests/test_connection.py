# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
import os
from types import SimpleNamespace
from unittest.mock import Mock, patch

from odoo.tests.common import BaseCase

from odoo.addons.bus.models import bus

from .. import connection


class TestListenerConnection(BaseCase):
    def setUp(self):
        super().setUp()
        self.enterContext(patch.dict(os.environ, {}, clear=True))
        self.enterContext(patch.object(connection, "config", {}))

    def test_no_options_delegates_to_original_connection(self):
        with patch.object(connection.sql_db, "db_connect") as connect:
            result = connection.listener_db_connect("postgres")
        self.assertIs(result, connect.return_value)
        connect.assert_called_once_with("postgres")

    def test_bus_environment_overrides_ini_without_changing_default_dsn(self):
        connection.config.update(
            imdispatcher_db_host="ini-host", imdispatcher_db_port=1111
        )
        source_info = {"host": "pooled", "database": "postgres", "port": 6432}
        with (
            patch.dict(os.environ, {"ODOO_IMDISPATCHER_DB_HOST": "direct"}),
            patch.object(
                connection.sql_db,
                "connection_info_for",
                return_value=("postgres", source_info),
            ),
            patch.object(connection.sql_db, "Connection") as connect,
        ):
            connection.listener_db_connect("postgres")
        self.assertEqual(connect.call_args.args[1], "postgres")
        self.assertEqual(
            connect.call_args.args[2],
            {"host": "direct", "database": "postgres", "port": 1111},
        )
        self.assertEqual(source_info["host"], "pooled")
        self.assertEqual(source_info["port"], 6432)

    def test_ordinary_database_keeps_default_endpoint(self):
        connection.config["imdispatcher_db_host"] = "direct"
        with patch.object(connection.sql_db, "db_connect") as connect:
            result = connection.listener_db_connect("business")
        self.assertIs(result, connect.return_value)
        connect.assert_called_once_with("business")

    def test_listener_pool_always_discards_connection(self):
        pool = connection.ListenerConnectionPool(maxconn=1)
        cnx = Mock()
        with patch.object(connection.sql_db.ConnectionPool, "give_back") as give_back:
            pool.give_back(cnx, keep_in_pool=True)
        give_back.assert_called_once_with(cnx, keep_in_pool=False)

    def test_adapter_preserves_function_metadata_and_closure(self):  # pylint: disable=missing-return
        class Parent:
            def method(self):
                return "parent"

        class Child(Parent):
            def method(self, value=1, *, other=2):
                return super().method(), value, other, os.name

        original = Child.method
        adapted = connection.with_globals(original, os=SimpleNamespace(name="private"))
        self.assertEqual(adapted(Child()), ("parent", 1, 2, "private"))
        self.assertIs(adapted.__code__, original.__code__)
        self.assertIs(adapted.__closure__, original.__closure__)
        self.assertEqual(adapted.__kwdefaults__, original.__kwdefaults__)
        self.assertEqual(adapted.__name__, original.__name__)
        self.assertIs(original.__globals__["os"], os)

    def test_bus_retains_native_dispatcher_and_retry_loop(self):
        self.assertIs(bus.dispatch.__class__, bus.ImDispatch)
        self.assertEqual(bus.ImDispatch.run.__module__, "odoo.addons.bus.models.bus")
        self.assertIs(
            bus.ImDispatch.loop.__globals__["odoo"].sql_db.db_connect,
            connection.listener_db_connect,
        )
        self.assertIsNot(bus.ImDispatch.loop.__globals__["odoo"], __import__("odoo"))

    def test_adapter_uses_late_global_replacements(self):
        namespace = {"__builtins__": __builtins__, "state": "before"}
        exec("def core(): return state", namespace)  # noqa: S102
        adapted = connection.with_globals(namespace["core"])
        namespace["state"] = "after"
        self.assertEqual(adapted(), "after")
