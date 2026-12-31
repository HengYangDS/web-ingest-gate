"""The single explicit command-line entry point for Web Ingest Gate."""

from __future__ import annotations

import argparse
import json
import shlex
import subprocess
import sys
from pathlib import Path

from . import declarations
from .attestation import PAYLOAD_TYPE, envelope_for_receipt, verify_envelope
from .bridge import BridgeError, RagBridge
from .contracts import IngestionError, IngestionRequest
from .controller import IngestionController
from .integrity import IntegrityError, load_issuer, load_public_key, verify_record
from .policy import PromotionError
from .presentation import Problem, Result, emit
from .runtime import RuntimeFailure, stage_with_firecrawl
from .schema import SchemaValidationError
from .staging import StageStore, receipt_kind
from .validation import ValidationFailure, validate_authorized_workloads

REFUSAL_IMPACT = {
    "ingest": "The ingest did not report a staging receipt ready to promote.",
    "promote": "The staging receipt was not promoted.",
    "prepare-rag": "No bridge manifest was written.",
    "validate-workloads": "No validation evidence was recorded.",
    "verify-receipt": "The receipt was not verified as a staged, promoted or refusal receipt "
    "with the supplied issuer key.",
    "attest-receipt": "No DSSE attestation was written for the receipt.",
    "verify-attestation": "The attestation was not verified against the supplied issuer key.",
}

REFUSAL_FIX = {
    "ingest": "Correct the reported condition, check any receipt already under the stage root, "
    "then run web-ingest ingest again.",
}

# Domain failures, schema validation, adapter runtime errors, malformed input or payloads and
# transport, subprocess or file-system errors are refusals; anything else still propagates as a
# defect.  ValueError covers a JSON decoding failure in an adapter payload;
# subprocess.SubprocessError covers a runtime command that times out or cannot start.
REFUSAL_ERRORS = (
    IngestionError,
    PromotionError,
    BridgeError,
    IntegrityError,
    ValidationFailure,
    RuntimeFailure,
    SchemaValidationError,
    ValueError,
    OSError,
    RuntimeError,
    subprocess.SubprocessError,
)


def _absolute_path(value: str) -> Path:
    path = Path(value)
    if not path.is_absolute():
        raise argparse.ArgumentTypeError("path must be absolute")
    return path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    output = argparse.ArgumentParser(add_help=False)
    output.add_argument(
        "--json", action="store_true", help="write the machine document even on a terminal"
    )
    subcommands = parser.add_subparsers(dest="command", required=True)
    ingest = subcommands.add_parser(
        "ingest", parents=[output], help="admit, collect, and stage one request"
    )
    ingest.add_argument("--url", required=True)
    ingest.add_argument("--purpose", required=True)
    ingest.add_argument("--mode", required=True, choices=sorted(declarations.mode_routes()))
    ingest.add_argument("--max-pages", type=int, required=True)
    ingest.add_argument("--timeout-seconds", type=float, required=True)
    ingest.add_argument("--stage-root", required=True, type=_absolute_path)
    promote = subcommands.add_parser(
        "promote", parents=[output], help="explicitly promote one staging receipt"
    )
    promote.add_argument("--stage-root", required=True, type=_absolute_path)
    promote.add_argument("--receipt", required=True, type=Path)
    promote.add_argument("--confirm", action="store_true")
    bridge = subcommands.add_parser(
        "prepare-rag", parents=[output], help="prepare a body-redacted bridge manifest only"
    )
    bridge.add_argument("--bridge-root", required=True, type=_absolute_path)
    bridge.add_argument("--receipt", required=True, type=Path)
    bridge.add_argument("--public-key", required=True, type=Path)
    bridge.add_argument("--confirm", action="store_true")
    validate = subcommands.add_parser(
        "validate-workloads",
        parents=[output],
        help="run the reviewed workload set and write one body-redacted evidence record",
    )
    validate.add_argument("--evidence", required=True, type=_absolute_path)
    verify = subcommands.add_parser(
        "verify-receipt",
        parents=[output],
        help="verify one receipt's issuer signature offline against a public key file",
    )
    verify.add_argument("--receipt", required=True, type=Path)
    verify.add_argument("--public-key", required=True, type=Path)
    attest = subcommands.add_parser(
        "attest-receipt",
        parents=[output],
        help="map one signed receipt to an in-toto Statement in a DSSE envelope",
    )
    attest.add_argument("--stage-root", required=True, type=_absolute_path)
    attest.add_argument("--receipt", required=True, type=Path)
    attest.add_argument("--out", required=True, type=Path)
    verify_attestation = subcommands.add_parser(
        "verify-attestation",
        parents=[output],
        help="verify one DSSE attestation offline against a public key file",
    )
    verify_attestation.add_argument("--attestation", required=True, type=Path)
    verify_attestation.add_argument("--public-key", required=True, type=Path)
    return parser


def request_from_args(args: argparse.Namespace) -> IngestionRequest:
    return IngestionRequest(
        url=args.url,
        purpose=args.purpose,
        mode=args.mode,
        max_pages=args.max_pages,
        timeout_seconds=args.timeout_seconds,
    )


def _refusal(command: str, error: Exception) -> Result:
    return Result(
        command=command,
        ok=False,
        problem=Problem(
            title=f"{command} refused",
            evidence=str(error),
            impact=REFUSAL_IMPACT[command],
            fix=REFUSAL_FIX.get(
                command, f"Correct the reported condition and run web-ingest {command} again."
            ),
        ),
    )


def _execute(args: argparse.Namespace) -> Result:
    if args.command == "ingest":
        request = request_from_args(args)
        if request.mode == "static":
            outcome = IngestionController().ingest(request, stage_root=args.stage_root)
        else:
            # Admission runs once, before the disposable topology is allocated.
            admitted = IngestionController().preflight(request, stage_root=args.stage_root)
            outcome = stage_with_firecrawl(request, args.stage_root, admitted=admitted)
        receipts = tuple(str(path) for path in outcome.stage_receipts)
        fields: tuple[tuple[str, object], ...] = (
            ("stage_receipt", receipts[0]),
            ("route", outcome.route),
        )
        if len(receipts) > 1:
            fields = (
                ("stage_receipt", receipts[0]),
                ("stage_receipts", list(receipts)),
                ("route", outcome.route),
            )
        return Result(
            command="ingest",
            ok=True,
            fields=fields,
            next_command=shlex.join(
                [
                    "web-ingest",
                    "promote",
                    "--stage-root",
                    str(args.stage_root),
                    "--receipt",
                    receipts[0],
                    "--confirm",
                ]
            ),
        )
    if args.command == "promote":
        receipt = StageStore(args.stage_root).promote(
            args.receipt, explicit_confirmation=args.confirm
        )
        return Result(
            command="promote",
            ok=True,
            fields=(("promotion_receipt", str(receipt)),),
        )
    if args.command == "prepare-rag":
        manifest = RagBridge(args.bridge_root).prepare(
            args.receipt,
            explicit_confirmation=args.confirm,
            public_key=load_public_key(args.public_key),
        )
        return Result(
            command="prepare-rag",
            ok=True,
            fields=(("bridge_manifest", str(manifest)),),
        )
    if args.command == "validate-workloads":
        return Result(
            command="validate-workloads",
            ok=True,
            fields=(("evidence", str(validate_authorized_workloads(args.evidence))),),
        )
    if args.command == "verify-receipt":
        document = json.loads(args.receipt.read_text(encoding="utf-8"))
        if not isinstance(document, dict):
            raise IntegrityError("receipt_not_an_object")
        verify_record(document, load_public_key(args.public_key))
        return Result(
            command="verify-receipt",
            ok=True,
            fields=(
                ("receipt", str(args.receipt)),
                ("verified", "true"),
                ("receipt_kind", receipt_kind(document)),
            ),
        )
    if args.command == "attest-receipt":
        issuer = load_issuer(args.stage_root / "issuer")
        document = json.loads(args.receipt.read_text(encoding="utf-8"))
        if not isinstance(document, dict):
            raise IntegrityError("receipt_not_an_object")
        verify_record(document, issuer.public_key)
        envelope = envelope_for_receipt(document, issuer)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(
            json.dumps(envelope, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        return Result(
            command="attest-receipt",
            ok=True,
            fields=(("attestation", str(args.out)), ("payload_type", PAYLOAD_TYPE)),
        )
    if args.command == "verify-attestation":
        document = json.loads(args.attestation.read_text(encoding="utf-8"))
        if not isinstance(document, dict):
            raise IntegrityError("dsse_envelope_malformed")
        statement = verify_envelope(document, load_public_key(args.public_key))
        return Result(
            command="verify-attestation",
            ok=True,
            fields=(
                ("attestation", str(args.attestation)),
                ("verified", "true"),
                ("predicate_type", str(statement.get("predicateType"))),
            ),
        )
    raise AssertionError(f"unknown command {args.command}")


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(list(sys.argv[1:] if argv is None else argv))
    try:
        result = _execute(args)
    except REFUSAL_ERRORS as error:
        result = _refusal(args.command, error)
    emit(result, json_output=args.json)
    return 0 if result.ok else 1
