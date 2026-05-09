"""Juego de consola: pronuncia la traducción al inglés de una palabra en español."""

import random
import re

try:
    import msvcrt
except ImportError:
    msvcrt = None

try:
    import speech_recognition as sr
except ImportError:
    print("Error: no se encontró el módulo 'speech_recognition'.")
    print("Instala las dependencias con: pip install SpeechRecognition PyAudio")
    raise SystemExit(1)

try:
    import googletrans
    from googletrans import Translator
except ImportError:
    googletrans = None
    Translator = None  

try:
    import scipy
except ImportError:
    scipy = None

try:
    import sounddevice as sd
except ImportError:
    sd = None

translator = Translator() if Translator is not None else None

WORD_PAIRS = [
    ("gato", "cat"),
    ("perro", "dog"),
    ("casa", "house"),
    ("manzana", "apple"),
    ("libro", "book"),
    ("sol", "sun"),
    ("escuela", "school"),
    ("amigo", "friend"),
    ("rojo", "red"),
    ("verde", "green"),
    ("azul", "blue"),
    ("familia", "family"),
    ("ciudad", "city"),
    ("comida", "food"),
    ("música", "music"),
]

DIFFICULTY_CONFIG = {
    "facil": {
        "rounds": 3,
        "words": WORD_PAIRS[:7],
        "phrase_time_limit": 6,
        "strict": False,
    },
    "mediano": {
        "rounds": 5,
        "words": WORD_PAIRS[:12],
        "phrase_time_limit": 5,
        "strict": False,
    },
    "dificil": {
        "rounds": 7,
        "words": WORD_PAIRS,
        "phrase_time_limit": 4,
        "strict": True,
    },
}

ARTICLES = {"a", "an", "the"}


def translate_word(word: str):
    if translator is None:
        return None

    try:
        translation = translator.translate(word, src="es", dest="en")
        return translation.text
    except Exception:
        return None


def print_welcome_ascii() -> None:
    print(r"""
  ____  _                           _     _       _ 
 | __ )(_) ___ _ ____   _____ _ __ (_) __| | ___ | |
 |  _ \| |/ _ \ '_ \ \ / / _ \ '_ \| |/ _` |/ _ \| |
 | |_) | |  __/ | | \ V /  __/ | | | | (_| | (_) |_|
 |____/|_|\___|_| |_|\_/ \___|_| |_|_|\__,_|\___/(_)
                                                    
""")
    print("Bienvenido al juego de pronunciación español → inglés!")
    print()


def select_difficulty() -> str:
    while True:
        choice = input("Elige dificultad [facil/mediano/dificil]: ").strip().lower()
        if choice in DIFFICULTY_CONFIG:
            return choice
        print("Opción no válida. Elige facil, mediano o dificil.")


def ask_continue() -> bool:
    if msvcrt is not None:
        print("Presiona ENTER para continuar o ESC para salir.")
        while True:
            key = msvcrt.getch()
            if key in {b'\r', b'\n'}:
                return True
            if key == b'\x1b':
                return False
    else:
        print("Presiona ENTER para continuar o escribe ESC y presiona Enter para salir.")
        answer = input().strip().lower()
        return answer != "esc"


def normalize_text(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9\s]", "", text)
    tokens = [word for word in text.split() if word not in ARTICLES]
    return " ".join(tokens)


def is_answer_correct(recognized: str, expected: str, strict: bool = False) -> bool:
    normalized_recognized = normalize_text(recognized)
    normalized_expected = normalize_text(expected)
    if normalized_recognized == normalized_expected:
        return True
    if strict:
        return False
    return normalized_expected in normalized_recognized or normalized_recognized in normalized_expected


def listen_to_translation(recognizer: sr.Recognizer, phrase_time_limit: int) -> str:
    with sr.Microphone() as source:
        print("Preparando el micrófono... mantén silencio un momento.")
        recognizer.adjust_for_ambient_noise(source, duration=1)
        print("Habla ahora. Pronuncia la traducción en inglés.")
        audio = recognizer.listen(source, timeout=5, phrase_time_limit=phrase_time_limit)

    print("Procesando...")
    return recognizer.recognize_google(audio, language="en-US")


def run_game():
    recognizer = sr.Recognizer()
    print_welcome_ascii()

    difficulty = select_difficulty()
    config = DIFFICULTY_CONFIG[difficulty]
    print(f"Dificultad seleccionada: {difficulty.capitalize()}")
    print("=== Juego de pronunciación español -> inglés ===")
    print("Verás una palabra en español y deberás decir su traducción en inglés.")
    print("Pulsa Enter para comenzar cada ronda, o escribe 'salir' para terminar.")

    if scipy is not None:
        print(f"scipy disponible: {scipy.__version__}")
    else:
        print("scipy no está disponible.")

    if sd is not None:
        try:
            sd.query_devices()
            print("sounddevice disponible.")
        except Exception as exc:
            print(f"sounddevice importado, pero no se pudo consultar dispositivos: {exc}")
    else:
        print("sounddevice no está disponible.")

    if translator is not None:
        print(f"googletrans disponible: {googletrans.__version__}")
    else:
        print("googletrans no está disponible.")

    print()
    rounds = config["rounds"]
    phrase_time_limit = config["phrase_time_limit"]
    strict_mode = config["strict"]
    words = config["words"]

    while True:
        score = 0
        rounds_played = 0

        for round_number in range(1, rounds + 1):
            rounds_played = round_number
            word_es, correct_en = random.choice(words)
            print(f"Ronda {round_number}/{rounds}")
            print(f"Palabra en español: {word_es}")

            google_translation = translate_word(word_es)
            if google_translation and google_translation.lower() != correct_en.lower():
                print(f"(googletrans sugiere: '{google_translation}')")

            answer = input("Presiona Enter cuando estés listo para hablar... ").strip().lower()
            if answer == "salir":
                print("Juego terminado por el usuario.")
                break

            try:
                recognized_text = listen_to_translation(recognizer, phrase_time_limit)
            except sr.WaitTimeoutError:
                print("No se detectó voz. Intenta de nuevo.")
                print("---")
                continue
            except sr.RequestError:
                print("Error de conexión con el servicio de reconocimiento.")
                print("Asegúrate de tener conexión a Internet.")
                break
            except sr.UnknownValueError:
                print("No pude entender lo que dijiste. Intenta de nuevo.")
                print("---")
                continue

            print(f"Texto reconocido: {recognized_text}")

            if is_answer_correct(recognized_text, correct_en, strict_mode):
                print("✅ Correcto!")
                score += 1
            else:
                print(f"❌ Incorrecto. La traducción esperada es: '{correct_en}'.")

            print("---")

        print()
        print("=== Resultado final ===")
        print(f"Puntuación: {score} de {rounds_played}")
        print()

        if not ask_continue():
            print("Gracias por jugar. Hasta la próxima.")
            return

        print("\nReiniciando el juego con la misma dificultad...\n")

        print("\nReiniciando el juego con la misma dificultad...\n")


if __name__ == "__main__":
    run_game()
