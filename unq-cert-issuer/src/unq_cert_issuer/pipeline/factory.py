from __future__ import annotations

from .action import Action
from .context import CertificateData, PipelineContext
from .runner import PipelineRunner
from ..actions.canonicalize import CanonicalizeAction
from ..actions.prepare_revocation_status import PrepareRevocationStatusAction
from ..actions.hash import HashAction
from ..actions.build_merkle_tree import BuildMerkleTreeAction
from ..actions.ensure_balance import EnsureBalanceAction
from ..actions.create_transaction import CreateTransactionAction
from ..actions.sign_transaction import SignTransactionAction
from ..actions.broadcast_transaction import BroadcastTransactionAction
from ..actions.wait_confirmation import WaitConfirmationAction
from ..actions.generate_proofs import GenerateProofsAction
from ..actions.attach_proofs import AttachProofsAction
from ..actions.persist_to_db import PersistToDbAction
from ..actions.save_certificates import SaveCertificatesAction
from ..actions.generate_pdf import GeneratePdfAction
from ..config import IssuerSettings
from ..ethereum import EthereumConnector


def build_default_pipeline(settings: IssuerSettings, save: bool = True) -> PipelineRunner:
    actions: list[Action] = [
        PrepareRevocationStatusAction(),
        CanonicalizeAction(),
        HashAction(),
        BuildMerkleTreeAction(),
        EnsureBalanceAction(),
        CreateTransactionAction(),
        SignTransactionAction(),
        BroadcastTransactionAction(),
        WaitConfirmationAction(),
        GenerateProofsAction(),
        AttachProofsAction(),
        PersistToDbAction(),
    ]

    if save:
        actions.append(SaveCertificatesAction())

    if settings.generate_pdf and save:
        actions.append(GeneratePdfAction())

    return PipelineRunner(actions)


def build_context(
    certificates: list[dict],
    settings: IssuerSettings,
    ethereum: EthereumConnector,
) -> PipelineContext:
    cert_data_list = []
    for cert in certificates:
        uid = cert.get("id", "").replace("urn:uuid:", "")
        cert_data_list.append(
            CertificateData(uid=uid, unsigned_certificate=cert)
        )

    return PipelineContext(
        certificates=cert_data_list,
        config=settings,
        ethereum=ethereum,
    )
