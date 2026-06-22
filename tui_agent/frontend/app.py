import os
import re
import asyncio
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.screen import Screen
from textual.containers import Container, Vertical, Horizontal
from textual.widgets import Input, Static, Label
from textual.message import Message
from textual import work

from tui_agent.backend.agent import AgentEngine, LLMClient
from tui_agent.backend.tools import ShellTool, FileOpsTool, WorkspaceTool

def clean_final_response(text: str) -> str:
    """Helper to strip thoughts, final response tags, and raw JSON blocks from UI text."""
    # Remove any markdown JSON blocks (tool calls) from the text to keep UI clean
    text_clean = re.sub(r"```json\s*.*?\s*```", "", text, flags=re.DOTALL).strip()
    # Remove any partial/unclosed JSON blocks at the end of the stream
    text_clean = re.sub(r"```json.*", "", text_clean, flags=re.DOTALL).strip()
    
    # Check for "Final Response:" or "Response:"
    for pattern in [r"final\s+response:\s*(.*)", r"response:\s*(.*)"]:
        match = re.search(pattern, text_clean, re.IGNORECASE | re.DOTALL)
        if match:
            return match.group(1).strip()
            
    # If it has "Thought:" prefix, strip it
    match_thought = re.match(r"thought:\s*(.*)", text_clean, re.IGNORECASE | re.DOTALL)
    if match_thought:
        return match_thought.group(1).strip()
        
    return text_clean

class MessageBubble(Static):
    """A flat minimalist message block matching the OpenCode theme (no border boxes)."""
    def __init__(self, sender: str, text: str, role: str, **kwargs):
        super().__init__(text, **kwargs)
        self.sender = sender
        self.role = role

    def on_mount(self) -> None:
        self.add_class(self.role)
        # Format display text as user prompt or standard agent response
        if self.role == "user":
            self.update(f"{self.sender}: {self.content}")
        elif self.role == "system":
            self.update(f"{self.content}")
        else:
            self.update(f"{self.content}")

class TerminalView(Static):
    """An embedded scrollable terminal view displaying commands and their output flatly."""
    def __init__(self, command: str, output: str, **kwargs):
        content = f"$ {command}\n{output}"
        super().__init__(content, **kwargs)
        self.command = command

class HomeScreen(Screen):
    """The landing screen showing the centered opencode logo and input."""
    def compose(self) -> ComposeResult:
        logo = (
            "██████   ██████  ███████  ███    ██   ██████   ██████  ██████   ███████\n"
            "██    ██ ██    ██ ██      ████   ██  ██       ██    ██ ██   ██  ██     \n"
            "██    ██ ██    ██ █████   ██ ██  ██  ██       ██    ██ ██    ██ █████  \n"
            "██    ██ ██    ██ ██      ██  ██ ██  ██       ██    ██ ██   ██  ██     \n"
            "██████   ██████  ███████  ██   ████   ██████   ██████  ██████   ███████"
        )
        
        # Build text display line
        model_name = self.app.config.get("model") or "DeepSeek V4 Flash Free"
        if model_name == "gpt-4o-mini":
            model_name = "GPT-4o-Mini"
        elif model_name == "gpt-4o":
            model_name = "GPT-4o"
        elif model_name == "claude-3-5-sonnet-20241022":
            model_name = "Claude 3.5 Sonnet"
        elif model_name == "gemini-1.5-flash":
            model_name = "Gemini 1.5 Flash"
            
        build_info = f"Build · {model_name} OpenCode Zen"
        
        with Container(id="home-screen"):
            with Vertical(id="home-container"):
                yield Static(logo, id="logo-view")
                with Vertical(id="home-input-block"):
                    yield Input(placeholder='Ask anything... "Fix a TODO in the codebase"', id="home-input")
                    with Horizontal(id="home-input-meta"):
                        yield Label(build_info, id="home-input-meta-left")
                        yield Label("tab agents   ctrl+p commands", id="home-input-meta-right")
                yield Static("[#e0af68]●[/] Tip Set agent temperature from [bold]0.0[/bold] (focused) to [bold]1.0[/bold] (creative)", id="home-tip")

    def on_mount(self) -> None:
        self.query_one("#home-input").focus()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        user_text = event.value.strip()
        if not user_text:
            return
        
        # Transition to ChatScreen and pass the initial prompt
        self.app.push_screen(ChatScreen(initial_prompt=user_text))

class ChatScreen(Screen):
    """The main split screen for workspace agent developer chat."""
    def __init__(self, initial_prompt: str = None, **kwargs):
        super().__init__(**kwargs)
        self.initial_prompt = initial_prompt

    def compose(self) -> ComposeResult:
        cwd_display = os.getcwd().replace(os.path.expanduser("~"), "~")
        
        model_name = self.app.config.get("model") or "DeepSeek V4 Flash Free"
        if model_name == "gpt-4o-mini":
            model_name = "GPT-4o-Mini"
        elif model_name == "gpt-4o":
            model_name = "GPT-4o"
        elif model_name == "claude-3-5-sonnet-20241022":
            model_name = "Claude 3.5 Sonnet"
            
        build_info = f"Build · {model_name} OpenCode Zen"

        with Horizontal(id="workspace-grid"):
            # Main Chat Area
            with Container(id="chat-container"):
                yield Vertical(id="chat-history")
                with Vertical(id="chat-input-block"):
                    with Vertical(id="chat-input-box"):
                        yield Input(id="chat-input")
                    with Horizontal(id="chat-input-meta"):
                        yield Label(build_info, id="home-input-meta-left")
                        yield Label("11.0K (5%)   ctrl+p commands", id="home-input-meta-right")
            
            # Right Sidebar
            with Container(id="sidebar"):
                with Vertical(id="sidebar-task", classes="sidebar-section"):
                    yield Label("Greeting and introduction", classes="sidebar-title")
                
                with Vertical(id="sidebar-context", classes="sidebar-section"):
                    yield Label("Context", classes="sidebar-title")
                    yield Label("10,959 tokens", classes="sidebar-value")
                    yield Label("5% used", classes="sidebar-value")
                    yield Label("$0.00 spent", classes="sidebar-value")
                
                with Vertical(id="sidebar-lsp", classes="sidebar-section"):
                    yield Label("LSP", classes="sidebar-title")
                    yield Label("LSPs are disabled", classes="sidebar-value")
                
                with Vertical(id="sidebar-footer"):
                    yield Label(cwd_display)
                    yield Label("[#9ece6a]●[/] OpenCode 1.17.9", id="sidebar-version-label")

    def on_mount(self) -> None:
        self.query_one("#chat-input").focus()
        
        # If there is an initial prompt from HomeScreen, submit it!
        if self.initial_prompt:
            chat_input = self.query_one("#chat-input")
            chat_input.value = self.initial_prompt
            self.post_message(Input.Submitted(chat_input, self.initial_prompt))

    def update_sidebar(self) -> None:
        """Helper to update the sidebar footer path dynamically."""
        shell_tool = next((t for t in self.app.tools if t.name == "shell"), None)
        cwd = shell_tool.cwd if shell_tool else os.getcwd()
        cwd_display = cwd.replace(os.path.expanduser("~"), "~")
        
        footer = self.query_one("#sidebar-footer")
        footer.query("Label")[0].update(cwd_display)

    @work
    async def on_input_submitted(self, event: Input.Submitted) -> None:
        user_text = event.value.strip()
        if not user_text:
            return
        event.input.value = ""
        event.input.disabled = True

        # Update sidebar task title
        task_title = user_text[:30] + "..." if len(user_text) > 30 else user_text
        task_title = task_title[0].upper() + task_title[1:] if task_title else ""
        self.query_one("#sidebar-task Label").update(task_title)

        history = self.query_one("#chat-history")
        history.mount(MessageBubble(sender="You", text=user_text, role="user"))
        history.scroll_end()

        # Run backend agent step
        engine = self.app.agent_engine

        def safe_next(g):
            try:
                return True, next(g), None
            except StopIteration as e:
                return False, None, e.value

        try:
            step_generator = engine.run_step(user_text)
            active_agent_bubble = None
            while True:
                has_next, step, return_val = await asyncio.to_thread(safe_next, step_generator)
                if not has_next:
                    final_msg = clean_final_response(return_val) if return_val else "Task completed successfully!"
                    if active_agent_bubble is not None:
                        active_agent_bubble.update(final_msg)
                    else:
                        history.mount(MessageBubble(sender="Agent", text=final_msg, role="assistant"))
                    history.scroll_end()
                    break

                if step["status"] == "thinking":
                    clean_thought = clean_final_response(step["thought"])
                    if active_agent_bubble is None:
                        active_agent_bubble = MessageBubble(sender="Agent", text=clean_thought, role="assistant")
                        history.mount(active_agent_bubble)
                    else:
                        active_agent_bubble.update(clean_thought)
                elif step["status"] == "calling_tool":
                    active_agent_bubble = None
                    cmd_or_args = step["args"].get("command") or step["args"]
                    history.mount(MessageBubble(
                        sender="System", 
                        text=f"% Calling tool: {step['tool']} {cmd_or_args}", 
                        role="system"
                    ))
                elif step["status"] == "tool_result":
                    active_agent_bubble = None
                    if step["tool"] == "shell":
                        history.mount(TerminalView(
                            command=step.get("args", {}).get("command", "unknown"), 
                            output=step["result"]
                        ))
                    else:
                        history.mount(MessageBubble(
                            sender="System", 
                            text=f"% Tool output ({step['tool']}):\n{step['result']}", 
                            role="system"
                        ))
                elif step["status"] == "tool_error":
                    active_agent_bubble = None
                    history.mount(MessageBubble(
                        sender="System", 
                        text=f"% Tool Error ({step['tool']}): {step['error']}", 
                        role="system"
                    ))
                history.scroll_end()
        except Exception as e:
            history.mount(MessageBubble(sender="System", text=f"Error: {e}", role="system"))
            history.scroll_end()
        finally:
            self.update_sidebar()
            event.input.disabled = False
            event.input.focus()

class AgentApp(App[None]):
    """The main TUI Coding Agent application class."""
    CSS_PATH = "styles.css"
    TITLE = "OpenCode"
    SUB_TITLE = "Interactive Autonomous Coding Companion"

    BINDINGS = [
        Binding("q", "quit", "Quit", show=True),
        Binding("ctrl+p", "palette", "Command Palette", show=False),
    ]

    def __init__(self, config: dict, **kwargs):
        super().__init__(**kwargs)
        self.config = config
        
        # Initialize Backend components
        self.tools = [ShellTool(), FileOpsTool(), WorkspaceTool()]
        self.llm_client = LLMClient(
            provider="google", 
            model_name=self.config.get("model", "gemini-1.5-flash"),
            api_keys=self.config.get("api_keys", {})
        )
        self.agent_engine = AgentEngine(llm_client=self.llm_client, tools=self.tools)

    def on_mount(self) -> None:
        self.push_screen(HomeScreen())
