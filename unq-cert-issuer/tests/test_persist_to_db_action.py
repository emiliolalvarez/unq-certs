from __future__ import annotations

from unittest.mock import MagicMock, patch

from unq_cert_issuer.actions.persist_to_db import PersistToDbAction
from unq_cert_issuer.pipeline.context import CertificateData, PipelineContext


def test_persist_to_db_binds_reserved_slot() -> None:
    cert = CertificateData(
        uid="abc-123",
        unsigned_certificate={},
        signed_certificate={"id": "urn:uuid:abc-123", "type": ["VerifiableCredential"]},
        revocation_entry_id=77,
    )
    settings = MagicMock()
    settings.chain = "ethereum_sepolia"
    settings.chain_id = 11155111
    ctx = PipelineContext(certificates=[cert], config=settings, merkle_root_hex="0xaaa", tx_hash="0xbbb")

    with (
        patch("unq_cert_issuer.actions.persist_to_db.insert_certificate", return_value=42) as insert_mock,
        patch("unq_cert_issuer.actions.persist_to_db.bind_revocation_slot") as bind_mock,
        patch("unq_cert_issuer.actions.persist_to_db.release_revocation_slot") as release_mock,
        patch("unq_cert_issuer.actions.persist_to_db.CertificateRepository") as repo_cls,
    ):
        repo = repo_cls.return_value
        result = PersistToDbAction().execute(ctx)

    assert result.errors == []
    insert_mock.assert_called_once_with(
        body=cert.signed_certificate,
        merkle_root="0xaaa",
        tx_hash="0xbbb",
        chain_type=settings.chain,
        chain_id=11155111,
        filename="abc-123.json",
    )
    bind_mock.assert_called_once_with(entry_id=77, certificate_id=42)
    release_mock.assert_not_called()
    repo.update_body_by_id.assert_called_once()


def test_persist_to_db_appends_error_when_insert_fails() -> None:
    cert = CertificateData(
        uid="abc-123",
        unsigned_certificate={},
        signed_certificate={"id": "urn:uuid:abc-123"},
        revocation_entry_id=88,
    )
    settings = MagicMock()
    settings.chain = "ethereum_sepolia"
    settings.chain_id = 11155111
    ctx = PipelineContext(certificates=[cert], config=settings)

    with (
        patch("unq_cert_issuer.actions.persist_to_db.insert_certificate", side_effect=RuntimeError("db down")),
        patch("unq_cert_issuer.actions.persist_to_db.release_revocation_slot") as release_mock,
    ):
        result = PersistToDbAction().execute(ctx)

    assert len(result.errors) == 1
    assert "DB persist failed" in result.errors[0]
    release_mock.assert_called_once_with(88)
