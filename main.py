"""Interactive Strands Agent playground backed by local Ollama (qwen3:8b)."""

import argparse
import sys

from strands import Agent
from strands.models.ollama import OllamaModel

# Optional: Strands also ships vended tools such as python_repl, read, write, http_request.
# Example: from strands.vended_tools import python_repl
from tools import calculate, get_current_time, read_note, save_note, word_stats


def build_agent(model_id: str = "qwen3:8b", host: str = "http://localhost:11434") -> Agent:
    """Create a Strands Agent configured with a local Ollama model and custom tools."""
    ollama_model = OllamaModel(
        host=host,
        model_id=model_id,
        temperature=0.0,
    )

    return Agent(
        model=ollama_model,
        tools=[
            calculate,
            get_current_time,
            word_stats,
            save_note,
            read_note,
        ],
        system_prompt=(
            "You are a helpful local AI assistant running via Strands Agents and Ollama. "
            "Use your available tools whenever a task calls for math, time, text stats, or notes. "
            "Keep answers concise and clear."
        ),
    )


def run_demo(agent: Agent) -> None:
    """Run a quick single-turn prompt to verify Ollama + tool calling."""
    prompt = "What is (42 * 17) + 128, and what is the current local time?"
    print(f"Prompt: {prompt}\n")
    response = agent(prompt)
    print(f"\nAgent response:\n{response}")


def run_repl(agent: Agent) -> None:
    """Run an interactive terminal chat loop."""
    print("Strands + Ollama (qwen3:8b) Playground")
    print("Type 'exit' or 'quit' to stop.\n")

    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting.")
            break

        if not user_input:
            continue
        if user_input.lower() in {"exit", "quit"}:
            print("Goodbye!")
            break

        print()
        agent(user_input)
        print("\n")


def main() -> int:
    parser = argparse.ArgumentParser(description="Strands Agents + Ollama playground")
    parser.add_argument("--model", default="qwen3:8b", help="Ollama model ID (default: qwen3:8b)")
    parser.add_argument("--host", default="http://localhost:11434", help="Ollama server URL")
    parser.add_argument("--demo", action="store_true", help="Run a one-shot tool-calling demo and exit")
    args = parser.parse_args()

    agent = build_agent(model_id=args.model, host=args.host)
    if args.demo:
        run_demo(agent)
    else:
        run_repl(agent)
    return 0


if __name__ == "__main__":
    sys.exit(main())
