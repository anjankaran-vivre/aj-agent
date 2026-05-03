# AJ - Your Personal AI Assistant

A Jarvis-style voice assistant that listens, speaks, and executes commands on your PC.

## Features

- 🎤 **Voice Recognition** - Talk to AJ using natural language
- 🗣️ **Text-to-Speech** - AJ speaks responses
- ⚡ **Command Execution** - Open apps, search web, take screenshots
- 🎬 **Techie UI** - Cyberpunk-style animations with listening visualization
- 🔥 **Wake Word** - Say "Hey Dixa" to activate
- 📊 **System Monitoring** - Real-time CPU, RAM, Disk, Network stats
- ⚙️ **Advanced Settings** - Voice rate, wake sensitivity, listen timeout
- 📝 **Activity Logging** - Detailed command history and system events

## Commands

- "Open [app]" - Launch applications (notepad, chrome, etc.)
- "Search for [query]" - Web search
- "What time is it?" - Get current time
- "Tell me a joke" - Random programming joke
- "Take a screenshot" - Capture screen
- "Play music" - Control media playback
- "Check system stats" - Get CPU/RAM usage

## Running

```bash
pip install -r requirements.txt
python main.py
```

Or double-click `run.bat` on Windows.

## Requirements

- Python 3.10+
- Microphone
- Internet (for voice recognition)

## Controls

- 🎤 MANUAL LISTEN - Press to speak manually
- 👂 LISTENING - Toggle wake word detection
- ⏰ - Speak current time
- 💻 - Speak CPU usage
- 📊 - Speak full system stats
- 🔊 - Test voice
- 🎤 Train Wake - Record wake word samples

## Files

```
aj-agent/
├── main.py           # Entry point - launches UI
├── ui/               # Desktop application frontend
│   ├── app.py        # Main GUI application
│   └── DESIGN.txt    # UI design specifications
├── core/             # Voice & command processing
│   ├── natural_tts.py
│   ├── wake_word.py
│   ├── whisper_engine.py
│   ├── wake_trainer.py
│   ├── command_parser.py
│   ├── executor.py
│   ├── memory_db.py
│   └── dixa_manager.py
├── agents/           # Specialized agent modules
│   ├── browser_agent.py
│   ├── media_agent.py
│   ├── memory_agent.py
│   ├── system_agent.py
│   └── whatsapp_agent.py
├── services/         # AI and intent services
│   ├── ai_service.py
│   └── intent_parser.py
├── utils/            # Utilities
│   └── config.py
├── data/             # Persistent data
│   └── memory.json
├── models/           # AI models
│   └── piper/
└── voice_samples/    # Wake word training data
```
│   └── wake_word.py
├── ui/               # Animations & visualizer
│   └── animations.py
└── utils/            # Config
    └── config.py
```