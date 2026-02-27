import speech_recognition as sr

recognizer = sr.Recognizer()

def listen_for_question():
    with sr.Microphone() as source:
        print("\n[Question Mode] Ask your question now...")
        recognizer.adjust_for_ambient_noise(source, duration=0.5)

        try:
            audio = recognizer.listen(source, timeout=7, phrase_time_limit=6)
        except:
            print("Can not recognised.")
            return "None"

        try:
            text = recognizer.recognize_google(audio)
            print(text)
            return text.lower()
        except Exception as e:
            print("Question recognition error:", e)
            return "None"