import os
import pytest
from tui_agent.backend.tools import ShellTool, FileOpsTool, WorkspaceTool

def test_shell_tool():
    tool = ShellTool()
    # Test simple echo command
    output = tool.execute("echo 'Hello World'")
    assert "Hello World" in output

def test_file_ops_tool(tmp_path):
    tool = FileOpsTool()
    test_file = tmp_path / "test.txt"
    
    # Test write action
    write_res = tool.execute("write", str(test_file), "line1\nline2\nline3")
    assert "Successfully wrote" in write_res
    assert test_file.read_text() == "line1\nline2\nline3"
    
    # Test read action
    read_res = tool.execute("read", str(test_file))
    assert read_res == "line1\nline2\nline3"
    
    # Test edit action
    edit_res = tool.execute("edit", str(test_file), "new_line", start_line=2, end_line=2)
    assert "Successfully edited" in edit_res
    assert test_file.read_text() == "line1\nnew_line\nline3"
