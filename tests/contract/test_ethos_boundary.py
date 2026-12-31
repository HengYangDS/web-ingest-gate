import ast
import tomllib
import unittest
from pathlib import Path


class EthosAdopterBoundaryTests(unittest.TestCase):
    def test_adopter_binding_uses_canonical_identity_and_native_proof_gates(self):
        root = Path(__file__).resolve().parents[2]
        profile_path = root / ".ethos" / "profile.toml"
        profile = profile_path.read_text(encoding="utf-8")
        profile_data = tomllib.loads(profile)
        self.assertIn('profile_id = "web-ingest-gate"', profile)
        self.assertFalse(
            {
                "schema_version",
                "profile_version",
                "ethos_contract_version",
                "repository",
                "roots",
            }
            & set(profile_data)
        )
        self.assertEqual(
            profile_data["proof"]["code_correctness_gates"],
            [gate["id"] for gate in profile_data["proof"]["gates"]],
        )
        gates = {gate["id"]: gate for gate in profile_data["proof"]["gates"]}
        self.assertEqual(
            {
                axis: gates[gate_id].get("providers")
                for axis, gate_id in profile_data["proof"]["code_correctness_map"].items()
            },
            {
                "behavior": ["provider.code-behavior"],
                "static-analysis": ["provider.code-static"],
            },
        )
        # The repository paradigm fixes the branch roles and the commit signature, so the
        # repository needs no workspace binding.
        self.assertFalse((root / ".ethos" / "workspace.toml").exists())

    def test_openspec_material_paths_cover_every_governed_home(self):
        root = Path(__file__).resolve().parents[2]
        profile = tomllib.loads((root / ".ethos" / "profile.toml").read_text(encoding="utf-8"))
        self.assertEqual(
            sorted(profile["openspec"]["material_paths"]),
            sorted(
                [
                    "evidence/benchmarks/**",
                    "evidence/claims/**",
                    "evidence/verification/**",
                    "docs/architecture/**",
                    "docs/decisions/**",
                    "docs/evidence/**",
                    "docs/guides/**",
                    "docs/history/**",
                    "docs/plans/**",
                    "docs/reference/**",
                    "docs/README.md",
                    ".ethos/profile.toml",
                    ".ethos/release.toml",
                    ".config/mise/config.toml",
                    "CHANGELOG.md",
                    "tests/contract/**",
                    "openspec/**",
                ]
            ),
        )

    def test_governance_closeout_capability_is_canonical_and_archive_only(self):
        root = Path(__file__).resolve().parents[2]
        specs = root / "openspec" / "specs"
        self.assertTrue((specs / "governance-closeout" / "spec.md").is_file())
        self.assertEqual(
            sorted(path.name for path in specs.glob("*/*") if path.name != "spec.md"),
            [],
        )
        self.assertFalse(
            (root / "openspec" / "changes" / "2026-07-15-governance-closeout").exists()
        )

    def test_runtime_imports_only_the_declared_module_allowlist(self):
        # The runtime is independent of the ETHOS product and of undeclared dependencies: its
        # absolute top-level imports are exactly the standard library and the two runtime
        # dependencies it imports, certifi, cryptography and trafilatura.
        root = Path(__file__).resolve().parents[2]
        imported = set()
        for path in (root / "src" / "web_ingestion").rglob("*.py"):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node, ast.Import):
                    imported.update(alias.name.split(".")[0] for alias in node.names)
                elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                    imported.add(node.module.split(".")[0])
        self.assertEqual(
            imported,
            {
                "__future__",
                "argparse",
                "base64",
                "binascii",
                "certifi",
                "collections",
                "contextlib",
                "cryptography",
                "dataclasses",
                "datetime",
                "hashlib",
                "html",
                "http",
                "importlib",
                "ipaddress",
                "json",
                "logging",
                "math",
                "os",
                "pathlib",
                "posixpath",
                "re",
                "secrets",
                "shlex",
                "signal",
                "socket",
                "ssl",
                "subprocess",
                "sys",
                "tempfile",
                "threading",
                "time",
                "trafilatura",
                "typing",
                "unicodedata",
                "urllib",
            },
        )


if __name__ == "__main__":
    unittest.main()
