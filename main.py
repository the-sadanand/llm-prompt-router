"""
main.py — CLI entry point for the LLM Prompt Router.

Usage:
    # Interactive mode
    python main.py

    # Single message
    python main.py --message "how do I sort a list in Python?"

    # Run the built-in test suite
    python main.py --test
"""

from __future__ import annotations

import argparse
import sys
import textwrap

from router import handle_message

# ── ANSI colours ─────────────────────────────────────────────────────────────
RESET = "\033[0m"
BOLD = "\033[1m"
CYAN = "\033[96m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
MAGENTA = "\033[95m"
RED = "\033[91m"
DIM = "\033[2m"

INTENT_COLOURS = {
    "code": CYAN,
    "data": GREEN,
    "writing": MAGENTA,
    "career": YELLOW,
    "unclear": RED,
}

TEST_MESSAGES = [
    "how do i sort a list of objects in python?",
    "explain this sql query for me: SELECT AVG(salary) FROM employees GROUP BY dept",
    "This paragraph sounds awkward, can you help me fix it?",
    "I'm preparing for a job interview, any tips?",
    "what's the average of these numbers: 12, 45, 23, 67, 34",
    "Help me make this better.",
    "I need to write a function that takes a user id and returns their profile, but also i need help with my resume.",
    "hey",
    "Can you write me a poem about clouds?",
    "Rewrite this sentence to be more professional.",
    "I'm not sure what to do with my career.",
    "what is a pivot table",
    "fxi thsi bug pls: for i in range(10) print(i)",
    "How do I structure a cover letter?",
    "My boss says my writing is too verbose.",
]


# ── Formatting helpers ───────────────────────────────────────────────────────

def _badge(intent: str, confidence: float) -> str:
    colour = INTENT_COLOURS.get(intent, RESET)
    bar_len = int(confidence * 10)
    bar = "█" * bar_len + "░" * (10 - bar_len)
    return (
        f"{colour}{BOLD}[{intent.upper()}]{RESET} "
        f"{DIM}confidence {confidence:.0%} {bar}{RESET}"
    )


def _print_result(message: str, result: dict) -> None:
    print()
    print(f"{BOLD}{'─' * 60}{RESET}")
    print(f"{DIM}▶ {message[:120]}{'…' if len(message) > 120 else ''}{RESET}")
    print(_badge(result["intent"], result["confidence"]))
    print()
    wrapped = textwrap.fill(result["response"], width=72, subsequent_indent="  ")
    print(f"  {wrapped}")
    print(f"{BOLD}{'─' * 60}{RESET}")


# ── Modes ────────────────────────────────────────────────────────────────────

def run_interactive() -> None:
    print(f"\n{BOLD}{CYAN}🤖  LLM Prompt Router{RESET}")
    print(
        f"{DIM}Supported intents: code · data · writing · career | "
        "Tip: prefix with @intent to override\n"
        "Type 'quit' or Ctrl-C to exit.{RESET}\n"
    )
    while True:
        try:
            message = input(f"{BOLD}You:{RESET} ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBye!")
            break
        if not message:
            continue
        if message.lower() in {"quit", "exit", "q"}:
            print("Bye!")
            break
        result = handle_message(message)
        _print_result(message, result)


def run_single(message: str) -> None:
    result = handle_message(message)
    _print_result(message, result)


def run_tests() -> None:
    print(f"\n{BOLD}{CYAN}Running {len(TEST_MESSAGES)} test messages…{RESET}\n")
    for i, msg in enumerate(TEST_MESSAGES, 1):
        print(f"{DIM}[{i:02d}/{len(TEST_MESSAGES)}] Processing…{RESET}", end="\r")
        result = handle_message(msg)
        _print_result(msg, result)
    print(f"\n{GREEN}{BOLD}✓ All tests complete. Log written to route_log.jsonl{RESET}\n")


# ── Entry point ──────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(
        description="LLM-Powered Intent Router",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--message", "-m",
        help="Route a single message and exit.",
    )
    parser.add_argument(
        "--test", "-t",
        action="store_true",
        help="Run the built-in test suite of 15 messages.",
    )
    args = parser.parse_args()

    if args.test:
        run_tests()
    elif args.message:
        run_single(args.message)
    else:
        run_interactive()


if __name__ == "__main__":
    main()
