"""Terminal chat. The model runs locally through Ollama."""
import json
import urllib.request

from tools import TOOLS, call_tool

MODEL = "qwen3:1.7b"
URL = "http://127.0.0.1:11434/api/chat"
SYSTEM = (
    "You answer questions about this computer's hardware in short, plain English. "
    "Always call a tool before stating a hardware fact. Use only values from tool results. "
    "If a result has an error or lacks the answer, say you don't know and why. "
    "If a result has a note or warning, tell the user."
)
SPECS = [{"type": "function", "function": {"name": name, "description": desc,
          "parameters": {"type": "object", "properties": {}}}}
         for name, (_, desc) in TOOLS.items()]


def ask_model(messages):
    body = json.dumps({"model": MODEL, "messages": messages, "tools": SPECS,
                       "stream": False, "think": False,
                       "options": {"temperature": 0}}).encode()
    request = urllib.request.Request(URL, body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=300) as response:
        return json.load(response)["message"]


def answer(history):
    used_tool = False
    for _ in range(5):  # stop endless tool loops
        message = ask_model(history)
        history.append(message)
        calls = message.get("tool_calls")
        if not calls:
            text = message.get("content", "").strip() or "I don't know."
            return text if used_tool else text + "\n(No new system check was run.)"
        for call in calls:
            name = call["function"]["name"]
            result = call_tool(name)
            used_tool = True
            print(f"  [checked {name}: {json.dumps(result)}]")
            history.append({"role": "tool", "tool_name": name, "content": json.dumps(result)})
    return "I don't know. I could not finish checking."


def main():
    history = [{"role": "system", "content": SYSTEM}]
    print("Ask about your hardware. Type 'exit' to quit.")
    while True:
        try:
            question = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if question.lower() in ("exit", "quit"):
            break
        if not question:
            continue
        history.append({"role": "user", "content": question})
        try:
            print("Bot:", answer(history))
        except OSError as e:
            print(f"Bot: I can't reach the local model ({e}). Is Ollama running?")


if __name__ == "__main__":
    main()
