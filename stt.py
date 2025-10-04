import whisper
import sounddevice as sd
import soundfile as sf
import numpy as np
import tempfile
import os
from typing import Optional

class SpeechToText:
    def __init__(self, model_size: str = "base"):
        """
        Initialize Whisper model for speech-to-text

        Args:
            model_size: Whisper model size ("tiny", "base", "small", "medium", "large")
        """
        self.model_size = model_size
        self.model = None
        self.sample_rate = 16000
        self.is_recording = False

    def load_model(self):
        """Load the Whisper model (lazy loading)"""
        if self.model is None:
            print(f"Loading Whisper {self.model_size} model...")
            self.model = whisper.load_model(self.model_size)
            print("Model loaded successfully!")

    def record_audio(self, duration: int = 10, auto_stop: bool = True) -> np.ndarray:
        """
        Record audio from microphone

        Args:
            duration: Maximum recording duration in seconds
            auto_stop: Whether to stop automatically after duration

        Returns:
            numpy array of audio data
        """
        print(f"Recording for {duration} seconds... Speak now!")

        try:
            audio_data = sd.rec(
                int(duration * self.sample_rate),
                samplerate=self.sample_rate,
                channels=1,
                dtype=np.float32
            )

            if auto_stop:
                sd.wait()  # Wait until recording is finished
                print("Recording finished!")

            return audio_data.flatten()

        except Exception as e:
            print(f"Error during recording: {e}")
            return np.array([])

    def transcribe_audio_data(self, audio_data: np.ndarray) -> str:
        """
        Transcribe audio data using Whisper

        Args:
            audio_data: numpy array of audio data

        Returns:
            Transcribed text
        """
        self.load_model()

        if len(audio_data) == 0:
            return ""

        try:
            # Whisper expects audio data as float32 between -1 and 1
            audio_data = audio_data.astype(np.float32)

            # Ensure audio is in the right range
            if np.max(np.abs(audio_data)) > 1.0:
                audio_data = audio_data / np.max(np.abs(audio_data))

            result = self.model.transcribe(audio_data)
            return result["text"].strip()

        except Exception as e:
            print(f"Error during transcription: {e}")
            return ""

    def transcribe_file(self, audio_file_path: str) -> str:
        """
        Transcribe audio from a file

        Args:
            audio_file_path: Path to audio file

        Returns:
            Transcribed text
        """
        self.load_model()

        try:
            result = self.model.transcribe(audio_file_path)
            return result["text"].strip()
        except Exception as e:
            print(f"Error transcribing file {audio_file_path}: {e}")
            return ""

    def record_and_transcribe(self, duration: int = 10) -> str:
        """
        Record audio and transcribe it in one step

        Args:
            duration: Recording duration in seconds

        Returns:
            Transcribed text
        """
        audio_data = self.record_audio(duration)
        if len(audio_data) == 0:
            return ""

        return self.transcribe_audio_data(audio_data)

    def save_audio_temp(self, audio_data: np.ndarray) -> str:
        """
        Save audio data to a temporary file

        Args:
            audio_data: numpy array of audio data

        Returns:
            Path to temporary file
        """
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp_file:
            sf.write(tmp_file.name, audio_data, self.sample_rate)
            return tmp_file.name

    def get_available_devices(self):
        """Get list of available audio input devices"""
        devices = sd.query_devices()
        input_devices = []

        for i, device in enumerate(devices):
            if device['max_input_channels'] > 0:
                input_devices.append({
                    'id': i,
                    'name': device['name'],
                    'channels': device['max_input_channels']
                })

        return input_devices

    def test_microphone(self, duration: int = 3) -> bool:
        """
        Test microphone by recording and checking if audio was captured

        Args:
            duration: Test duration in seconds

        Returns:
            True if microphone is working, False otherwise
        """
        print(f"Testing microphone for {duration} seconds...")

        try:
            audio_data = self.record_audio(duration)

            # Check if we got meaningful audio (not just silence)
            if len(audio_data) > 0 and np.max(np.abs(audio_data)) > 0.001:
                print("Microphone test successful!")
                return True
            else:
                print("Microphone test failed - no audio detected")
                return False

        except Exception as e:
            print(f"Microphone test failed: {e}")
            return False