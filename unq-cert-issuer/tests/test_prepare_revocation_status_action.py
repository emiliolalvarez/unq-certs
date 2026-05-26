from __future__ import annotations

from unittest.mock import MagicMock, patch

from unq_cert_issuer.actions.prepare_revocation_status import PrepareRevocationStatusAction
from unq_cert_issuer.pipeline.context import CertificateData, PipelineContext


def test_prepare_revocation_status_sets_credential_status_on_unsigned() -> None:
    cert = CertificateData(uid="u1", unsigned_certificate={"id": "urn:uuid:u1"})
    settings = MagicMock()
    settings.revocation_list_capacity = 100000
    settings.revocation_base_url = "https://issuer.example/status/revocation"
    ctx = PipelineContext(certificates=[cert], config=settings)

    with patch("unq_cert_issuer.actions.prepare_revocation_status.reserve_revocation_slot", return_value=(55, 2, 9)) as reserve:
        result = PrepareRevocationStatusAction().execute(ctx)

    assert result.errors == []
    reserve.assert_called_once_with(capacity=100000)
    assert cert.revocation_entry_id == 55
    assert cert.unsigned_certificate["credentialStatus"]["statusListCredential"] == "https://issuer.example/status/revocation/2"
    assert cert.unsigned_certificate["credentialStatus"]["statusListIndex"] == "9"
