# TUI Coding Agent

A professional terminal-based coding assistant and developer agent built using Python and the **Textual** TUI framework. It implements a ReAct loop to interactively run CLI commands, search workspaces, and edit files.

1) 


<img width="1851" height="1035" alt="1 (Edit)" src="https://github.com/user-attachments/assets/5efe5d4e-0751-45bf-b1eb-2fbc990e55e6" />

2) 

<img width="1920" height="1080" alt="2" src="https://github.com/user-attachments/assets/c77d7931-4496-4a7d-93e8-563e8d9f2507" />



## Features (Proposed)

*   **Interactive TUI Interface:** Formatted chat history, markdown rendering, streaming outputs, and live subprocess terminal viewer.
*   **ReAct Agent Loop:** Autonomous reasoning, tool invocation, and parsing of structured JSON actions.
*   **Persistent Shell Execution:** A state-preserving terminal session runner to manage directories and environment variables.
*   **Precise File Diff Engine:** Granular viewing and search-and-replace editing.
*   **Safety Approvals:** Pre-execution approval prompt for terminal commands and file system updates.

## Architecture Directory Structure

This project follows a standard Python package structure:

```
tui_agent/
├── pyproject.toml          # Package metadata & dependencies
├── README.md               # Documentation
├── LICENSE                 # Project license (MIT)
├── .gitignore              # Git patterns to ignore
├── .github/
│   └── workflows/
│       └── ci.yml          # GitHub Actions continuous integration
├── tui_agent/              # Main package namespace
│   ├── __init__.py
│   ├── main.py             # Entry point
│   ├── backend/            # Reasoning, LLM integration, and system tools
│   │   ├── __init__.py
│   │   ├── agent.py
│   │   ├── tools.py
│   │   └── utils.py
│   └── frontend/           # User Interface screens and styles
│       ├── __init__.py
│       ├── app.py
│       └── styles.css
└── tests/                  # Package unit tests
```

## Getting Started

### Prerequisites

Ensure you have Python 3.10+ and `uv` or `pip` installed.

### Environment Setup

Create a `.env` file in the root of the project with your LLM provider API keys:

```bash
GEMINI_API_KEY="your-gemini-key"
# Optional keys:
OPENAI_API_KEY="your-openai-key"
ANTHROPIC_API_KEY="your-anthropic-key"
```

### Installation

Install in editable mode with development dependencies:

```bash
uv pip install -e .
# or
pip install -e .
```

### Running the App

Run the app via any of the configured CLI entrypoints:

```bash
alx
# or
tui-agent
# or running directly via python
python -m tui_agent.main
```

### Running Tests

Run unit tests via:

```bash
pytest
# or running directly via python
python -m pytest
```
