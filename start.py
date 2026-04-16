#!/usr/bin/env python3
"""
CloudWhisper · 云心私语 — Quick Start Script
Run this after installing dependencies and configuring your .env file.

Usage:
    python start.py                  # Interactive mode
    python start.py --demo          # Demo mode (no API key needed)
    python start.py --api           # Start API server only
    python start.py --chat <msg>    # Single chat message
"""

import argparse
import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def print_banner():
    banner = r"""
     ☁️ CloudWhisper · 云心私语
     Emotional Companion AI Framework
    
    Type your messages below. Press Ctrl+C to exit.
    """
    print(banner)


async def chat_demo():
    """Run an interactive demo session."""
    from src.core.dialogue_engine import DialogueEngine
    from src.characters.base import CharacterRegistry

    print_banner()

    # Show available characters
    registry = CharacterRegistry()
    print("Available characters:")
    for char in registry.list():
        print(f"  [{char.id}] {char.display_name} — {char.description[:50]}...")
    print()

    # Select character
    char_id = input("Choose a character (press Enter for 'cloudy'): ").strip() or "cloudy"
    try:
        engine = registry.create_engine(char_id)
    except KeyError:
        print(f"Character '{char_id}' not found, using 'cloudy'")
        engine = registry.create_engine("cloudy")

    user_id = "demo_user"
    user_name = input("Your name (optional): ").strip() or None

    print(f"\n💬 Starting conversation with {engine.character.display_name}...")
    print("(Type 'quit' to exit, 'switch <id>' to change character)\n")

    while True:
        try:
            user_msg = input("You: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\n\n👋 Goodbye! Take care~")
            break

        if not user_msg:
            continue

        if user_msg.lower() in ["quit", "exit", "退出"]:
            print(f"{engine.character.name}: Take care! I'm always here when you need me~ 💙")
            break

        if user_msg.lower().startswith("switch "):
            new_char = user_msg.split(" ", 1)[1].strip()
            try:
                engine = registry.create_engine(new_char)
                print(f"✨ Switched to {engine.character.display_name}")
            except KeyError:
                print(f"Character '{new_char}' not found")
            continue

        print(f"\n{engine.character.display_name}: ", end="", flush=True)
        response = await engine.chat(user_id=user_id, message=user_msg, user_name=user_name)
        print(response)
        print()


async def start_api():
    """Start the FastAPI server."""
    import uvicorn
    from src.api.server import create_app
    from src.config import get_settings

    settings = get_settings()
    print(f"Starting CloudWhisper API server on {settings.api_host}:{settings.api_port}")
    print(f"📖 Docs: http://localhost:{settings.api_port}/docs")
    print(f"📖 ReDoc: http://localhost:{settings.api_port}/redoc\n")

    app = create_app()
    uvicorn.run(
        app,
        host=settings.api_host,
        port=settings.api_port,
        log_level=settings.log_level.lower(),
        reload=False,
    )


async def single_chat(message: str):
    """Send a single message and print the response."""
    from src.core.dialogue_engine import DialogueEngine

    print_banner()
    engine = DialogueEngine()
    print(f"Sending: {message}\n")
    response = await engine.chat(user_id="cli_user", message=message)
    print(f"CloudWhisper: {response}")


def main():
    parser = argparse.ArgumentParser(
        description="CloudWhisper · 云心私语 — Emotional Companion AI"
    )
    parser.add_argument("--demo", action="store_true", help="Run interactive demo")
    parser.add_argument("--api", action="store_true", help="Start API server")
    parser.add_argument("--chat", type=str, metavar="MSG", help="Send a single message")
    args = parser.parse_args()

    if args.api:
        asyncio.run(start_api())
    elif args.chat:
        asyncio.run(single_chat(args.chat))
    elif args.demo:
        asyncio.run(chat_demo())
    else:
        # Default: interactive demo
        asyncio.run(chat_demo())


if __name__ == "__main__":
    main()
