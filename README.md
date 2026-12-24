# Nomi Voice Bridge

A Linux application that turns your computer into a **voice interface + local API gateway** for Nomi.ai.

It does three things:

1. **Voice ↔ Text**  
   - Listens to your microphone (Speech-to-Text with Whisper)  
   - Speaks Nomi’s replies (Text-to-Speech with Edge TTS)

2. **Talks to the official Nomi REST API**  
   - Uses the real `https://api.nomi.ai` endpoints

3. **Exposes a local REST API**  
   - So other programs (or a future 1X NEO integration) can send/receive messages through the same bridge

---

## Features

- Local Whisper STT (no cloud required for speech recognition)
- High-quality neural TTS (Edge TTS)
- Official Nomi API support (`/v1/nomis/.../chat`)
- Simple silence detection for natural turn-taking
- Local FastAPI server (`/chat`, `/speak`, `/health`, `/nomis`)
- Conversation logging
- Configurable context injection (useful when the bridge is used by a robot)

---

## Requirements

- Linux (tested on Ubuntu 22.04 / 24.04 and similar)
- Python 3.10+
- Microphone + speakers/headphones
- FFmpeg (needed by pydub / audio playback)

```bash
# System packages (Ubuntu/Debian)
sudo apt update
sudo apt install -y python3-pip python3-venv portaudio19-dev ffmpeg
```

---

## Quick Start

```bash
# 1. Clone / enter the project
cd nomi-voice-bridge

# 2. Create virtual environment
python3 -m venv venv
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure
cp config.yaml config.local.yaml   # optional
# Edit config.yaml and set:
#   - nomi.api_key
#   - nomi.nomi_uuid

# 5. Run interactive voice mode
python main.py
```

### Useful commands

```bash
# List your Nomis (to get the UUID)
python main.py --list-nomis

# Send one text message
python main.py --text "Hey, how are you today?"

# Run only the local REST API (port 8765 by default)
python main.py --server

# List audio devices
python main.py --list-devices
```

---

## Configuration (`config.yaml`)

```yaml
nomi:
  api_key: "xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"
  nomi_uuid: "yyyyyyyy-yyyy-yyyy-yyyy-yyyyyyyyyyyy"
  base_url: "https://api.nomi.ai"

stt:
  model: "base"          # tiny | base | small | medium | large-v3
  language: "en"
  device: "cpu"          # or "cuda"

tts:
  voice: "en-US-AriaNeural"
  rate: "+0%"
  volume: "+0%"

server:
  host: "0.0.0.0"
  port: 8765
```

Get your API key inside the Nomi app: **Profile → Integrations**.

---

## Local REST API

When you run with `--server` (or from another process), the following endpoints are available:

| Method | Endpoint     | Description                          |
|--------|--------------|--------------------------------------|
| GET    | `/health`    | Check if the bridge + Nomi are reachable |
| GET    | `/nomis`     | List your Nomis                      |
| POST   | `/chat`      | Send text, get Nomi reply (optional TTS) |
| POST   | `/speak`     | Just speak some text                 |

### Example

```bash
curl -X POST http://localhost:8765/chat \
  -H "Content-Type: application/json" \
  -d '{"text": "Good morning!", "speak": true}'
```

Response:
```json
{
  "user_text": "Good morning!",
  "nomi_reply": "Good morning! How are you feeling today?",
  "spoken": true
}
```

This local API is the natural place to connect a 1X NEO (or any other robot / home assistant) later.

---

## Architecture

```
Microphone
    ↓
Whisper STT
    ↓
NomiVoiceBridge
    ↓  (HTTPS + API key)
Nomi.ai REST API
    ↓
Edge TTS → Speakers
```

The same bridge object is also exposed via FastAPI so external clients can use it.

---

## Notes & Tips

- **First run** of Whisper will download the model (base is ~150 MB).
- For better accuracy use `stt.model: "small"` or `"medium"` (needs more RAM).
- Edge TTS voices: you can list them with `edge-tts --list-voices`.
- The silence detection thresholds may need tuning for your microphone / room.
- This is a **bridge**, not a full replacement for the Nomi app. Long-term memory and personality stay on Nomi’s servers.

---

## Future / NEO integration

Once 1X opens developer APIs for NEO, you can point NEO’s conversational layer at this local bridge (`http://<your-machine>:8765/chat`). The bridge will keep using Nomi’s full memory and Cambrian model while NEO only handles physical presence, vision context, and local voice I/O.

---

## License

MIT – do whatever you want with it.
