from __future__ import annotations

from merkletools import MerkleTools

from ..pipeline.context import PipelineContext, PipelineError


class BuildMerkleTreeAction:
    @property
    def name(self) -> str:
        return "build_merkle_tree"

    def execute(self, context: PipelineContext) -> PipelineContext:
        hashes = []
        for cert_data in context.certificates:
            if cert_data.certificate_hash is None:
                context.errors.append(
                    PipelineError(
                        action=self.name,
                        message=f"No hash for cert {cert_data.uid}",
                    )
                )
                return context
            hashes.append(cert_data.certificate_hash)

        tree = MerkleTools(hash_type="sha256")
        for h in hashes:
            tree.add_leaf(h, do_hash=False)
        tree.make_tree()

        context.merkle_root_hex = tree.get_merkle_root()
        context.merkle_tree = tree

        return context
