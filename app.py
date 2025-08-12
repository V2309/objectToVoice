import webbrowser
import requests
from flask import Flask, request, jsonify, render_template
from flask_socketio import SocketIO, emit
import sounddevice as sd
import numpy as np
import json
import os
import time
import threading
import pygame
from io import BytesIO
from fuzzywuzzy import fuzz
from datetime import datetime
from gtts import gTTS
from faster_whisper import WhisperModel
import soundfile as sf
import torch
from lunarcalendar import Converter, Lunar
import cv2
import base64
from src.detector import detect_and_speak
from src.speaker import speak
from dotenv import load_dotenv
load_dotenv()

# API Keys
GOOGLE_MAPS_API_KEY = os.getenv("GOOGLE_MAPS_API_KEY")
weather_api_key = os.getenv("WEATHER_API_KEY")

app = Flask(__name__)
socketio = SocketIO(app, cors_allowed_origins="*")

# State variables
assistant_running = True
assistant_paused = False
detection_running = False
detection_thread = None
# Store latest client-sent location with timestamp
latest_location = {"lat": None, "lon": None, "address": None, "timestamp": None}

# Check for ONNX Runtime
try:
    import onnxruntime
    vad_available = True
    print(f"ONNX Runtime version: {onnxruntime.__version__}, Providers: {onnxruntime.get_available_providers()}")
except ImportError:
    vad_available = False
    print("ONNX Runtime không có, tắt VAD filter.")

# Load Whisper model
try:
    device = "cuda" if torch.cuda.is_available() else "cpu"
    compute_type = "float16" if device == "cuda" else "int8"
    whisper_model = WhisperModel("medium", device=device, compute_type=compute_type)
    print(f"Whisper chạy trên {device} (compute_type: {compute_type}, mô hình: medium)")
    if device == "cuda":
        print(f"GPU: {torch.cuda.get_device_name(0)}, CUDA version: {torch.version.cuda}")
except Exception as e:
    print(f"Lỗi load Whisper medium trên GPU: {str(e)}. Chuyển sang CPU với mô hình small...")
    try:
        whisper_model = WhisperModel("small", device="cpu", compute_type="int8")
        print("Whisper chạy trên CPU (mô hình: small)")
    except Exception as e2:
        print(f"Lỗi load Whisper small trên CPU: {str(e2)}")
        whisper_model = None

# Weather information
def get_weather(city="Hanoi", api_key=weather_api_key):
    url = f"http://api.openweathermap.org/data/2.5/weather?q={city}&appid={api_key}&lang=vi&units=metric"
    try:
        response = requests.get(url)
        if response.status_code == 200:
            data = response.json()
            weather = data["weather"][0]["description"]
            temp = data["main"]["temp"]
            return f"Thời tiết hôm nay tại {city} là {weather}, nhiệt độ khoảng {temp:.1f} độ C."
        else:
            return "Xin lỗi, tôi không lấy được thông tin thời tiết."
    except Exception as e:
        return f"Lỗi khi lấy thời tiết: {str(e)}"

# Get city from IP
def get_current_city():
    try:
        res = requests.get("https://ipinfo.io", timeout=5)
        if res.status_code == 200:
            city = res.json().get("city", "Hanoi")
            return city
        return "Hanoi"
    except:
        return "Hanoi"

# Reverse geocode coordinates to address
def reverse_geocode(lat, lon, retries=2, timeout=15):
    for attempt in range(retries):
        try:
            url = f"https://nominatim.openstreetmap.org/reverse?lat={lat}&lon={lon}&format=json&accept-language=vi"
            headers = {'User-Agent': 'assistive-app/1.0 (contact: your-email@example.com)'}
            res = requests.get(url, headers=headers, timeout=timeout)
            if res.status_code == 200:
                data = res.json()
                address = data.get("display_name", "")
                if address:
                    return f"Bạn đang ở: {address}"
                return "Không tìm được địa chỉ cụ thể."
            else:
                print(f"Nominatim trả về mã lỗi: {res.status_code}")
                if attempt < retries - 1:
                    time.sleep(1)
                continue
        except requests.exceptions.RequestException as e:
            print(f"Lỗi trong reverse_geocode (lần {attempt + 1}): {str(e)}")
            if attempt < retries - 1:
                time.sleep(1)
            continue
    return "Không thể xác định vị trí do lỗi kết nối hoặc API."

# Get current location (prioritize GPS, fallback to IP)
def get_current_location():
    global latest_location
    try:
        # Check if recent GPS coordinates are available (within 5 minutes)
        if (latest_location["lat"] and latest_location["lon"] and
                latest_location["timestamp"] and (time.time() - latest_location["timestamp"] < 300)):
            return latest_location["address"]
        # Fallback to IP-based geolocation
        speak("Không có tọa độ GPS gần đây, sử dụng vị trí ước lượng từ IP...")
        res = requests.get("https://ipinfo.io/json", timeout=5)
        if res.status_code == 200:
            data = res.json()
            loc = data.get("loc", None)
            if loc:
                lat, lon = loc.split(",")
                return reverse_geocode(lat, lon)
        return "Không xác định được vị trí."
    except Exception as e:
        print(f"Lỗi get_current_location: {str(e)}")
        return "Không lấy được vị trí."

# Listen for voice commands with Whisper
def listen_command():
    socketio.emit('voice_status', {'status': 'listening'})
    print("🎤 Mời bạn nói. Hệ thống sẽ tự dừng khi bạn ngừng nói...")
    buffer = []
    silence_threshold = 300
    silence_duration = 2.5
    frame_duration = 0.2
    silence_frames = 0
    samplerate = 16000
    stream = sd.InputStream(samplerate=samplerate, channels=1, dtype='int16')
    stream.start()
    try:
        while True:
            frame, _ = stream.read(int(samplerate * frame_duration))
            buffer.append(frame)
            volume = np.abs(frame).mean()
            if volume < silence_threshold:
                silence_frames += 1
            else:
                silence_frames = 0
            if silence_frames * frame_duration > silence_duration:
                break
        stream.stop()
        audio_data = np.concatenate(buffer, axis=0)
        if not whisper_model:
            print("Whisper không khả dụng, bỏ qua nhận diện.")
            speak("Hệ thống nhận diện giọng nói không khả dụng, hãy thử lại sau.")
            socketio.emit('voice_status', {'status': 'idle'})
            return ""
        temp_file = "temp_audio.wav"
        sf.write(temp_file, audio_data, samplerate)
        socketio.emit('voice_status', {'status': 'processing'})
        try:
            transcribe_kwargs = {
                "language": "vi",
                "beam_size": 10,
                "best_of": 5,
                "temperature": 0.2
            }
            if vad_available:
                transcribe_kwargs.update({
                    "vad_filter": True,
                    "vad_parameters": dict(min_silence_duration_ms=300, threshold=0.6)
                })
            segments, _ = whisper_model.transcribe(temp_file, **transcribe_kwargs)
            text = "".join(segment.text for segment in segments).strip()
        except Exception as e:
            print(f"Lỗi Whisper: {str(e)}")
            text = ""
            speak("Lỗi nhận diện giọng nói, hãy thử lại.")
        if os.path.exists(temp_file):
            os.remove(temp_file)
        print(f"🗣️ Bạn nói: {text}")
        socketio.emit('voice_status', {'status': 'idle'})
        return text.lower()
    except Exception as e:
        print("Lỗi ghi âm hoặc chuyển đổi:", str(e))
        socketio.emit('voice_status', {'status': 'idle'})
        return ""

# Assistant loop
def assistant_loop():
    global assistant_running, assistant_paused
    while assistant_running:
        if not assistant_paused:
            cmd = listen_command()
            handle_command(cmd)
        else:
            time.sleep(0.1)

# Send video frame via WebSocket
def send_frame(frame):
    try:
        _, buffer = cv2.imencode('.jpg', frame)
        frame_b64 = base64.b64encode(buffer).decode('utf-8')
        socketio.emit('video_frame', {'image': frame_b64})
    except Exception as e:
        print(f"Lỗi gửi khung hình: {str(e)}")

# Send crowd alert
def send_crowd_alert(count):
    try:
        socketio.emit("crowd_alert", {"count": count})
    except Exception as e:
        print(f"Lỗi gửi cảnh báo đám đông: {str(e)}")

# Handle voice commands
def handle_command(cmd):
    global assistant_running, assistant_paused, detection_running, detection_thread
    if not cmd:
        if not assistant_paused:
            speak("Tôi không nghe rõ, hãy thử lại.")
        return
    print(f"Xử lý lệnh: {cmd}")
    if fuzz.partial_ratio("tạm biệt", cmd) > 85:
        speak("Tạm biệt, tôi sẽ dừng lại.")
        detection_running = False
        assistant_paused = False
        assistant_running = False
        if detection_thread and detection_thread.is_alive():
            detection_thread.join(timeout=2)
        detection_thread = None
        print("Chương trình kết thúc bởi lệnh tạm biệt")
        os._exit(0)
    elif fuzz.partial_ratio("nhận", cmd) > 80:
        if not detection_running:
            speak("Bắt đầu nhận diện vật thể...")
            detection_running = True
            assistant_paused = True
            detection_thread = threading.Thread(
                target=detect_and_speak,
                kwargs={'crowd_callback': send_crowd_alert, 'frame_callback': send_frame, 'detection_running': lambda: detection_running},
                daemon=True
            )
            detection_thread.start()
            print("Thread nhận diện đã khởi động")
        else:
            speak("Chức năng nhận diện đang chạy.")
    elif fuzz.partial_ratio("dừng nhận diện", cmd) > 75:
        if detection_running:
            speak("Dừng nhận diện vật thể.")
            detection_running = False
            if detection_thread and detection_thread.is_alive():
                detection_thread.join(timeout=2)
            detection_thread = None
            assistant_paused = False
            socketio.emit('voice_status', {'status': 'idle'})
            socketio.emit('detection_status', {'status': 'stopped'})
            print("Thread nhận diện đã dừng")
            os._exit(0)
        else:
            speak("Chức năng nhận diện chưa được kích hoạt.")
            socketio.emit('detection_status', {'status': 'stopped'})
    elif fuzz.partial_ratio("chào", cmd) > 80:
        speak("Xin chào bạn, tôi là Bin, trợ lý ảo dành cho người khiếm thị")
    elif fuzz.partial_ratio("giờ", cmd) > 80:
        now = time.localtime()
        hour, minute = now.tm_hour, now.tm_min
        speak(f"Bây giờ là {hour} giờ {minute} phút")
    elif fuzz.partial_ratio("thứ", cmd) > 85:
        weekdays = ["Thứ hai", "Thứ ba", "Thứ tư", "Thứ năm", "Thứ sáu", "Thứ bảy", "Chủ nhật"]
        today = datetime.now()
        today_wday = today.weekday()
        speak(f"Hôm nay là {weekdays[today_wday]}, ngày {today.day} tháng {today.month} năm {today.year}")
    elif fuzz.partial_ratio("lịch âm", cmd) > 85:
        today = datetime.now()
        lunar = Converter.Solar2Lunar(today)
        speak(f"Hôm nay là ngày {lunar.day} tháng {lunar.month} âm lịch, năm {lunar.year}.")
    elif "thời" in cmd:
        city = get_current_city()
        speak(f"Bạn đang ở {city}. Đang lấy thông tin thời tiết...")
        result = get_weather(city)
        speak(result)
    elif "youtube" in cmd:
        speak("Đang mở YouTube...")
        webbrowser.open("https://www.youtube.com")
    elif fuzz.partial_ratio("ở đâu", cmd) > 85:
        speak("Đang xác định vị trí của bạn...")
        location = get_current_location()
        speak(location)
    else:
        if not assistant_paused:
            speak("Tôi chưa hiểu câu hỏi, hãy thử lại.")

# Flask routes
@app.route("/", methods=["GET"])
def home():
    return render_template("index.html")

@app.route("/send-location", methods=["POST"])
def receive_location():
    global latest_location
    try:
        data = request.get_json()
        if not data:
            return jsonify({"message": "Không nhận được dữ liệu", "address": ""}), 400
        lat = data.get("lat")
        lon = data.get("lon")
        if lat and lon:
            address = reverse_geocode(lat, lon)
            if "Không thể xác định vị trí" in address or "Không tìm được địa chỉ" in address:
                return jsonify({"message": "Lỗi xác định vị trí", "address": address}), 500
            # Store coordinates, address, and timestamp
            latest_location = {
                "lat": lat,
                "lon": lon,
                "address": address,
                "timestamp": time.time()
            }
            print(f"Vị trí nhận được: {lat}, {lon} - {address}")
            return jsonify({"message": "Vị trí đã được nhận", "address": address}), 200
        else:
            return jsonify({"message": "Thiếu thông tin tọa độ", "address": ""}), 400
    except Exception as e:
        print(f"Lỗi trong /send-location: {str(e)}")
        return jsonify({"message": f"Lỗi: {str(e)}", "address": ""}), 500

# SocketIO events
@socketio.on('start_detection')
def start_detection():
    global detection_running, detection_thread, assistant_paused
    if not detection_running:
        speak("Bắt đầu nhận diện vật thể qua WebSocket...")
        assistant_paused = True
        detection_running = True
        detection_thread = threading.Thread(
            target=detect_and_speak,
            kwargs={'crowd_callback': send_crowd_alert, 'frame_callback': send_frame, 'detection_running': lambda: detection_running},
            daemon=True
        )
        detection_thread.start()
        print("Thread nhận diện WebSocket đã khởi động")

@socketio.on('stop_detection')
def stop_detection():
    global detection_running, detection_thread, assistant_paused
    if detection_running:
        detection_running = False
        if detection_thread and detection_thread.is_alive():
            detection_thread.join(timeout=2)
        detection_thread = None
        assistant_paused = False
        socketio.emit('voice_status', {'status': 'idle'})
        socketio.emit('detection_status', {'status': 'stopped'})
        speak("Dừng nhận diện vật thể.")
        print("Thread nhận diện WebSocket đã dừng")
        os._exit(0)
    else:
        speak("Chức năng nhận diện chưa được kích hoạt.")
        socketio.emit('detection_status', {'status': 'stopped'})

if __name__ == "__main__":
    threading.Thread(target=assistant_loop, daemon=True).start()
    socketio.run(app, host='0.0.0.0', port=5000)