#!/usr/bin/env python3
"""
Nomi Voice Bridge
-----------------
Linux application that:
  • Captures voice → Speech-to-Text
  • Sends text to official Nomi.ai REST API
  • Speaks Nomi's reply (Text-to-Speech)
  • Exposes a local REST API for other programs / future NEO integration

Usage examples:
  python main.py                  # Interactive voice mode
  python main.py --server         # Only run the local REST API
  python main.py --text "Hello"   # One-shot text message
"""

from __future__ import annotations
import argparse
import sys
import yaml
import json
from pathlib import Path
from datetime import datetime
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt

# Local imports
from bridge.nomi_client import NomiClient
from bridge.stt import SpeechToText
from bridge.tts import TextToSpeech
from bridge.audio import AudioRecorder
from bridge.server import run_server


console = Console()


class NomiVoiceBridge:
    def __init__(self, config_path: str = "config.yaml"):
        self.config_path = Path(config_path)
        self.config = self._load_config()
        self._validate_config()

        nomi_cfg = self.config["nomi"]
        self.nomi = NomiClient(
            api_key=nomi_cfg["api_key"],
            nomi_uuid=nomi_cfg.get("nomi_uuid", ""),
            base_url=nomi_cfg.get("base_url", "https://api.nomi.ai"),
        )

        stt_cfg = self.config.get("stt", {})
        self.stt = SpeechToText(
            model_name=stt_cfg.get("model", "base"),
            language=stt_cfg.get("language", "en"),
            device=stt_cfg.get("device", "cpu"),
        )

        tts_cfg = self.config.get("tts", {})
        self.tts = TextToSpeech(
            voice=tts_cfg.get("voice", "en-US-AriaNeural"),
            rate=tts_cfg.get("rate", "+0%"),
            volume=tts_cfg.get("volume", "+0%"),
        )

        audio_cfg = self.config.get("audio", {})
        self.recorder = AudioRecorder(
            sample_rate=audio_cfg.get("sample_rate", 16000),
            channels=audio_cfg.get("channels", 1),
            chunk_duration=audio_cfg.get("chunk_duration", 0.5),
            silence_threshold=audio_cfg.get("silence_threshold", 0.01),
            silence_duration=audio_cfg.get("silence_duration", 1.2),
            max_record_seconds=audio_cfg.get("max_record_seconds", 30),
        )

        self.log_conversations = self.config.get("bridge", {}).get("log_conversations", True)
        self.log_file = Path(self.config.get("bridge", {}).get("conversation_log", "conversations.jsonl"))

    def _load_config(self) -> dict:
        if not self.config_path.exists():
            console.print(f"[red]Config file not found: {self.config_path}[/red]")
            console.print("Please copy config.yaml and fill in your Nomi API key + Nomi UUID.")
            sys.exit(1)
        with open(self.config_path) as f:
            return yaml.safe_load(f)

    def _validate_config(self):
        key = self.config.get("nomi", {}).get("api_key", "")
        if not key or key.startswith("YOUR_"):
            console.print("[red]Please set a real Nomi API key in config.yaml[/red]")
            sys.exit(1)

    def send_to_nomi(self, text: str, context: str | None = None) -> str:
        """Send text (optionally with context) to Nomi and return the reply text."""
        message = text.strip()
        if not message:
            return ""

        prepend = self.config.get("bridge", {}).get("prepend_context", True)
        default_ctx = self.config.get("bridge", {}).get("default_context", "")
        ctx = context or default_ctx

        if prepend and ctx:
            full_message = f"[Context: {ctx}]\n{message}"
        else:
            full_message = message

        console.print(f"[cyan]→ Sending to Nomi:[/cyan] {message}")
        reply_obj = self.nomi.chat(full_message)
        reply = reply_obj.reply_text
        console.print(f"[green]← Nomi:[/green] {reply}")

        if self.log_conversations:
            self._log(message, reply)

        return reply

    def speak(self, text: str):
        console.print("[yellow]Speaking...[/yellow]")
        self.tts.speak(text)

    def listen_and_transcribe(self) -> str:
        audio = self.recorder.record_until_silence()
        if len(audio) == 0:
            return ""
        console.print("[yellow]Transcribing...[/yellow]")
        text = self.stt.transcribe(audio, sample_rate=self.recorder.sample_rate)
        console.print(f"[magenta]You said:[/magenta] {text}")
        return text

    def voice_loop(self):
        """Main interactive voice conversation loop."""
        console.print(Panel.fit(
            "[bold]Nomi Voice Bridge[/bold]\n"
            "Speak naturally. Pause when finished.\n"
            "Press Ctrl+C to quit.",
            title="Ready",
        ))

        # Quick health check
        if not self.nomi.health():
            console.print("[red]Warning: Cannot reach Nomi API. Check your key / network.[/red]")

        try:
            while True:
                console.print("\n[bold]Listening...[/bold] (speak now)")
                user_text = self.listen_and_transcribe()
                if not user_text:
                    console.print("[dim]No speech detected, try again.[/dim]")
                    continue

                reply = self.send_to_nomi(user_text)
                if reply:
                    self.speak(reply)

        except KeyboardInterrupt:
            console.print("\n[bold]Goodbye![/bold]")

    def _log(self, user: str, nomi: str):
        entry = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "user": user,
            "nomi": nomi,
        }
        with open(self.log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def main():
    parser = argparse.ArgumentParser(description="Nomi Voice Bridge")
    parser.add_argument("--config", default="config.yaml", help="Path to config file")
    parser.add_argument("--server", action="store_true", help="Run only the local REST API")
    parser.add_argument("--text", type=str, help="Send a single text message and exit")
    parser.add_argument("--list-nomis", action="store_true", help="List your Nomis and exit")
    parser.add_argument("--list-devices", action="store_true", help="List audio devices")
    args = parser.parse_args()

    bridge = NomiVoiceBridge(config_path=args.config)

    if args.list_devices:
        bridge.recorder.list_devices()
        return

    if args.list_nomis:
        nomis = bridge.nomi.list_nomis()
        console.print(Panel.fit(str(nomis), title="Your Nomis"))
        return

    if args.text:
        reply = bridge.send_to_nomi(args.text)
        bridge.speak(reply)
        return

    if args.server:
        srv = bridge.config.get("server", {})
        run_server(bridge, host=srv.get("host", "0.0.0.0"), port=srv.get("port", 8765))
        return

    # Default: interactive voice mode
    bridge.voice_loop()


if __name__ == "__main__":
    main()
