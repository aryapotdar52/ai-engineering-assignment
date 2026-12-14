# Submission: AI Engineering interview problems

- Problem 1 (design): see DESIGN.md
- Problem 2 (build): hardware Q&A assistant, described below

## Run
    sudo apt install -y pciutils dmidecode
    ollama pull qwen3:1.7b
    sudo -v            # optional, allows RAM slot details
    python3 chat.py

Tests: `python3 -m unittest test_tools.py`

## How it works
Question -> local model picks a tool -> Python runs a fixed command -> structured JSON -> model answers.
Chat history is kept, so follow-ups such as "and the GPU?" work.

## Choices
- **Safety:** allow-list of tools that take no arguments, fixed commands, no shell, timeouts.
- **Permissions:** the app is not run as root. Only dmidecode uses `sudo -n`, which never prompts.
- **Accuracy:** temperature 0, tool results shown to the user, errors returned instead of guesses.
  A small model can still misread data, so the raw result is the source of truth.
- **Portability:** missing tools are reported.
- **Privacy:** the model runs on the machine; the app only calls 127.0.0.1.

## Limitations
- Developed on WSL (Ubuntu), where disks, RAM and GPU reflect the virtual machine, and
  motherboard slot data is generally unavailable.
- Small model chosen for low memory; a larger one should choose tools more reliably.
