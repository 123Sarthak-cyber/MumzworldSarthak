"""CLI entry point."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .classify import classify_return_reason
from .evals import render_eval_report, run_evals
from .models import ClassificationInput
from .ui import build_demo


def cmd_classify(args: argparse.Namespace) -> None:
    """Classify a single return reason."""
    input_data = ClassificationInput(
        reason_text=args.reason,
        order_id=args.order_id,
        customer_language_hint=args.language,
    )
    result = classify_return_reason(input_data)
    print(result.model_dump_json(indent=2, ensure_ascii=False))


def cmd_evals(args: argparse.Namespace) -> None:
    """Run the eval suite."""
    report = run_evals()
    markdown = render_eval_report(report)
    print(markdown)
    
    if args.output:
        Path(args.output).write_text(markdown, encoding="utf-8")
        print(f"\nEval report saved to {args.output}")
    
    if args.json:
        Path(args.json).write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"JSON report saved to {args.json}")


def cmd_demo(args: argparse.Namespace) -> None:
    """Launch the Gradio demo."""
    demo = build_demo()
    demo.launch(
        server_name="127.0.0.1",
        server_port=args.port,
        share=False,
    )


def main() -> None:
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        prog="mumzworld-classify",
        description="Mumzworld return reason classifier",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    
    # classify command
    classify_cmd = subparsers.add_parser("classify", help="Classify a return reason")
    classify_cmd.add_argument("reason", help="The return reason text (EN or AR)")
    classify_cmd.add_argument("--order-id", default="", help="Optional order ID for context")
    classify_cmd.add_argument("--language", choices=["english", "arabic"], help="Language hint")
    classify_cmd.set_defaults(func=cmd_classify)
    
    # evals command
    evals_cmd = subparsers.add_parser("evals", help="Run the eval suite")
    evals_cmd.add_argument("--output", help="Save markdown report to file")
    evals_cmd.add_argument("--json", help="Save JSON report to file")
    evals_cmd.set_defaults(func=cmd_evals)
    
    # demo command
    demo_cmd = subparsers.add_parser("demo", help="Launch the web demo")
    demo_cmd.add_argument("--port", type=int, default=7860, help="Port for Gradio server")
    demo_cmd.set_defaults(func=cmd_demo)
    
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
