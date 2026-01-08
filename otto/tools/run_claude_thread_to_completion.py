import argparse
import asyncio
import os

from dotenv import load_dotenv

from research.libtmux_test import ClaudeTUI
from research.pushover_client import send_message_async


def parse_args():
    arg_parser = argparse.ArgumentParser()
    arg_parser.add_argument('--pwd', type=str, help="the current working directory")
    arg_parser.add_argument('--tmux-session', '-ts', type=str, help="the tmux session name")
    arg_parser.add_argument('--tmux-window', '-tw', type=str, help="the tmux window name")
    return arg_parser.parse_args()


async def _main():
    args = parse_args()
    if args.tmux_session and args.tmux_window:
        claude = ClaudeTUI(tmux_session_name=args.tmux_session, tmux_window_name=args.tmux_window)
    else:
        claude = ClaudeTUI.from_current_tmux(create_new_window=False)
    claude.pwd = args.pwd or os.getcwd()
    try:
        await claude.ensure_claude_finishes_todo_list(
            prompt="Keep going on your todo list, please remember to check your work with 'make all'")
    finally:
        await send_message_async("Claude has finished running to completion.")


if __name__ == '__main__':
    load_dotenv()
    asyncio.run(_main())
