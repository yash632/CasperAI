import pyttsx3
import sounddevice as sd
import numpy as np
import threading
import queue
import re
import time
import os

try:
    from kokoro_onnx import Kokoro
    # Load from models dir
    model_path = os.path.join("models", "model.onnx")
    voices_path = os.path.join("models", "voices.json")
    if os.path.exists(model_path) and os.path.exists(voices_path):
        kokoro = Kokoro(model_path, voices_path)
        KOKORO_AVAILABLE = True
        print("Kokoro TTS initialized successfully.")
    else:
        KOKORO_AVAILABLE = False
        print("Kokoro model files not found. Using pyttsx3 fallback.")
except Exception as e:
    print(f"Failed to load Kokoro: {e}")
    KOKORO_AVAILABLE = False


def speak(text: str):
    if KOKORO_AVAILABLE:
        try:
            audio, sample_rate = kokoro.create(text, voice="af_heart", speed=1.0, lang="en-us")
            sd.play(audio, sample_rate)
            sd.wait()
            return
        except Exception as e:
            print(f"Kokoro simple speak failed: {e}")
            
    # Fallback
    engine = pyttsx3.init()
    engine.say(text)
    engine.runAndWait()


class AudioPlayerThread(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True)
        self.audio_queue = queue.Queue()
        self.sample_rate = 24000
        self.is_playing = False

    def run(self):
        while True:
            audio_data = self.audio_queue.get()
            if audio_data is None:
                break
            self.is_playing = True
            try:
                sd.play(audio_data, self.sample_rate)
                sd.wait()
            except Exception as e:
                print(f"Playback error: {e}")
            finally:
                self.is_playing = False
                self.audio_queue.task_done()


audio_player = AudioPlayerThread()
if KOKORO_AVAILABLE:
    audio_player.start()


def stream_speak(text_generator):
    """
    Takes a generator of text chunks, splits into sentences,
    synthesizes via Kokoro and queues for seamless playback.
    """
    buffer = ""
    # Punctuation to split on
    split_pattern = re.compile(r'([.?!,;:\n]+)\s+')
    
    # We will print the output as it arrives
    print("Answer: ", end="", flush=True)

    for chunk in text_generator:
        try:
            content = chunk.content
        except AttributeError:
            content = chunk
            
        print(content, end="", flush=True)
        buffer += content
        
        # Check for sentence boundaries
        match = split_pattern.search(buffer)
        if match:
            split_idx = match.end()
            sentence = buffer[:split_idx].strip()
            buffer = buffer[split_idx:]
            
            if sentence and KOKORO_AVAILABLE:
                try:
                    audio, sr = kokoro.create(sentence, voice="af_heart", speed=1.0, lang="en-us")
                    audio_player.sample_rate = sr
                    audio_player.audio_queue.put(audio)
                except Exception as e:
                    print(f"TTS Chunk Generation Error: {e}")
            elif sentence:
                # Fallback block
                speak(sentence)

    buffer = buffer.strip()
    if buffer:
        print(buffer, end="", flush=True)
        if KOKORO_AVAILABLE:
            try:
                audio, sr = kokoro.create(buffer, voice="af_heart", speed=1.0, lang="en-us")
                audio_player.sample_rate = sr
                audio_player.audio_queue.put(audio)
            except Exception as e:
                pass
        else:
            speak(buffer)
            
    print()

    # Wait for the audio queue to empty before returning
    if KOKORO_AVAILABLE:
        audio_player.audio_queue.join()
        while audio_player.is_playing:
            time.sleep(0.05)