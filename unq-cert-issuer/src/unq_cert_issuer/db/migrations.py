from __future__ import annotations

from collections.abc import Callable
from typing import Any

import pymysql

MigrationStep = str | Callable[[Any], None]
Migration = tuple[str, tuple[MigrationStep, ...]]


def _add_smtp_credentials_columns(cur: Any) -> None:
    cur.execute(
        "SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS "
        "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'email_settings'"
    )
    existing_columns = {row["COLUMN_NAME"] for row in cur.fetchall()}

    clauses = []
    if "smtp_user" not in existing_columns:
        clauses.append("ADD COLUMN smtp_user VARCHAR(255) NULL")
    if "smtp_password_encrypted" not in existing_columns:
        clauses.append("ADD COLUMN smtp_password_encrypted TEXT NULL")
    if "from_address" in existing_columns:
        clauses.append("DROP COLUMN from_address")
    if "from_name" in existing_columns:
        clauses.append("DROP COLUMN from_name")

    if clauses:
        cur.execute("ALTER TABLE email_settings " + ", ".join(clauses))


MIGRATIONS: tuple[Migration, ...] = (
    (
        "0001_issued_certificates",
        (
            """
            CREATE TABLE IF NOT EXISTS issued_certificates (
                id          INT AUTO_INCREMENT PRIMARY KEY,
                body        JSON,
                merkle_root VARCHAR(66),
                tx_hash     VARCHAR(66),
                chain_type  VARCHAR(50),
                filename    VARCHAR(255),
                created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
            )
            """,
        ),
    ),
    (
        "0002_revocation_status",
        (
            """
            CREATE TABLE IF NOT EXISTS credential_status_catalog (
                id          TINYINT PRIMARY KEY,
                code        VARCHAR(32) NOT NULL UNIQUE,
                description VARCHAR(255) NOT NULL
            )
            """,
            """
            INSERT INTO credential_status_catalog (id, code, description)
            VALUES
                (0, 'active', 'Credential is active'),
                (1, 'revoked', 'Credential is revoked')
            ON DUPLICATE KEY UPDATE
                code = VALUES(code),
                description = VALUES(description)
            """,
            """
            CREATE TABLE IF NOT EXISTS status_lists (
                id          BIGINT AUTO_INCREMENT PRIMARY KEY,
                purpose     VARCHAR(32) NOT NULL,
                list_number INT NOT NULL,
                capacity    INT NOT NULL,
                next_index  INT NOT NULL,
                is_active   BOOLEAN NOT NULL DEFAULT TRUE,
                version     BIGINT NOT NULL DEFAULT 1,
                created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at  DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                UNIQUE KEY uq_status_lists_purpose_number (purpose, list_number)
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS certificate_status_entries (
                id              BIGINT AUTO_INCREMENT PRIMARY KEY,
                certificate_id  INT NULL,
                status_list_id  BIGINT NOT NULL,
                status_index    INT NOT NULL,
                status_id       TINYINT NOT NULL,
                revoked_at      DATETIME NULL,
                revoked_reason  VARCHAR(255) NULL,
                created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at      DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                UNIQUE KEY uq_certificate_status_certificate_id (certificate_id),
                UNIQUE KEY uq_certificate_status_slot (status_list_id, status_index),
                KEY idx_certificate_status_status_id (status_id),
                CONSTRAINT fk_certificate_status_certificate
                    FOREIGN KEY (certificate_id) REFERENCES issued_certificates(id),
                CONSTRAINT fk_certificate_status_list
                    FOREIGN KEY (status_list_id) REFERENCES status_lists(id),
                CONSTRAINT fk_certificate_status_catalog
                    FOREIGN KEY (status_id) REFERENCES credential_status_catalog(id)
            )
            """,
            """
            ALTER TABLE certificate_status_entries
            MODIFY COLUMN certificate_id INT NULL
            """,
        ),
    ),
    (
        "0003_revocation_certificate_id_nullable",
        (
            """
            ALTER TABLE certificate_status_entries
            MODIFY COLUMN certificate_id INT NULL
            """,
        ),
    ),
    (
        "0004_add_chain_id",
        (
            "ALTER TABLE issued_certificates ADD COLUMN chain_id INT NULL AFTER chain_type",
        ),
    ),
    (
        "0005_email_settings",
        (
            """
            CREATE TABLE IF NOT EXISTS email_settings (
                id                      TINYINT PRIMARY KEY DEFAULT 1,
                smtp_user               VARCHAR(255) NULL,
                smtp_password_encrypted TEXT NULL,
                updated_at              DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
            )
            """,
        ),
    ),
    (
        "0006_email_settings_smtp_credentials",
        (_add_smtp_credentials_columns,),
    ),
)


def run_migrations(conn_factory: Callable[[], pymysql.Connection]) -> None:
    with conn_factory() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS schema_migrations (
                    version     VARCHAR(128) PRIMARY KEY,
                    applied_at  DATETIME DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            cur.execute("SELECT version FROM schema_migrations")
            applied = {row["version"] for row in cur.fetchall()}

            for version, statements in MIGRATIONS:
                if version in applied:
                    continue
                for statement in statements:
                    if callable(statement):
                        statement(cur)
                    else:
                        cur.execute(statement)
                cur.execute("INSERT INTO schema_migrations (version) VALUES (%s)", (version,))
        conn.commit()
