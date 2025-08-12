# #speaker.py
# from gtts import gTTS
# import pygame
# import time
# import os

# def speak(text):
#     print("🎤 Nói:", text)
#     tts = gTTS(text=text, lang='vi')
#     filename = "temp.mp3"
#     tts.save(filename)

#     pygame.mixer.init()
#     pygame.mixer.music.load(filename)
#     pygame.mixer.music.play()

#     while pygame.mixer.music.get_busy():
#         time.sleep(0.1)

#     pygame.mixer.music.unload()
#     os.remove(filename)




#speaker.py
from gtts import gTTS
import pygame
import time
import os
import tempfile
try:
    import pyttsx3
    pyttsx3_available = True
except ImportError:
    pyttsx3_available = False
    print("pyttsx3 không có, dùng gTTS.")

# Khởi tạo pygame.mixer
pygame.mixer.init()

def speak(text):
    print("🎤 Nói:", text)
    try:
        # Thử gTTS trước
        tts = gTTS(text=text, lang='vi', slow=False)
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as temp_file:
            filename = temp_file.name
        tts.save(filename)
        pygame.mixer.music.load(filename)
        pygame.mixer.music.play()
        while pygame.mixer.music.get_busy():
            time.sleep(0.1)
        pygame.mixer.music.unload()
        os.remove(filename)
    except Exception as e:
        print(f"Lỗi gTTS: {str(e)}")
        if pyttsx3_available:
            try:
                engine = pyttsx3.init()
                engine.setProperty("voice", "vi")
                engine.setProperty("rate", 150)
                engine.say(text)
                engine.runAndWait()
            except Exception as e2:
                print(f"Lỗi pyttsx3: {str(e2)}")


#----------------------
# from gtts import gTTS
# import pygame
# import time
# import os
# import tempfile
# import threading
# try:
#     import pyttsx3
#     pyttsx3_available = True
# except ImportError:
#     pyttsx3_available = False
#     print("pyttsx3 không có, dùng gTTS.")

# # Khởi tạo pygame.mixer
# pygame.mixer.init()

# def speak(text):
#     print("🎤 Nói:", text)
#     def play_audio():
#         try:
#             # Thử gTTS trước
#             tts = gTTS(text=text, lang='vi', slow=False)
#             with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as temp_file:
#                 filename = temp_file.name
#             tts.save(filename)
#             pygame.mixer.music.load(filename)
#             pygame.mixer.music.play()
#             while pygame.mixer.music.get_busy():
#                 time.sleep(0.1)
#             pygame.mixer.music.unload()
#             os.remove(filename)
#         except Exception as e:
#             print(f"Lỗi gTTS: {str(e)}")
#             if pyttsx3_available:
#                 try:
#                     engine = pyttsx3.init()
#                     engine.setProperty("voice", "vi")
#                     engine.setProperty("rate", 150)
#                     engine.say(text)
#                     engine.runAndWait()
#                 except Exception as e2:
#                     print(f"Lỗi pyttsx3: {str(e2)}")

#     # Chạy audio trong thread riêng
#     threading.Thread(target=play_audio, daemon=True).start()