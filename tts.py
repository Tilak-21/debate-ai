import os
import subprocess
import tempfile
import time
from typing import Optional
import sounddevice as sd
import soundfile as sf

class TextToSpeech:
    def __init__(self, tts_engine: str = "piper", voice: str = "en_US-lessac-medium"):
        """
        Initialize Text-to-Speech engine

        Args:
            tts_engine: TTS engine to use ("piper", "system", "elevenlabs")
            voice: Voice model to use
        """
        self.tts_engine = tts_engine.lower()
        self.voice = voice
        self.sample_rate = 22050

    def _speak_with_piper(self, text: str, output_file: Optional[str] = None) -> str:
        """
        Use Piper TTS to convert text to speech

        Args:
            text: Text to convert
            output_file: Optional output file path

        Returns:
            Path to generated audio file
        """
        if not output_file:
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp_file:
                output_file = tmp_file.name

        try:
            # Check if Piper is installed
            result = subprocess.run(["which", "piper"], capture_output=True, text=True)
            if result.returncode != 0:
                print("Piper TTS not found. Please install it: https://github.com/rhasspy/piper")
                return self._speak_with_system(text, output_file)

            # Run Piper TTS
            cmd = [
                "piper",
                "--model", self.voice,
                "--output_file", output_file
            ]

            process = subprocess.run(
                cmd,
                input=text,
                text=True,
                capture_output=True,
                timeout=30
            )

            if process.returncode == 0 and os.path.exists(output_file):
                return output_file
            else:
                print(f"Piper TTS failed: {process.stderr}")
                return self._speak_with_system(text, output_file)

        except Exception as e:
            print(f"Error with Piper TTS: {e}")
            return self._speak_with_system(text, output_file)

    def _speak_with_system(self, text: str, output_file: Optional[str] = None) -> str:
        """
        Use system TTS (macOS 'say' command) as fallback

        Args:
            text: Text to convert
            output_file: Optional output file path

        Returns:
            Path to generated audio file
        """
        if not output_file:
            with tempfile.NamedTemporaryFile(suffix=".aiff", delete=False) as tmp_file:
                output_file = tmp_file.name

        try:
            # Use macOS 'say' command
            cmd = ["say", "-o", output_file, text]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)

            if result.returncode == 0 and os.path.exists(output_file):
                # Convert AIFF to WAV if needed
                if output_file.endswith('.aiff'):
                    wav_file = output_file.replace('.aiff', '.wav')
                    try:
                        # Read AIFF and convert to WAV
                        data, samplerate = sf.read(output_file)
                        sf.write(wav_file, data, samplerate)
                        os.remove(output_file)  # Remove original AIFF
                        return wav_file
                    except:
                        return output_file  # Return AIFF if conversion fails

                return output_file
            else:
                print(f"System TTS failed: {result.stderr}")
                return ""

        except Exception as e:
            print(f"Error with system TTS: {e}")
            return ""

    def _speak_with_elevenlabs(self, text: str, output_file: Optional[str] = None) -> str:
        """
        Use ElevenLabs API for high-quality TTS (requires API key)

        Args:
            text: Text to convert
            output_file: Optional output file path

        Returns:
            Path to generated audio file
        """
        try:
            import requests

            api_key = os.getenv('ELEVENLABS_API_KEY')
            if not api_key:
                print("ElevenLabs API key not found. Falling back to system TTS.")
                return self._speak_with_system(text, output_file)

            if not output_file:
                with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tmp_file:
                    output_file = tmp_file.name

            # ElevenLabs API call
            url = f"https://api.elevenlabs.io/v1/text-to-speech/{self.voice}"
            headers = {
                "Accept": "audio/mpeg",
                "Content-Type": "application/json",
                "xi-api-key": api_key
            }
            data = {
                "text": text,
                "model_id": "eleven_monolingual_v1",
                "voice_settings": {
                    "stability": 0.5,
                    "similarity_boost": 0.5
                }
            }

            response = requests.post(url, json=data, headers=headers, timeout=30)

            if response.status_code == 200:
                with open(output_file, 'wb') as f:
                    f.write(response.content)
                return output_file
            else:
                print(f"ElevenLabs API error: {response.status_code}")
                return self._speak_with_system(text, output_file)

        except Exception as e:
            print(f"Error with ElevenLabs TTS: {e}")
            return self._speak_with_system(text, output_file)

    def speak(self, text: str, play_audio: bool = True) -> str:
        """
        Convert text to speech and optionally play it

        Args:
            text: Text to convert to speech
            play_audio: Whether to play the audio immediately

        Returns:
            Path to generated audio file
        """
        if not text.strip():
            return ""

        print(f"Converting text to speech using {self.tts_engine}...")

        # Choose TTS engine
        if self.tts_engine == "piper":
            audio_file = self._speak_with_piper(text)
        elif self.tts_engine == "elevenlabs":
            audio_file = self._speak_with_elevenlabs(text)
        else:  # system
            audio_file = self._speak_with_system(text)

        if audio_file and os.path.exists(audio_file) and play_audio:
            self.play_audio_file(audio_file)

        return audio_file

    def play_audio_file(self, audio_file: str):
        """
        Play an audio file using sounddevice

        Args:
            audio_file: Path to audio file
        """
        try:
            data, samplerate = sf.read(audio_file)

            print("Playing audio...")
            sd.play(data, samplerate)
            sd.wait()  # Wait until audio finishes playing
            print("Audio finished playing.")

        except Exception as e:
            print(f"Error playing audio: {e}")

    def set_voice(self, voice: str):
        """
        Set the voice model to use

        Args:
            voice: Voice model identifier
        """
        self.voice = voice

    def get_available_voices(self) -> list:
        """
        Get list of available voices for the current TTS engine

        Returns:
            List of available voice identifiers
        """
        if self.tts_engine == "piper":
            # Common Piper voices
            return [
                "en_US-lessac-medium",
                "en_US-lessac-high",
                "en_US-libritts-high",
                "en_US-ryan-high",
                "en_US-ryan-medium",
                "en_GB-alan-medium",
                "en_GB-southern_english_female-medium"
            ]
        elif self.tts_engine == "system":
            # macOS system voices
            try:
                result = subprocess.run(["say", "-v", "?"], capture_output=True, text=True)
                if result.returncode == 0:
                    voices = []
                    for line in result.stdout.split('\n'):
                        if line.strip():
                            voice_name = line.split()[0]
                            voices.append(voice_name)
                    return voices
                else:
                    return ["Alex", "Samantha", "Victoria"]  # Default macOS voices
            except:
                return ["Alex", "Samantha", "Victoria"]
        elif self.tts_engine == "elevenlabs":
            # Popular ElevenLabs voice IDs
            return [
                "21m00Tcm4TlvDq8ikWAM",  # Rachel
                "AZnzlk1XvdvUeBnXmlld",  # Domi
                "EXAVITQu4vr4xnSDxMaL",  # Bella
                "ErXwobaYiN019PkySvjV",  # Antoni
                "MF3mGyEYCl7XYWbV9V6O",  # Elli
                "TxGEqnHWrfWFTfGW9XjX"   # Josh
            ]
        else:
            return []

    def test_tts(self, test_text: str = "Hello! This is a test of the text to speech system.") -> bool:
        """
        Test the TTS system

        Args:
            test_text: Text to use for testing

        Returns:
            True if TTS is working, False otherwise
        """
        print(f"Testing {self.tts_engine} TTS...")

        try:
            audio_file = self.speak(test_text, play_audio=False)

            if audio_file and os.path.exists(audio_file):
                # Check if file has content
                file_size = os.path.getsize(audio_file)
                if file_size > 1000:  # At least 1KB
                    print("TTS test successful!")
                    # Clean up test file
                    try:
                        os.remove(audio_file)
                    except:
                        pass
                    return True

            print("TTS test failed - no audio generated")
            return False

        except Exception as e:
            print(f"TTS test failed: {e}")
            return False