"""Small helper to read and write Unity Catalog tables through a SQL warehouse.
The app has no Spark, so every table access goes through here."""
import os
from databricks import sql
from databricks.sdk.core import Config

_cfg = Config()                     # picks up the app's service principal credentials automatically
CATALOG = os.getenv("CATALOG", "am_hackathon")


def _connect():
    return sql.connect(server_hostname=_cfg.host,
                       http_path=f"/sql/1.0/warehouses/{os.environ['DATABRICKS_WAREHOUSE_ID']}",
                       credentials_provider=lambda: _cfg.authenticate)


def query(statement, params=None):
    """Run a SELECT and return a list of dicts."""
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(statement, params or {})
        cols = [c[0] for c in cur.description]
        return [dict(zip(cols, row)) for row in cur.fetchall()]


def execute(statement, params=None):
    """Run an INSERT / UPDATE."""
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(statement, params or {})
