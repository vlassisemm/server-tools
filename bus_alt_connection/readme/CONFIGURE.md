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
