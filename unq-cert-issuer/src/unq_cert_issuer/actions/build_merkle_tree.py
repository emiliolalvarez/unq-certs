from __future__ import annotations

from ..merkle import MerkleTree
from ..pipeline.context import PipelineContext, PipelineError


class BuildMerkleTreeAction:
    @property
    def name(self) -> str:
        return "build_merkle_tree"

    def execute(self, context: PipelineContext) -> PipelineContext:
        tree = MerkleTree()

        for cert_data in context.certificates:
            if cert_data.certificate_hash is None:
                context.errors.append(
                    PipelineError(
                        action=self.name,
                        message=f"No hash for cert {cert_data.uid}",
                    )
                )
                return context
            tree.add_leaf(cert_data.certificate_hash)

        tree.make_tree()

        context.merkle_root_hex = tree.get_merkle_root()
        context.merkle_tree = tree

        return context
