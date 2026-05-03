import os
import sys
import threading
import queue
import time
import wave
import tempfile
import pygame

pygame.mixer.init()

class NaturalTTS:
    def __init__(self):
        self.speaking = False
        self.queue = queue.Queue()
        self.rate = 1.0
        self._init_piper()
    
    def _init_piper(self):
        try:
            model_path = "models\\piper\\en_US-amy-low.onnx"
            if os.path.exists(model_path):
                from piper.voice import PiperVoice
                self.voice = PiperVoice.load(model_path)
                print("[TTS] Piper ready")
                self.use_piper = True
            else:
                print("[TTS] Piper model not found, trying pyttsx3...")
                self.use_piper = False
                self._init_pyttsx3()
        except Exception as e:
            print(f"[TTS] Piper error: {e}, trying pyttsx3...")
            self.use_piper = False
            self._init_pyttsx3()
    
    def _init_pyttsx3(self):
        try:
            import pyttsx3
            self.engine = pyttsx3.init()
            self.engine.setProperty("rate", 160)
            self.engine.setProperty("volume", 1.0)
            
            voices = self.engine.getProperty("voices")
            for v in voices:
                if "zira" in v.name.lower() or "zira" in v.id.lower():
                    self.engine.setProperty("voice", v.id)
                    break
            
            print("[TTS] pyttsx3 ready")
        except Exception as e:
            print(f"[TTS] pyttsx3 error: {e}")
    
    def speak(self, text):
        if not text:
            return
        
        print(f">>> Dixa: {text}")
        
        if self.use_piper:
            threading.Thread(target=self._speak_piper, args=(text,), daemon=True).start()
        elif hasattr(self, 'engine'):
            threading.Thread(target=self._speak_pyttsx3, args=(text,), daemon=True).start()
    
    def _speak_piper(self, text):
        self.speaking = True
        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as f:
                temp_file = f.name
            
            with wave.open(temp_file, "wb") as wav_file:
                wav_file.setnchannels(1)
                wav_file.setsampwidth(2)
                wav_file.setframerate(22050)
                self.voice.synthesize_wav(text, wav_file)
            
            pygame.mixer.music.load(temp_file)
            pygame.mixer.music.play()
            
            while pygame.mixer.music.get_busy():
                time.sleep(0.1)
            
            pygame.mixer.music.unload()
            os.remove(temp_file)
            
        except Exception as e:
            print(f"[TTS] Piper speak error: {e}")
        
        self.speaking = False
    
    def _speak_pyttsx3(self, text):
        self.speaking = True
        try:
            self.engine.say(text)
            self.engine.runAndWait()
        except:
            pass
        self.speaking = False
    
    def stop(self):
        try:
            pygame.mixer.music.stop()
        except:
            pass
        if hasattr(self, 'engine'):
            try:
                self.engine.stop()
            except:
                pass
        self.speaking = False
    
    def is_speaking(self):
        return self.speaking
    
    def test(self):
        self.speak("Hello! I am Dixa. How can I help you?")


natural_tts = NaturalTTS()