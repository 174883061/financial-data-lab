"""Write rows to Snowflake."""
import tomllib
from pathlib import Path

import snowflake.connector
from cryptography.hazmat.primitives import serialization

from columns import COLUMNS, KEY_COLUMNS

CONFIG_FILE = Path(__file__).resolve().parent / "config.toml"


def read_config():
    if not CONFIG_FILE.exists():
        raise SystemExit("config.toml not found: copy config.example.toml and fill it in")
    return tomllib.loads(CONFIG_FILE.read_text(encoding="utf-8"))["snowflake"]


def load_private_key(path, passphrase):
    key = serialization.load_pem_private_key(
        Path(path).expanduser().read_bytes(), passphrase.encode() or None
    )
    return key.private_bytes(
        serialization.Encoding.DER,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    )


def connect(config):
    return snowflake.connector.connect(
        **{key: config[key]
           for key in ("account", "user", "role", "warehouse", "database", "schema")},
        authenticator="SNOWFLAKE_JWT",
        private_key=load_private_key(
            config["private_key_file"], config.get("private_key_passphrase", "")
        ),
        autocommit=False,
        # No async queries are used, so always log out on close
        enable_server_session_keep_alive_auto_detection=False,
    )


def create_table_sql(table):
    columns = [
        f"{name} {sql_type}{' NOT NULL' if name in KEY_COLUMNS else ''}"
        for name, (_, sql_type) in COLUMNS.items()
    ]
    columns.append("LOADED_AT TIMESTAMP_LTZ DEFAULT CURRENT_TIMESTAMP()")
    columns.append(f"PRIMARY KEY ({', '.join(KEY_COLUMNS)})")
    return f"CREATE TABLE IF NOT EXISTS {table} (\n    " + ",\n    ".join(columns) + "\n)"


def merge_sql(table):
    """Update the row if the key exists, otherwise insert it. Snowflake does not enforce keys."""
    source = ", ".join(f"%({name})s::{sql_type} AS {name}"
                       for name, (_, sql_type) in COLUMNS.items())
    match = " AND ".join(f"t.{name} = s.{name}" for name in KEY_COLUMNS)
    updates = ", ".join(f"{name} = s.{name}" for name in COLUMNS if name not in KEY_COLUMNS)
    return f"""
        MERGE INTO {table} t
        USING (SELECT {source}) s
        ON {match}
        WHEN MATCHED THEN UPDATE SET {updates}, LOADED_AT = CURRENT_TIMESTAMP()
        WHEN NOT MATCHED THEN INSERT ({", ".join(COLUMNS)})
        VALUES ({", ".join("s." + name for name in COLUMNS)})
    """


def save(rows, config):
    """Write all rows in one transaction and return (inserted, updated)."""
    table = config["table"]
    inserted = updated = 0
    with connect(config) as connection, connection.cursor() as cursor:
        cursor.execute(create_table_sql(table))
        for row in rows:
            result = cursor.execute(merge_sql(table), row).fetchone()
            inserted += result[0]
            updated += result[1]
        connection.commit()
    return inserted, updated
