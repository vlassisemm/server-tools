You don't need to install this module in the database(s) to enable it.

But you need to load it server-wide:

- By starting Odoo with `--load=base,rpc,web,bus_alt_connection`
- Or by updating its configuration file:

``` ini
[options]
(...)
server_wide_modules = base,rpc,web,bus_alt_connection
```

Server-wide loading is required when starting without a preloaded database
(`-d` / `db_name`), as the listener may start before any registry loads.
