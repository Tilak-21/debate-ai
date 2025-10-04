# 🎯 Debate AI Coach

A personal debate coaching app that helps you practice and improve your debating skills using AI. The app listens to your arguments, challenges them with counter-arguments, and provides detailed feedback on your performance.

## ✨ Features

- **AI-Powered Debate Opponent**: Practice against ChatGPT or Claude
- **Voice Integration**: Speak your arguments and hear AI responses
- **Performance Tracking**: Get scored on clarity, persuasiveness, structure, and evidence
- **Practice Topics**: Pre-built flashcard system with debate topics
- **Progress Analytics**: Track improvement over time with detailed statistics
- **Transcript Saving**: Review past debates and export them

## 🛠️ Tech Stack

- **Backend**: Python 3.10+
- **UI**: Streamlit
- **AI**: OpenAI GPT-4 or Anthropic Claude
- **Speech-to-Text**: OpenAI Whisper (local)
- **Text-to-Speech**: macOS `say` command (with Piper/ElevenLabs options)
- **Audio**: sounddevice, soundfile

## 🚀 Quick Start

### 1. Install Dependencies

```bash
# Clone or download the project
cd debate-ai

# Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate  # On macOS/Linux

# Install Python packages
pip install -r requirements.txt
```

### 2. Set Up API Keys

You'll need at least one AI provider:

**Option A: OpenAI (Recommended)**
```bash
export OPENAI_API_KEY="your-openai-api-key"
```

**Option B: Anthropic Claude**
```bash
export ANTHROPIC_API_KEY="your-anthropic-api-key"
```

**Optional: ElevenLabs (for premium TTS)**
```bash
export ELEVENLABS_API_KEY="your-elevenlabs-api-key"
```

### 3. Run the App

```bash
streamlit run app.py
```

The app will open in your browser at `http://localhost:8501`

## 🎮 How to Use

### Starting a Debate

1. **Enter API Key**: Add your OpenAI or Anthropic API key in the sidebar
2. **Choose Topic**: Either select from practice topics or enter a custom topic
3. **Start Debate**: Click "Start Debate" to begin
4. **Make Arguments**: Type or speak your arguments
5. **Get Feedback**: Receive scores and suggestions after each round
6. **End & Save**: Click "End Debate" to save your transcript

### Voice Features

1. **Enable Audio**: Check "Enable Voice Features" in the sidebar
2. **Choose Settings**: Select Whisper model size and TTS engine
3. **Test Microphone**: Use the test button to verify your setup
4. **Record Arguments**: Click "Start Recording" to speak your responses

### Tracking Progress

- **Dashboard**: View your overall statistics and improvement trends
- **History**: Review past debates and export transcripts
- **Practice Suggestions**: Get personalized recommendations based on your performance

## 📁 Project Structure

```
debate-ai/
├── app.py                 # Main Streamlit application
├── debate_engine.py       # AI debate logic and scoring
├── stt.py                 # Speech-to-text with Whisper
├── tts.py                 # Text-to-speech wrapper
├── utils.py               # Helper functions and utilities
├── requirements.txt       # Python dependencies
├── data/
│   ├── flashcards.json    # Practice topics and questions
│   └── transcripts/       # Saved debate transcripts
└── venv/                  # Virtual environment
```

## ⚙️ Configuration Options

### AI Providers

- **OpenAI**: Uses GPT-4 for debate responses (requires OpenAI API key)
- **Anthropic**: Uses Claude-3-Sonnet for debate responses (requires Anthropic API key)

### Audio Settings

- **Whisper Models**: `tiny` (fastest) → `large` (most accurate)
- **TTS Engines**:
  - `system`: macOS built-in voices (free)
  - `piper`: High-quality local TTS (requires installation)
  - `elevenlabs`: Premium cloud TTS (requires API key)

### Recording

- **Duration**: 5-60 seconds per response
- **Auto-stop**: Automatically stops after duration
- **Test Mode**: Verify microphone before debating

## 🎯 Practice Topics

The app includes pre-built debate topics in `data/flashcards.json`:

- Work & Technology
- Education & Policy
- Environment & Urban Planning
- Technology & Society
- Economics & Politics

You can add your own topics by editing the JSON file.

## 📊 Scoring System

Each argument is scored on four criteria (1-10 scale):

- **Clarity**: How clearly you express your ideas
- **Persuasiveness**: How compelling your arguments are
- **Structure**: How well-organized your response is
- **Evidence**: How well you support claims with facts

## 🔧 Troubleshooting

### Common Issues

**"Missing dependencies" error**
```bash
pip install -r requirements.txt
```

**Microphone not working**
- Check microphone permissions in System Preferences
- Try the "Test Microphone" button
- Ensure no other apps are using the microphone

**API errors**
- Verify your API key is correct
- Check your API quota/credits
- Ensure stable internet connection

**Audio playback issues**
- Try different TTS engines in settings
- Check system volume settings
- Install Piper TTS for better quality

### Installing Piper TTS (Optional)

For higher quality local text-to-speech:

```bash
# macOS with Homebrew
brew install piper-tts

# Or download from: https://github.com/rhasspy/piper
```

## 🤝 Contributing

Feel free to submit issues, feature requests, or pull requests to improve the app!

### Development Setup

```bash
# Install in development mode
pip install -e .

# Run with auto-reload
streamlit run app.py --server.runOnSave true
```

## 📝 License

This project is open source and available under the MIT License.

## 🙏 Acknowledgments

- OpenAI for Whisper and GPT-4
- Anthropic for Claude
- Streamlit for the amazing web framework
- The open-source community for the audio libraries

---

**Ready to become a better debater?** 🗣️ Start practicing with the Debate AI Coach!