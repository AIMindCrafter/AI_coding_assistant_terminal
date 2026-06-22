import os
import re
import json
import logging
from typing import Generator, Any, Tuple, Optional

SYSTEM_PROMPT = """You are a terminal-based autonomous coding agent. 
You solve user requests by executing commands in a persistent shell environment, reading and editing files, and inspecting outputs.

For each step:
1. State your Thought process on what to do.
2. If you need information or to perform an action, trigger a tool call using this JSON format:
```json
{
  "tool": "tool_name",
  "args": {
    "arg1": "value1"
  }
}
```

Available Tools:
- shell: Run terminal commands.
- file_ops: Read, edit, or diff file contents.
- workspace: Find files or run search patterns.
"""

class LLMClient:
    """Wrapper class for communicating with different LLM providers."""
    def __init__(self, provider: str = "google", model_name: str = "gemini-1.5-flash", api_keys: dict = None):
        self.api_keys = api_keys or {}
        self.model_name = model_name or "gemini-1.5-flash"
        self.provider = provider or "google"

        # Resolve keys from dict or environment
        google_key = self.api_keys.get("google") or os.getenv("GEMINI_API_KEY")
        anthropic_key = self.api_keys.get("anthropic") or os.getenv("ANTHROPIC_API_KEY")
        openai_key = self.api_keys.get("openai") or os.getenv("OPENAI_API_KEY")

        if google_key and not self.api_keys.get("google"):
            self.api_keys["google"] = google_key
        if anthropic_key and not self.api_keys.get("anthropic"):
            self.api_keys["anthropic"] = anthropic_key
        if openai_key and not self.api_keys.get("openai"):
            self.api_keys["openai"] = openai_key

        # Resolve provider based on model name and available keys
        lower_model = self.model_name.lower()
        if "claude" in lower_model:
            self.provider = "anthropic"
        elif "gpt" in lower_model or lower_model.startswith("o1") or lower_model.startswith("o3"):
            self.provider = "openai"
        elif "gemini" in lower_model:
            self.provider = "google"
        else:
            # Fallback detection if model name doesn't match standard prefixes
            if self.api_keys.get("anthropic"):
                self.provider = "anthropic"
            elif self.api_keys.get("openai"):
                self.provider = "openai"
            elif self.api_keys.get("google"):
                self.provider = "google"

        # Apply key-presence fallback logic if provider is google but no key is set
        if self.provider == "google" and not self.api_keys.get("google"):
            if self.api_keys.get("anthropic"):
                self.provider = "anthropic"
                self.model_name = os.getenv("ANTHROPIC_MODEL") or "claude-3-5-sonnet-20241022"
                logging.getLogger("tui_agent").warning(f"GEMINI_API_KEY missing. Falling back to Anthropic with model {self.model_name}.")
            elif self.api_keys.get("openai"):
                self.provider = "openai"
                self.model_name = os.getenv("OPENAI_MODEL") or "gpt-4o"
                logging.getLogger("tui_agent").warning(f"GEMINI_API_KEY missing. Falling back to OpenAI with model {self.model_name}.")

    def generate_stream(self, prompt: str) -> Generator[str, None, None]:
        if self.provider == "google":
            key = self.api_keys.get("google")
            if not key:
                raise ValueError("GEMINI_API_KEY is not set. Please set it in your environment or .env file.")
            import google.generativeai as genai
            genai.configure(api_key=key)
            model = genai.GenerativeModel(self.model_name)
            response = model.generate_content(prompt, stream=True)
            for chunk in response:
                if chunk.text:
                    yield chunk.text

        elif self.provider == "anthropic":
            key = self.api_keys.get("anthropic")
            if not key:
                raise ValueError("ANTHROPIC_API_KEY is not set. Please set it in your environment or .env file.")
            import anthropic
            base_url = os.getenv("ANTHROPIC_BASE_URL")
            client = anthropic.Anthropic(api_key=key, base_url=base_url)
            with client.messages.stream(
                model=self.model_name,
                max_tokens=4096,
                messages=[{"role": "user", "content": prompt}]
            ) as stream:
                for text in stream.text_stream:
                    yield text

        elif self.provider == "openai":
            key = self.api_keys.get("openai")
            if not key:
                raise ValueError("OPENAI_API_KEY is not set. Please set it in your environment or .env file.")
            import openai
            base_url = os.getenv("OPENAI_BASE_URL")
            client = openai.OpenAI(api_key=key, base_url=base_url)
            response = client.chat.completions.create(
                model=self.model_name,
                messages=[{"role": "user", "content": prompt}],
                stream=True
            )
            for chunk in response:
                if chunk.choices and chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
        else:
            raise ValueError(f"Unknown or unsupported provider: {self.provider}")

class LLMParser:
    """Helper class to extract and parse tool invocations from LLM textual outputs."""
    @staticmethod
    def parse_action(text: str) -> Tuple[Optional[str], Optional[dict]]:
        pattern = r"```json\s*(.*?)\s*```"
        match = re.search(pattern, text, re.DOTALL)
        if not match:
            return None, None
        try:
            action_data = json.loads(match.group(1).strip())
            return action_data.get("tool"), action_data.get("args", {})
        except json.JSONDecodeError:
            return None, None

class AgentEngine:
    """Core ReAct (Reasoning and Acting) execution loop wrapper."""
    def __init__(self, llm_client: Any, tools: list, system_prompt: str = SYSTEM_PROMPT):
        self.llm = llm_client
        self.tools = {tool.name: tool for tool in tools}
        self.system_prompt = system_prompt
        self.logger = logging.getLogger("tui_agent.backend.agent")

    def run_step(self, user_prompt: str) -> Generator[dict, None, str]:
        history = []
        max_steps = 10
        
        def build_react_prompt():
            prompt = f"{self.system_prompt}\n\nUser Request: {user_prompt}\n"
            if history:
                prompt += "\nHistory of actions taken:\n"
                for step_idx, step in enumerate(history):
                    prompt += f"\n--- Step {step_idx + 1} ---\n"
                    prompt += f"Thought: {step['thought']}\n"
                    if step.get('tool'):
                        prompt += f"Action: ```json\n{{\"tool\": \"{step['tool']}\", \"args\": {json.dumps(step['args'])}\n}}\n```\n"
                        prompt += f"Observation: {step['observation']}\n"
            prompt += "\nState your next Thought and JSON Action (or final response if complete):\nThought: "
            return prompt

        for step_idx in range(max_steps):
            prompt = build_react_prompt()
            
            try:
                yield {"status": "thinking", "thought": "Thinking..."}
                stream = self.llm.generate_stream(prompt)
                
                collected_chunks = []
                import time
                for chunk in stream:
                    for char in chunk:
                        collected_chunks.append(char)
                        full_response = "".join(collected_chunks)
                        yield {"status": "thinking", "thought": full_response}
                        time.sleep(0.01)
            except Exception as e:
                self.logger.exception("LLM generation failed")
                return f"LLM generation failed: {e}"

            tool_name, tool_args = LLMParser.parse_action(full_response)
            
            if tool_name:
                yield {"status": "calling_tool", "tool": tool_name, "args": tool_args}
                
                if tool_name in self.tools:
                    try:
                        observation = self.tools[tool_name].execute(**tool_args)
                        yield {"status": "tool_result", "tool": tool_name, "args": tool_args, "result": observation}
                    except Exception as e:
                        observation = f"Error executing tool: {str(e)}"
                        yield {"status": "tool_error", "tool": tool_name, "args": tool_args, "error": observation}
                else:
                    observation = f"Error: Tool '{tool_name}' is not available."
                    yield {"status": "tool_error", "tool": tool_name, "args": tool_args, "error": observation}
                
                history.append({
                    "thought": full_response,
                    "tool": tool_name,
                    "args": tool_args,
                    "observation": observation
                })
            else:
                return full_response

        return "Reached maximum step limit without a final answer."
