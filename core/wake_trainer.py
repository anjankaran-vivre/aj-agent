import sounddevice as sd
import numpy as np
import os
import time

class WakeWordTrainer:
    def __init__(self):
        self.fs = 16000
        self.samples_dir = "voice_samples"
        os.makedirs(self.samples_dir, exist_ok=True)
        self.samples = []
        
        self.wake_phrases = [
            "hey dixa", "dixa",
            "hello dixa", "hi dixa", "ok dixa", "okay dixa",
            "diksa",
        ]
    
    def record_sample(self, phrase=None, duration=2):
        """Record one sample of the wake word"""
        print(f"[TRAIN] Recording: {phrase or 'wake word'}...")
        
        audio = sd.rec(int(duration * self.fs), samplerate=self.fs, channels=1, dtype='float32')
        sd.wait()
        
        audio_flat = audio.flatten()
        return audio_flat
    
    def save_sample(self, audio, phrase):
        """Save an audio sample"""
        filename = f"{self.samples_dir}/hey_dixa_{len(self.samples)}.npy"
        np.save(filename, audio)
        self.samples.append((phrase, audio))
        print(f"[TRAIN] Saved: {filename}")
        return filename
    
    def train(self, phrase="hey dixa", num_samples=10):
        """Record multiple samples to train the model"""
        print(f"[TRAIN] Starting training for: '{phrase}'")
        print(f"[TRAIN] Please say '{phrase}' {num_samples} times")
        
        for i in range(num_samples):
            print(f"\n[TRAIN] Sample {i+1}/{num_samples}")
            audio = self.record_sample(phrase=phrase, duration=2)
            self.save_sample(audio, phrase)
            time.sleep(1)
        
        self.save_trained_model()
        print(f"\n[TRAIN] ✓ Training complete! {num_samples} samples saved")
        
    def save_trained_model(self):
        """Save the trained model data"""
        model_data = {
            "samples": self.samples,
            "phrases": self.wake_phrases
        }
        np.save(f"{self.samples_dir}/wake_model.npy", self.samples, allow_pickle=True)
        print(f"[TRAIN] Model saved")
    
    def load_model(self):
        """Load trained model"""
        try:
            self.samples = np.load(f"{self.samples_dir}/wake_model.npy", allow_pickle=True)
            print(f"[TRAIN] Model loaded: {len(self.samples)} samples")
            return True
        except:
            print("[TRAIN] No trained model found")
            return False
    
    def compare(self, audio):
        """Compare incoming audio to trained samples"""
        if not self.samples:
            return False, None
        
        audio = audio[:len(self.samples[0][1])]  # Match length
        
        best_score = 0
        best_phrase = None
        
        for phrase, sample in self.samples:
            # Simple correlation comparison
            score = np.corrcoef(audio, sample[:len(audio)])[0, 1]
            if score > best_score:
                best_score = score
                best_phrase = phrase
        
        # Threshold for match (0.5 is lenient, can adjust)
        if best_score > 0.4:
            return True, best_phrase
        
        return False, None


wake_trainer = WakeWordTrainer()