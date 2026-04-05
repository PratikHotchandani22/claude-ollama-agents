#!/usr/bin/env python3
"""
Streaming Ollama API client for Claude Code agents.
Streams responses token-by-token so you can see output in real-time.

Usage:
  echo "your prompt" | python3 ollama_stream.py [--model MODEL] [--file PATH]...
  python3 ollama_stream.py --prompt "your prompt" [--model MODEL] [--file PATH]...

Options:
  --model MODEL    Ollama model name (default: qwen3.5:35b-a3b)
  --prompt TEXT     Prompt text (alternative to stdin)
  --file PATH      File(s) to include as context (can repeat)
  --stats          Print token stats at the end
"""

import sys
import json
import argparse
import urllib.request
import os

OLLAMA_URL = "http://localhost:11434/api/generate"
DEFAULT_MODEL = "qwen3.5:35b-a3b"
CODER_MODEL = "qwen2.5-coder:32b"
STATS_FILE = os.path.expanduser("~/.claude/scripts/agent_token_stats.json")


def load_stats():
    try:
        with open(STATS_FILE, "r") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {"total_calls": 0, "total_input_tokens": 0, "total_output_tokens": 0, "by_model": {}, "by_agent": {}}


def save_stats(stats):
    with open(STATS_FILE, "w") as f:
        json.dump(stats, f, indent=2)


def record_usage(model, agent, input_tokens, output_tokens):
    stats = load_stats()
    stats["total_calls"] = stats.get("total_calls", 0) + 1
    stats["total_input_tokens"] = stats.get("total_input_tokens", 0) + input_tokens
    stats["total_output_tokens"] = stats.get("total_output_tokens", 0) + output_tokens

    if model not in stats.get("by_model", {}):
        stats.setdefault("by_model", {})[model] = {"calls": 0, "input": 0, "output": 0}
    stats["by_model"][model]["calls"] += 1
    stats["by_model"][model]["input"] += input_tokens
    stats["by_model"][model]["output"] += output_tokens

    if agent and agent not in stats.get("by_agent", {}):
        stats.setdefault("by_agent", {})[agent] = {"calls": 0, "input": 0, "output": 0}
    if agent:
        stats["by_agent"][agent]["calls"] += 1
        stats["by_agent"][agent]["input"] += input_tokens
        stats["by_agent"][agent]["output"] += output_tokens

    save_stats(stats)


def stream_generate(prompt, model=DEFAULT_MODEL, show_stats=False, agent=None):
    payload = json.dumps({
        "model": model,
        "prompt": prompt,
        "stream": True
    }).encode("utf-8")

    req = urllib.request.Request(
        OLLAMA_URL,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    try:
        with urllib.request.urlopen(req, timeout=900) as resp:
            full_response = []
            input_tokens = 0
            output_tokens = 0

            for line in resp:
                line = line.decode("utf-8").strip()
                if not line:
                    continue
                try:
                    data = json.loads(line)
                    token = data.get("response", "")
                    if token:
                        print(token, end="", flush=True)
                        full_response.append(token)

                    if data.get("done"):
                        input_tokens = data.get("prompt_eval_count", 0)
                        output_tokens = data.get("eval_count", 0)
                        duration_ns = data.get("total_duration", 0)
                        duration_s = duration_ns / 1e9

                        if show_stats:
                            print(f"\n\n--- Stats ---")
                            print(f"Model: {model}")
                            print(f"Input tokens: {input_tokens}")
                            print(f"Output tokens: {output_tokens}")
                            print(f"Duration: {duration_s:.1f}s")
                            print(f"Speed: {output_tokens/max(duration_s,0.1):.1f} tok/s")

                        record_usage(model, agent, input_tokens, output_tokens)

                except json.JSONDecodeError:
                    continue

            print()  # Final newline
            return "".join(full_response)

    except urllib.error.URLError:
        print("ERROR: Cannot connect to Ollama at localhost:11434. Is it running?", file=sys.stderr)
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(description="Stream Ollama responses")
    parser.add_argument("--model", default=DEFAULT_MODEL, help=f"Model name (default: {DEFAULT_MODEL})")
    parser.add_argument("--prompt", default=None, help="Prompt text (or pipe via stdin)")
    parser.add_argument("--file", action="append", default=[], help="File(s) to include as context")
    parser.add_argument("--stats", action="store_true", help="Show token stats")
    parser.add_argument("--agent", default=None, help="Agent name for stats tracking")
    args = parser.parse_args()

    # Build prompt
    if args.prompt:
        prompt = args.prompt
    elif not sys.stdin.isatty():
        prompt = sys.stdin.read()
    else:
        print("Error: provide --prompt or pipe text via stdin", file=sys.stderr)
        sys.exit(1)

    # Prepend file contents as context
    if args.file:
        context_parts = []
        for fpath in args.file:
            try:
                with open(fpath, "r") as f:
                    content = f.read()
                context_parts.append(f"=== FILE: {fpath} ===\n{content}\n{'=' * 80}")
            except Exception as e:
                context_parts.append(f"=== FILE: {fpath} === ERROR: {e}")
        context = "\n\n".join(context_parts)
        prompt = f"CONTEXT FILES:\n\n{context}\n\nTASK:\n{prompt}"

    stream_generate(prompt, model=args.model, show_stats=args.stats, agent=args.agent)


if __name__ == "__main__":
    main()
