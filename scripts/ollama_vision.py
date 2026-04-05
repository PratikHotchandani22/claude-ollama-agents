#!/usr/bin/env python3
"""
Streaming Ollama vision API client for Claude Code agents.
Sends an image + prompt to a vision model and streams the analysis.

Usage:
  python3 ollama_vision.py --image PATH --prompt "What is in this image?" [--model MODEL]
"""

import sys
import json
import base64
import argparse
import urllib.request
import os

OLLAMA_URL = "http://localhost:11434/api/generate"
DEFAULT_VISION_MODEL = "qwen2.5vl:7b"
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
    stats.setdefault("by_model", {}).setdefault(model, {"calls": 0, "input": 0, "output": 0})
    stats["by_model"][model]["calls"] += 1
    stats["by_model"][model]["input"] += input_tokens
    stats["by_model"][model]["output"] += output_tokens
    if agent:
        stats.setdefault("by_agent", {}).setdefault(agent, {"calls": 0, "input": 0, "output": 0})
        stats["by_agent"][agent]["calls"] += 1
        stats["by_agent"][agent]["input"] += input_tokens
        stats["by_agent"][agent]["output"] += output_tokens
    save_stats(stats)


def analyze_image(image_path, prompt, model, show_stats=False, agent=None):
    if not os.path.exists(image_path):
        print(f"ERROR: Image not found: {image_path}", file=sys.stderr)
        sys.exit(1)

    with open(image_path, "rb") as f:
        image_b64 = base64.b64encode(f.read()).decode("utf-8")

    payload = json.dumps({
        "model": model,
        "prompt": prompt,
        "images": [image_b64],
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
                    if data.get("done"):
                        input_tokens = data.get("prompt_eval_count", 0)
                        output_tokens = data.get("eval_count", 0)
                        duration_s = data.get("total_duration", 0) / 1e9
                        if show_stats:
                            print(f"\n\n--- Stats ---")
                            print(f"Model: {model}")
                            print(f"Image: {image_path}")
                            print(f"Input tokens: {input_tokens}")
                            print(f"Output tokens: {output_tokens}")
                            print(f"Duration: {duration_s:.1f}s")
                        record_usage(model, agent, input_tokens, output_tokens)
                except json.JSONDecodeError:
                    continue
            print()
    except urllib.error.URLError:
        print("ERROR: Cannot connect to Ollama at localhost:11434. Is it running?", file=sys.stderr)
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(description="Analyze an image with a local vision model")
    parser.add_argument("--image", required=True, help="Absolute path to image file")
    parser.add_argument("--prompt", required=True, help="What to ask about the image")
    parser.add_argument("--model", default=DEFAULT_VISION_MODEL, help=f"Vision model (default: {DEFAULT_VISION_MODEL})")
    parser.add_argument("--stats", action="store_true", help="Show token stats")
    parser.add_argument("--agent", default=None, help="Agent name for stats tracking")
    args = parser.parse_args()

    analyze_image(args.image, args.prompt, args.model, show_stats=args.stats, agent=args.agent)


if __name__ == "__main__":
    main()
