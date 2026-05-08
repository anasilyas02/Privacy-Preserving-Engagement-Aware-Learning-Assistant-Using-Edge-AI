import pyaudio
import numpy as np
import wave
import threading
import queue
import time
import audioop

class AudioAnalyzer:
    def __init__(self):
        self.format = pyaudio.paInt16
        self.channels = 1
        self.rate = 16000
        self.chunk = 1024
        self.audio = pyaudio.PyAudio()
        self.stream = None
        self.is_recording = False
        self.audio_queue = queue.Queue()
        self.energy_threshold = 500  # Adjust based on testing
        
        # Speech detection
        self.speech_frames = 0
        self.silence_frames = 0
        self.is_speaking = False
        self.pause_start = None
        self.pause_duration = 0
        
    def start_capture(self):
        """Start audio capture"""
        try:
            self.stream = self.audio.open(
                format=self.format,
                channels=self.channels,
                rate=self.rate,
                input=True,
                frames_per_buffer=self.chunk,
                stream_callback=self.audio_callback
            )
            self.is_recording = True
            self.stream.start_stream()
        except Exception as e:
            print(f"Error starting audio capture: {e}")
            
    def stop_capture(self):
        """Stop audio capture"""
        self.is_recording = False
        if self.stream:
            self.stream.stop_stream()
            self.stream.close()
        self.audio.terminate()
        
    def audio_callback(self, in_data, frame_count, time_info, status):
        """Callback for audio stream"""
        if self.is_recording:
            self.audio_queue.put(in_data)
        return (None, pyaudio.paContinue)
    
    def get_features(self):
        """Extract audio features"""
        if self.audio_queue.empty():
            return None
            
        # Get audio data
        audio_data = b''
        while not self.audio_queue.empty():
            audio_data += self.audio_queue.get()
            
        if len(audio_data) == 0:
            return None
            
        # Convert to numpy array
        audio_array = np.frombuffer(audio_data, dtype=np.int16)
        
        # Calculate features
        features = {
            'energy': self.calculate_energy(audio_array),
            'rms': self.calculate_rms(audio_data),
            'zero_crossing_rate': self.calculate_zero_crossing_rate(audio_array),
            'is_speaking': False,
            'pause_duration': 0
        }
        
        # Detect speech/silence
        features['is_speaking'] = features['energy'] > self.energy_threshold
        
        # Track pauses
        if features['is_speaking']:
            if not self.is_speaking:
                self.is_speaking = True
                if self.pause_start:
                    self.pause_duration = time.time() - self.pause_start
                    features['pause_duration'] = self.pause_duration
                    self.pause_start = None
        else:
            if self.is_speaking:
                self.is_speaking = False
                self.pause_start = time.time()
                
        return features
    
    def calculate_energy(self, audio_array):
        """Calculate audio energy"""
        if len(audio_array) == 0:
            return 0
        return np.sqrt(np.mean(audio_array**2))
    
    def calculate_rms(self, audio_data):
        """Calculate RMS value"""
        if len(audio_data) == 0:
            return 0
        return audioop.rms(audio_data, 2)
    
    def calculate_zero_crossing_rate(self, audio_array):
        """Calculate zero crossing rate"""
        if len(audio_array) == 0:
            return 0
        zero_crossings = np.sum(np.abs(np.diff(np.signbit(audio_array))))
        return zero_crossings / len(audio_array)