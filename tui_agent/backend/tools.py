import os
import subprocess
import fnmatch
from abc import ABC, abstractmethod

class BaseTool(ABC):
    """Abstract base class for all tools available to the TUI agent."""
    @property
    @abstractmethod
    def name(self) -> str:
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        pass

    @abstractmethod
    def execute(self, **kwargs) -> str:
        pass

class ShellTool(BaseTool):
    """Tool to execute commands in a shell environment."""
    @property
    def name(self) -> str:
        return "shell"

    @property
    def description(self) -> str:
        return "Execute commands in a bash/zsh shell. Supports persistent working directories."

    def __init__(self):
        self.cwd = os.getcwd()

    def execute(self, command: str) -> str:
        try:
            wrapped_command = f"{command}\necho \"___CWD___:$(pwd)\""
            result = subprocess.run(
                wrapped_command,
                shell=True,
                text=True,
                capture_output=True,
                cwd=self.cwd
            )
            output = result.stdout
            if result.stderr:
                output += f"\nStderr:\n{result.stderr}"

            # Parse new working directory and clean the output
            new_cwd = self.cwd
            clean_output_lines = []
            for line in output.splitlines():
                if line.startswith("___CWD___:"):
                    new_cwd = line[len("___CWD___:") :].strip()
                else:
                    clean_output_lines.append(line)

            if os.path.isdir(new_cwd):
                self.cwd = new_cwd

            final_output = "\n".join(clean_output_lines).strip()
            return final_output if final_output else "[Command completed with no output]"
        except Exception as e:
            return f"Execution error: {str(e)}"

class FileOpsTool(BaseTool):
    """Tool for reading, writing, and editing files."""
    @property
    def name(self) -> str:
        return "file_ops"

    @property
    def description(self) -> str:
        return "Read, write, or apply edits to local files. Actions: 'read', 'write', 'edit'."

    def execute(self, action: str, path: str, content: str = "", start_line: int = 1, end_line: int = -1) -> str:
        path = os.path.abspath(path)
        if action == "read":
            if not os.path.exists(path):
                return f"Error: File '{path}' does not exist."
            try:
                with open(path, "r", encoding="utf-8") as f:
                    lines = f.readlines()
                total = len(lines)
                end = end_line if end_line != -1 else total
                return "".join(lines[start_line - 1 : end])
            except Exception as e:
                return f"Error reading file: {str(e)}"

        elif action == "write":
            try:
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "w", encoding="utf-8") as f:
                    f.write(content)
                return f"Successfully wrote content to '{path}'"
            except Exception as e:
                return f"Error writing file: {str(e)}"

        elif action == "edit":
            try:
                if not os.path.exists(path):
                    return f"Error: File '{path}' does not exist."
                with open(path, "r", encoding="utf-8") as f:
                    lines = f.readlines()
                total = len(lines)
                if start_line < 1 or start_line > total:
                    return f"Error: start_line {start_line} is out of bounds (1 to {total})."
                actual_end = end_line if end_line != -1 else start_line
                if actual_end < start_line or actual_end > total:
                    return f"Error: end_line {actual_end} is out of bounds ({start_line} to {total})."
                new_lines = [line + "\n" for line in content.splitlines()]
                lines[start_line - 1 : actual_end] = new_lines
                with open(path, "w", encoding="utf-8") as f:
                    f.writelines(lines)
                return f"Successfully edited '{path}' from line {start_line} to {actual_end}."
            except Exception as e:
                return f"Error editing file: {str(e)}"

        return f"Unknown file action: '{action}'"

class WorkspaceTool(BaseTool):
    """Tool for querying the files and folders inside the workspace directory."""
    @property
    def name(self) -> str:
        return "workspace"

    @property
    def description(self) -> str:
        return "Find files or search text across files in the workspace."

    def execute(self, action: str, query: str = "", path: str = ".") -> str:
        if action == "list_files":
            output = []
            for root, dirs, files in os.walk(path):
                dirs[:] = [d for d in dirs if d not in (".git", "__pycache__", ".venv", "node_modules")]
                for file in files:
                    output.append(os.path.relpath(os.path.join(root, file), path))
            return "\n".join(output) if output else "No files found."

        elif action == "find":
            output = []
            for root, dirs, files in os.walk(path):
                dirs[:] = [d for d in dirs if d not in (".git", "__pycache__", ".venv", "node_modules")]
                for file in fnmatch.filter(files, query):
                    output.append(os.path.relpath(os.path.join(root, file), path))
            return "\n".join(output) if output else f"No matches found for '{query}'"

        return f"Unknown action: '{action}'"
