import asyncio
import json
import os.path
from enum import Enum

import libtmux
from pydantic import BaseModel

_CLAUDE_CMD = 'node'
_DELAY = 0.1
_DEFAULT_CONTINUE_PROMPT = 'continue with your todo list'


class TmuxManager:
    def __init__(self, session_name: str = "dev", window_name: str = "bot"):
        self.server = libtmux.Server()
        # Try to get an existing session, create if not found
        try:
            self.session = self.server.sessions.get(session_name=session_name)
        except:
            self.session = None
        if not self.session:
            try:
                self.session = self.server.new_session(session_name)
            except libtmux.exc.TmuxSessionExists:
                self.session = self.server.sessions.get(session_name=session_name)
        self.window = self.session.active_window or self.session.new_window(attach=False, window_name=window_name)
        self.pane = self.window.active_pane

    @classmethod
    def from_current_session(cls, window_name: str | None = None):
        """Create TmuxManager using the current tmux session.

        Args:
            window_name: Optional window name to find or create. If None, uses active window.

        Returns:
            TmuxManager instance connected to current session

        Raises:
            RuntimeError: If not running inside a tmux session
        """
        import os

        # Check if we're inside a tmux session
        tmux_env = os.environ.get('TMUX')
        if not tmux_env:
            raise RuntimeError("Not running inside a tmux session")

        # Parse session ID from TMUX env variable
        # Format: /tmp/tmux-1000/default,4795,0 where last part is session ID
        try:
            session_id = tmux_env.split(',')[-1]
        except (IndexError, ValueError):
            raise RuntimeError(f"Could not parse TMUX environment variable: {tmux_env}")

        # Get server and session
        server = libtmux.Server()
        session = server.get_by_id(f'${session_id}')

        if not session:
            raise RuntimeError(f"Could not find session with ID: ${session_id}")

        # Create instance and set attributes directly
        instance = cls.__new__(cls)
        instance.server = server
        instance.session = session

        # Handle window selection
        if window_name:
            # Try to find existing window with this name
            instance.window = None
            for window in session.windows:
                if window.window_name == window_name:
                    instance.window = window
                    break

            # Create window if not found
            if not instance.window:
                instance.window = session.new_window(attach=False, window_name=window_name)
        else:
            # Use active window
            instance.window = session.active_window
            if not instance.window:
                instance.window = session.new_window(attach=False, window_name="bot")

        instance.pane = instance.window.active_pane
        return instance

    async def ctrl_c(self, twice: bool = True):
        self.pane.send_keys("C-c")
        await asyncio.sleep(_DELAY)
        if not twice:
            return
        self.pane.send_keys("C-c")
        await asyncio.sleep(_DELAY)

    async def send_command(self, command: str):
        self.pane.send_keys(command)
        await asyncio.sleep(_DELAY)
        self.pane.send_keys("", enter=True)
        await asyncio.sleep(_DELAY)

    async def get_text(self, start: int = -200):
        return self.pane.capture_pane(start=start, end=None)


class ClaudeTodoStatus(str, Enum):
    Pending = 'pending'
    InProgress = 'in_progress'
    Completed = 'completed'


class ClaudeMode(str, Enum):
    Plan = 'plan'
    BypassPermissions = 'bypass_permissions'
    AcceptEdits = 'accept_edits'
    Normal = 'normal'


class ClaudeTodo(BaseModel):
    id: str | None = None
    content: str
    status: ClaudeTodoStatus


class ClaudeTUI:

    def __init__(self, tmux_session_name: str = "dev", tmux_window_name: str = "bot"):
        self.tmux = TmuxManager(session_name=tmux_session_name, window_name=tmux_window_name)
        self.in_claude = False
        self.pwd = None

    @classmethod
    def from_current_tmux(cls, create_new_window: bool = True):
        tmux_manager = TmuxManager.from_current_session()
        # First check the current window for claude panes
        claude_pane = None
        if tmux_manager.window:
            for pane in tmux_manager.window.panes:
                if _CLAUDE_CMD in pane.pane_current_command:
                    claude_pane = pane
                    break
        # If not found in the current window, search all windows
        if not claude_pane:
            for window in tmux_manager.session.windows:
                for pane in window.panes:
                    if _CLAUDE_CMD in pane.pane_current_command:
                        claude_pane = pane
                        tmux_manager.window = window
                        break
                if claude_pane:
                    break
        if claude_pane:
            # Found a pane with claude - use it and set focus
            tmux_manager.pane = claude_pane
            # Set focus to this pane so subsequent commands go there
            claude_pane.select()
        elif create_new_window:
            # No claude pane found - create a new window for claude
            tmux_manager.window = tmux_manager.session.new_window(attach=False, window_name="claude")
            tmux_manager.pane = tmux_manager.window.active_pane
        else:
            # Use the current window /pane (already set by from_current_session)
            pass

        # Create a ClaudeTUI instance with the configured tmux_manager
        instance = cls.__new__(cls)
        instance.tmux = tmux_manager
        instance.in_claude = False
        instance.pwd = None

        # Check if claude is already running in the selected pane
        if tmux_manager.pane and _CLAUDE_CMD in tmux_manager.pane.pane_current_command:
            instance.in_claude = True

        return instance



    async def start(
        self,
        pwd: str | None = None,
    ):
        # quit any existing claude code session
        await self.tmux.ctrl_c(twice=True)
        if pwd:
            self.tmux.pane.send_keys(f"cd {pwd}", enter=True)
        else:
            while not pwd or not os.path.exists(pwd):
                self.tmux.pane.send_keys("pwd", enter=True)
                await asyncio.sleep(_DELAY)
                pwd = (await self.tmux.get_text())[-2].strip()
        if not os.path.exists(pwd):
            raise ValueError("PWD does not exist")
        self.pwd = pwd
        self.tmux.pane.send_keys("claude --dangerously-skip-permissions", enter=True)
        await asyncio.sleep(1.0)
        self.in_claude = True

    async def switch_model(self, model_name: str):
        if model_name not in {"opus", "sonnet"}:
            raise ValueError("Invalid model name")
        if not self.in_claude:
            raise RuntimeError("Not in Claude TUI session")
        await self.tmux.send_command(f'/model {model_name}')

    async def is_claude_working(self, n_samples: int = 5) -> bool:
        samples = []
        for _ in range(n_samples):
            samples.append(await self.tmux.get_text(start=-200))
            await asyncio.sleep(_DELAY)

        return not all(x == samples[0] for x in samples)

    async def wait_for_claude_to_finish(self):
        while await self.is_claude_working():
            await asyncio.sleep(_DELAY)

    async def send_command_and_wait(self, command: str):
        await self.tmux.send_command(command)
        await self.wait_for_claude_to_finish()

    async def get_project_dir(self):
        if not self.pwd:
            raise RuntimeError("PWD not set")
        pwd = self.pwd.replace(os.path.sep, '-')
        project_dir = os.path.expanduser(f'~/.claude/projects/{pwd}')
        return project_dir

    async def get_current_project_jsonl(self) -> str | None:
        project_dir = await self.get_project_dir()
        json_l_files = [fn for fn in os.listdir(project_dir) if fn.endswith('.jsonl')]
        latest_m_time = 0
        latest_file = None
        for fn in json_l_files:
            full_path = os.path.join(project_dir, fn)
            m_time = os.path.getmtime(full_path)
            if m_time > latest_m_time:
                latest_m_time = m_time
                latest_file = full_path
        return latest_file

    async def get_current_todo_list(self) -> list[ClaudeTodo] | None:
        config = await self.get_current_project_jsonl()
        uuid = config.split(os.path.sep)[-1].split('.')[0]
        todo_path = os.path.expanduser(f'~/.claude/todos/{uuid}-agent-{uuid}.json')
        if not os.path.exists(todo_path):
            return None
        with open(todo_path, 'r') as f:
            todo_list = json.load(f)
        return [ClaudeTodo(**todo) for todo in todo_list]

    async def ensure_claude_finishes_todo_list(self, prompt: str = _DEFAULT_CONTINUE_PROMPT):
        while True:
            todo_list = await self.get_current_todo_list()
            if not todo_list:
                break
            if all(todo.status == ClaudeTodoStatus.Completed for todo in todo_list):
                break
            todo_items = "\n".join(
                [f"- [ ] {todo.content}" for todo in todo_list if todo.status != ClaudeTodoStatus.Completed])
            print(f"Claude is still working on the todo list, sending continue prompt...\n\n{todo_items}\n")
            await self.send_command_and_wait(prompt)

    async def get_current_mode(self) -> ClaudeMode | None:
        """
        Detect Claude's current mode based on terminal output.
        
        Returns:
            ClaudeMode.Plan if plan mode is on
            ClaudeMode.BypassPermissions if bypass permissions are on
            ClaudeMode.AcceptEdits if accept edits are on
            ClaudeMode.Normal if no special mode is detected
            None if Claude is not running or text capture fails
        """
        if not self.in_claude:
            return None

        try:
            # Capture recent terminal output
            pane_text = await self.tmux.get_text(start=-50)
            if not pane_text:
                return None

            # Join all lines into a single string for searching
            text_content = '\n'.join(pane_text)

            # Check for mode indicators in order of specificity
            if '⏸ plan mode on' in text_content:
                return ClaudeMode.Plan
            elif '⏵⏵ bypass permissions on' in text_content:
                return ClaudeMode.BypassPermissions
            elif '⏵⏵ accept edits on' in text_content:
                return ClaudeMode.AcceptEdits
            else:
                return ClaudeMode.Normal

        except Exception:
            return None

    async def set_current_mode(self, target_mode: ClaudeMode):
        """
        Set Claude to the specified mode using shift+tab navigation.
        
        Args:
            target_mode: The desired ClaudeMode to switch to
        """
        if not self.in_claude:
            raise RuntimeError("Not in Claude TUI session")

        current_mode = await self.get_current_mode()
        if current_mode is None:
            raise RuntimeError("Could not detect current mode")

        if current_mode == target_mode:
            return

        # Define mode cycle order (BTab cycles through these)
        mode_cycle = [
            ClaudeMode.BypassPermissions,
            ClaudeMode.Normal,
            ClaudeMode.AcceptEdits,
            ClaudeMode.Plan
        ]

        # Find current and target positions in the cycle
        try:
            current_index = mode_cycle.index(current_mode)
            target_index = mode_cycle.index(target_mode)
        except ValueError:
            raise ValueError(f"Invalid mode: {current_mode} or {target_mode}")

        # Calculate the optimal number of shift+tab presses
        if target_index >= current_index:
            shift_tab_count = target_index - current_index
        else:
            shift_tab_count = len(mode_cycle) - current_index + target_index

        # Send BTab (shift+tab) the calculated number of times
        for _ in range(shift_tab_count):
            self.tmux.pane.send_keys("BTab")
            await asyncio.sleep(_DELAY)

        # Confirm we're in the correct mode
        await asyncio.sleep(_DELAY * 2)  # Extra delay for mode to settle
        final_mode = await self.get_current_mode()

        if final_mode != target_mode:
            raise RuntimeError(f"Failed to switch to {target_mode}. Current mode: {final_mode}")



async def main():
    claude_tui = ClaudeTUI()
    await claude_tui.start()
    await claude_tui.switch_model("sonnet")
    mode = await claude_tui.get_current_mode()
    await claude_tui.set_current_mode(ClaudeMode.Plan)
    new_mode = await claude_tui.get_current_mode()

    # await claude_tui.send_command_and_wait(
    #     "Add some bogus todos to your todo list, and return early. Don't do anything else.")
    # todo_list = await claude_tui.get_current_todo_list()
    # await claude_tui.ensure_claude_finishes_todo_list()
    print()

    # await claude_tui.wait_for_claude_to_finish()
    # is_finished = not await claude_tui.is_claude_working()
    # config = await claude_tui.get_current_project_jsonl()


if __name__ == '__main__':
    asyncio.run(main())
