import hashlib
import json
import tempfile
import unittest
from pathlib import Path


class RagBridgeTests(unittest.TestCase):
    def _issuer(self, root: Path):
        from web_ingestion.integrity import load_or_create_issuer

        return load_or_create_issuer(root / "issuer")

    def _promoted_receipt(self, root: Path, *, digest: str) -> tuple[Path, object]:
        from web_ingestion.integrity import sign_record

        issuer = self._issuer(root)
        record = sign_record(
            {
                "promotion_state": "promoted",
                "content_sha256": digest,
                "purpose": "fixture",
                "source_url": "https://example.com/",
            },
            issuer,
        )
        path = root / "promoted.json"
        path.write_text(json.dumps(record), encoding="utf-8")
        return path, issuer.public_key

    def _unsigned_receipt(self, root: Path, *, digest: str) -> Path:
        path = root / "unsigned.json"
        path.write_text(
            json.dumps(
                {
                    "promotion_state": "promoted",
                    "content_sha256": digest,
                    "purpose": "fixture",
                    "source_url": "https://example.com/",
                }
            ),
            encoding="utf-8",
        )
        return path

    def test_prepare_requires_an_explicitly_promoted_receipt(self):
        from web_ingestion.bridge import BridgeError, RagBridge

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            receipt = root / "staged.json"
            receipt.write_text(json.dumps({"promotion_state": "staged"}), encoding="utf-8")
            public_key = self._issuer(root).public_key
            with self.assertRaises(BridgeError):
                RagBridge(root).prepare(receipt, explicit_confirmation=True, public_key=public_key)

    def test_prepare_refuses_a_hand_written_promoted_receipt(self):
        from web_ingestion.bridge import BridgeError, RagBridge

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            digest = hashlib.sha256(b"forged").hexdigest()
            receipt = self._unsigned_receipt(root, digest=digest)
            public_key = self._issuer(root).public_key
            with self.assertRaisesRegex(BridgeError, "not authentic"):
                RagBridge(root).prepare(receipt, explicit_confirmation=True, public_key=public_key)

    def test_prepare_refuses_a_receipt_signed_by_another_issuer(self):
        from web_ingestion.bridge import BridgeError, RagBridge

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            digest = hashlib.sha256(b"content").hexdigest()
            receipt, _ = self._promoted_receipt(root, digest=digest)
            other_public_key = self._issuer(root / "other").public_key
            with self.assertRaisesRegex(BridgeError, "issuer_key_mismatch"):
                RagBridge(root).prepare(
                    receipt, explicit_confirmation=True, public_key=other_public_key
                )

    def test_delivery_requires_confirmation_and_matching_in_memory_content(self):
        from web_ingestion.bridge import BridgeError, RagBridge

        content = "body remains only in memory"
        digest = hashlib.sha256(content.encode()).hexdigest()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            receipt, public_key = self._promoted_receipt(root, digest=digest)
            bridge = RagBridge(root)
            with self.assertRaises(BridgeError):
                bridge.deliver_from_memory(
                    receipt,
                    content,
                    sink=lambda _: None,
                    explicit_confirmation=False,
                    public_key=public_key,
                )
            with self.assertRaises(BridgeError):
                bridge.deliver_from_memory(
                    receipt,
                    "tampered",
                    sink=lambda _: None,
                    explicit_confirmation=True,
                    public_key=public_key,
                )

    def test_delivery_passes_a_redacted_receipt_and_in_memory_content_to_explicit_sink(self):
        from web_ingestion.bridge import RagBridge

        content = "body remains only in memory"
        digest = hashlib.sha256(content.encode()).hexdigest()
        delivered = []
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            receipt, public_key = self._promoted_receipt(root, digest=digest)
            result = RagBridge(root).deliver_from_memory(
                receipt,
                content,
                sink=delivered.append,
                explicit_confirmation=True,
                public_key=public_key,
            )

        self.assertEqual(result["status"], "delivered")
        self.assertEqual(delivered[0]["content"], content)
        self.assertNotIn("content", result)
        self.assertEqual(result["content_sha256"], digest)

    def test_delivery_refuses_a_hand_written_promoted_receipt(self):
        from web_ingestion.bridge import BridgeError, RagBridge

        content = "body remains only in memory"
        digest = hashlib.sha256(content.encode()).hexdigest()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            receipt = self._unsigned_receipt(root, digest=digest)
            public_key = self._issuer(root).public_key
            with self.assertRaisesRegex(BridgeError, "not authentic"):
                RagBridge(root).deliver_from_memory(
                    receipt,
                    content,
                    sink=lambda _: None,
                    explicit_confirmation=True,
                    public_key=public_key,
                )
