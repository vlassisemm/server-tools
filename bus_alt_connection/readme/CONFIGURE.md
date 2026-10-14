Define the direct PostgreSQL endpoint for the long-lived bus listener with
`ODOO_IMDISPATCHER_DB_HOST` and `ODOO_IMDISPATCHER_DB_PORT`, or the corresponding
`imdispatcher_db_host` and `imdispatcher_db_port` options in Odoo's ini file.
Environment variables take precedence over ini values. Ordinary transactions
continue using Odoo's `db_host` and `db_port` (for example, PgBouncer).

Cron listeners can use `ODOO_CRON_DB_HOST` and `ODOO_CRON_DB_PORT`, or
`cron_db_host` and `cron_db_port` ini options. Each absent cron option falls back
to the corresponding bus option. With no alternate options, native Odoo
connections remain unchanged.

```ini
[options]
db_host = pgbouncer
db_port = 6432
imdispatcher_db_host = postgres
imdispatcher_db_port = 5432
# Optional independent cron listener endpoint:
cron_db_host = postgres
cron_db_port = 5432
```

This applies to both threaded (`workers = 0`) and prefork servers. Load the
addon server-wide so the patches are present before cron workers start, even
without a preloaded database. Cron job SQL, database listing and notification
sending retain the ordinary endpoint.

Odoo 19.0 uses the `postgres` database for both bus and cron coordination.
Odoo 20.0 additionally supports its native `db_system` configuration; that
option is not available in 19.0.

Core has no public listener connection hook. The addon therefore gives only
the native listener entry points a private connection binding, preserving their
code, closures, defaults, live globals, retry/stop lifecycle and existing bus
singleton. This adapter depends on the native 19.0 entry points retaining their
current connection calls. A dedicated pool discards each alternate session
when its cursor closes, without changing Odoo's shared pool.
