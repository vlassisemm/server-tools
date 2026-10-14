You need to define how to connect directly to the database:

- Either by defining environment variables:

  > - `ODOO_IMDISPATCHER_DB_HOST=db-01`
  > - `ODOO_IMDISPATCHER_DB_PORT=5432`

- Or in Odoo's configuration file:

``` ini
[options]
(...)
imdispatcher_db_host = db-01
imdispatcher_db_port = 5432
```

The listener uses the database selected by `db_system` (default `postgres`).
Unspecified host or port values retain the ordinary database configuration.
With neither option set, the standard Odoo connection behavior is preserved.

Cron listeners in both threaded (`--workers=0`) and prefork mode also require
persistent sessions. Set `ODOO_CRON_DB_HOST` / `ODOO_CRON_DB_PORT` in the
environment, or `cron_db_host` / `cron_db_port` in the configuration file.
Each unspecified cron option falls back to its corresponding bus option; an
environment option takes precedence over the same option in the configuration
file. Values still missing after fallback use the ordinary Odoo host/port.

Both endpoints must reach the same PostgreSQL cluster and system database,
using the ordinary database user, password and SSL settings. Only listening
connections use the alternate endpoints; database listing, NOTIFY sending,
notification fetching and cron job transactions use `db_host` / `db_port`.
