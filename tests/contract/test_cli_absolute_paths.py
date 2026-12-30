import unittest


class CliAbsolutePathTests(unittest.TestCase):
    def test_documented_absolute_path_arguments_require_an_absolute_path(self):
        import io
        from contextlib import redirect_stderr

        from web_ingestion.cli import build_parser

        parser = build_parser()
        cases = [
            (
                "--stage-root",
                [
                    "ingest",
                    "--url",
                    "https://example.com/",
                    "--purpose",
                    "fixture",
                    "--mode",
                    "static",
                    "--max-pages",
                    "1",
                    "--timeout-seconds",
                    "30",
                    "--stage-root",
                    "REL",
                ],
            ),
            (
                "--stage-root",
                ["promote", "--stage-root", "REL", "--receipt", "/tmp/r.json", "--confirm"],
            ),
            (
                "--stage-root",
                [
                    "attest-receipt",
                    "--stage-root",
                    "REL",
                    "--receipt",
                    "/tmp/r.json",
                    "--out",
                    "/tmp/o.json",
                ],
            ),
            (
                "--bridge-root",
                [
                    "prepare-rag",
                    "--bridge-root",
                    "REL",
                    "--receipt",
                    "/tmp/r.json",
                    "--public-key",
                    "/tmp/k.pem",
                    "--confirm",
                ],
            ),
            ("--evidence", ["validate-workloads", "--evidence", "REL"]),
        ]
        for option, argv in cases:
            with self.subTest(command=argv[0]):
                stderr = io.StringIO()
                with redirect_stderr(stderr), self.assertRaises(SystemExit) as caught:
                    parser.parse_args(argv)
                self.assertEqual(caught.exception.code, 2)
                self.assertIn(f"argument {option}: path must be absolute", stderr.getvalue())
                absolute = ["/tmp/abs" if value == "REL" else value for value in argv]
                parsed = parser.parse_args(absolute)
                attribute = option.lstrip("-").replace("-", "_")
                self.assertEqual(str(getattr(parsed, attribute)), "/tmp/abs")
