from app.gemini_client import ask_gemini_with_image_stream
from app.tts import speak, stream_speak
from app.camera import start_camera, capture_current_frame
from app.speech_to_text import listen_for_question
import threading


def run_assistant():

    camera_thread = threading.Thread(target=start_camera)
    camera_thread.daemon = True
    camera_thread.start()

    print("Assistant started...")
    speak("Yes, what is your question?")

    while True:
        question = listen_for_question()
        if not question:
            continue

        if "casper" in question.lower() or "kasper" in question.lower() or "as per" in question.lower():
            print("Keyword Matched")
            print("Capturing frame...")
            image_path = capture_current_frame()

            if not image_path:
                print("No frame available")
                speak("Camera frame not available.")
                continue

            print("Calling Gemini...")
            
            # Stream text generator from generative AI
            text_stream = ask_gemini_with_image_stream(image_path, question)
            
            # Pipe straight into TTS
            stream_speak(text_stream)