# AJ - Your Personal AI Assistant

## 1. Project Overview

**Project Name:** AJ (Artificial Jarvis)

**Project Type:** Desktop AI Assistant Application

**Core Functionality:** A voice-activated AI assistant that listens to voice commands, executes tasks on the PC, speaks responses, and displays a tech-inspired interface with real-time animations.

**Target Users:** Power users who want hands-free PC control with a futuristic AI interface.

---

## 2. UI/UX Specification

### 2.1 Layout Structure

**Window Model:**
- Single main window (frameless, always-on-top optional)
- Compact mode: 400x500px
- Expandable to full system monitor
- Minimize to system tray support

**Layout Areas:**
- Top: Status bar (minimize, expand, close)
- Center: Main AI visualization (core display)
- Bottom: Command input area (voice wave visualization)

### 2.2 Visual Design

**Color Palette:**
- Background: `#0a0a0f` (deep black)
- Primary: `#00ffff` (cyan neon)
- Secondary: `#ff00ff` (magenta accent)
- Tertiary: `#00ff88` (green success)
- Warning: `#ff4444` (red alert)
- Text Primary: `#ffffff`
- Text Secondary: `#8888aa`
- Glow effects: `rgba(0, 255, 255, 0.3)`

**Typography:**
- Font Family: "Orbitron" for headers, "Share Tech Mono" for code/status
- Heading Size: 24px
- Body Size: 14px
- Status Text: 12px

**Spacing:**
- Base unit: 8px
- Padding: 16px (2 units)
- Margins: 8px between elements

**Visual Effects:**
- Neon glow on primary elements (box-shadow with cyan)
- Scanning line animation (horizontal line moving top to bottom)
- Pulse animation on listening state
- Data stream particles in background
- Hexagonal grid pattern
- Glitch effect on wake-up

### 2.3 Components

**Core States:**
1. **Idle:** Minimal glow, breathing animation
2. **Listening:** Full wave visualization, pulse rate = speech intensity
3. **Processing:** Rotating arc, data stream acceleration
4. **Speaking:** Output wave animation, voice visualization
5. **Sleeping:** Dim glow, slow breathing

**Component List:**
- AI Avatar (hexagonal core with rotating rings)
- Voice Wave Visualizer (32-bar frequency display)
- Status Panel (current state, last command, timestamp)
- Command History Scroller
- System Tray Icon

---

## 3. Functional Specification

### 3.1 Core Features

**Voice Recognition:**
- Continuous voice detection
- Keyword spotting for "AJ" or "Hey AJ"
- Speech-to-text using Google Speech Recognition (offline fallback: pocketsphinx)
- Command parsing with natural language understanding

**Text-to-Speech:**
- pyttsx3 (offline, fast)
- Voice selection: neural/dark voice
- Adjustable speed and pitch
- Queue system for multiple responses

**Wake Word Detection:**
- Default: "Hey AJ" or "AJ"
- Using porcupine or snowboy for offline detection
- Configurable sensitivity

**Command Execution:**
- Shell command execution
- App launching (open notepad, chrome, etc.)
- File operations (open, search, create)
- System control (volume, brightness - future)
- Web search capability

### 3.2 User Interactions

**Voice Commands:**
- "Hey AJ, open [app]"
- "Hey AJ, search for [query]"
- "Hey AJ, what time is it?"
- "Hey AJ, help me remember [note]"
- "Hey AJ, tell me a joke"

**GUI Controls:**
- Click to toggle listening manually
- Settings gear icon
- Command history panel
- Expand/collapse window

### 3.3 Data Flow

```
User Voice → Microphone → Voice Activity Detection → Wake Word Check
    ↓ (if detected)
 speech-to-text → Intent Parser → Command Executor → Action Handler
    ↓
Response → TTS Engine → Speaker Output + UI Animation
```

### 3.4 Key Modules

| Module | Responsibility |
|--------|---------------|
| `core/wake_word.py` | Wake word detection usingPorcupine |
| `core/voice_input.py` | Speech recognition |
| `core/tts_engine.py` | Text-to-speech output |
| `core/command_parser.py` | Parse and route commands |
| `core/executor.py` | Execute system commands |
| `ui/main_window.py` | Main GUI window |
| `ui/visualizer.py` | Audio visualizations |
| `ui/animations.py` | Animation effects |
| `utils/config.py` | Configuration management |

---

## 4. Acceptance Criteria

### 4.1 Success Conditions

- [ ] Application launches without errors
- [ ] AI responds to "Hey AJ" wake word
- [ ] Voice commands are transcribed correctly
- [ ] TTS speaks responses audibly
- [ ] Animations play smoothly (30+ FPS)
- [ ] Commands execute successfully (open app, etc.)
- [ ] System tray integration works
- [ ] Settings persist between sessions

### 4.2 Visual Checkpoints

1. **Launch:** Dark window with cyan glow border, breathing core
2. **Wake:** Glitch effect + "AJ" spoken + full brightness
3. **Listening:** Wave bars respond to ambient sound
4. **Processing:** Rotating data ring visible
5. **Speaking:** Output waveform synced with audio
6. **Idle:** Subtle pulse, dimmer glow

---

## 5. Technical Stack

- **Language:** Python 3.10+
- **GUI:** CustomTkinter + PyGame (for animations)
- **Voice:** speech_recognition, pyttsx3, pvporcupine
- **Audio:** pyaudio, numpy (visualization)
- **Packaging:** PyInstaller

---

## 6. File Structure

```
aj/
├── main.py
├── requirements.txt
├── core/
│   ├── __init__.py
│   ├── wake_word.py
│   ├── voice_input.py
│   ├── tts_engine.py
│   ├── command_parser.py
│   └── executor.py
├── ui/
│   ├── __init__.py
│   ├── main_window.py
│   ├── visualizer.py
│   └── animations.py
└── utils/
    ├── __init__.py
    └── config.py
```