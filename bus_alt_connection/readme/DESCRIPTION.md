This module makes it possible to use
[PgBouncer](https://pgbouncer.github.io/) as a connection pooler for
odoo.

## Why isn't odoo's connection pooling good enough?

Odoo's builtin connection pooling works at process level: each Odoo
process has its own
[ConnectionPool](https://github.com/odoo/odoo/blob/12.0/odoo/sql_db.py#L525),
limited to `db_maxconn`.

It does the job of re-using open connections available in the pool. But
it never closes these connections, [unless reaching
db_maxconn](https://github.com/odoo/odoo/blob/12.0/odoo/sql_db.py#L593).

In practice, we observe that each odoo worker will end up with up to 3
open connection in its pool. With 10 http workers, that's up to 30
connection continuously open just for one single instance.

## Here comes PgBouncer

PgBouncer will help to limit this number of open connections, by sharing
a pool of connections at the instance level, between all workers. Odoo
workers will still have up to 3 open connections, but these will be
connections to PgBouncer, that on its side will close unnecessary
connections to pg.

This has proven to help performances on Odoo deployments with multiple
instances.

It allows you to define how resources should be shared, according to
your priorities, e.g. :

- key odoo instance on host A can open up to 30 connections
- while odoo instance on host B, dedicated to reports, can open up to 10
  connections only

And most importantly, it helps you to ensure that `max_connections` will
never be reached on pg server side.

## Why is this module needed?

When configuring PgBouncer, you can choose between 2 transaction pooling
modes:

- pool_mode = session
- pool_mode = transaction

If we choose pool_mode = session, then one server connection will be
tied to a given odoo process until its death, which is exactly what
we're trying to change. Thus, to release the server connection once the
transaction is complete, we use pool_mode = transaction.

This works fine, except for Odoo's longpolling features that relies on
the
[LISTEN/NOTIFY](https://www.postgresql.org/docs/9.6/static/sql-notify.html)
mechanism from pg, which is [not
compatible](https://wiki.postgresql.org/wiki/PgBouncer) with that mode.

To be more precise, NOTIFY statements are properly transfered by
PgBouncer in that mode; only the LISTEN statement isn't (because it
needs to keep the server connection open).

This module sends the bus dispatcher's long-lived listening connection directly
to PostgreSQL, bypassing PgBouncer. Ordinary transactions, including notification
sending and the dispatch workers' notification fetching, keep using the normal
Odoo database endpoint.

Odoo 20 has no public connection factory hook for this listener. The module
adapts only the listener function's database binding, retaining the core bytecode,
retry loop, shutdown handling and dispatcher singleton. Other global lookups
remain live; the shared database module and its connection pool are untouched.
This adapter is specific to the Odoo 20 listener implementation.

Cron workers also hold a `LISTEN cron_trigger` session. This module routes that
connection directly in both server modes, while cron job transactions retain
the pooled endpoint. Allow one direct connection per cron worker plus each bus
dispatcher when sizing PostgreSQL connection limits. The same private binding
adapter retains the native cron loops, retry/recycling behavior and prefork
startup, without changing the shared SQL module or setting thread-local state.

When you control PgBouncer, per-database session pooling for the system database
is another deployment option. This module is useful when the pooler cannot be
reconfigured or when listener sessions should bypass its restarts. The system
database can be selected through `db_system`; it is not necessarily `postgres`.

Bypassing PgBouncer keeps listener sessions attached during a pooler restart.
Ordinary requests and cron jobs can still fail while their pooled connections
recover; this module does not change the ordinary pool's retry behavior.
