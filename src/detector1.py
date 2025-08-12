# #detector.py
# import cv2
# from ultralytics import YOLO
# from src.speaker import speak
# import pygame
# import torch
# import time
# import threading

# # Kiểm tra thiết bị có GPU không
# device = "cuda" if torch.cuda.is_available() else "cpu"
# print("⚙️ Thiết bị đang sử dụng:", device)
# model = YOLO("yolov8x").to(device)

# # Bản đồ nhãn tiếng Việt
# label_map_vi = {
#     "person": "con người",
#     "bicycle": "xe đạp",
#     "car": "xe hơi",
#     "motorcycle": "xe máy",
#     "airplane": "máy bay",
#     "bus": "xe buýt",
#     "train": "tàu hỏa",
#     "truck": "xe tải",
#     "boat": "thuyền",
#     "traffic light": "đèn giao thông",
#     "fire hydrant": "trụ nước cứu hỏa",
#     "stop sign": "biển báo dừng",
#     "parking meter": "đồng hồ đỗ xe",
#     "bench": "ghế dài",
#     "bird": "chim",
#     "cat": "con mèo",
#     "dog": "con chó",
#     "horse": "con ngựa",
#     "sheep": "con cừu",
#     "cow": "con bò",
#     "elephant": "con voi",
#     "bear": "con gấu",
#     "zebra": "con ngựa vằn",
#     "giraffe": "con hươu cao cổ",
#     "backpack": "ba lô",
#     "umbrella": "ô/dù",
#     "handbag": "túi xách tay",
#     "tie": "cà vạt",
#     "suitcase": "va li",
#     "frisbee": "đĩa ném",
#     "skis": "ván trượt tuyết",
#     "snowboard": "ván trượt tuyết",
#     "sports ball": "bóng thể thao",
#     "kite": "diều",
#     "baseball bat": "gậy bóng chày",
#     "baseball glove": "găng bóng chày",
#     "skateboard": "ván trượt",
#     "surfboard": "ván lướt sóng",
#     "tennis racket": "vợt tennis",
#     "bottle": "chai nước",
#     "wine glass": "ly rượu",
#     "cup": "cái ly",
#     "fork": "nĩa",
#     "knife": "dao",
#     "spoon": "muỗng",
#     "bowl": "tô",
#     "banana": "chuối",
#     "apple": "táo",
#     "sandwich": "bánh sandwich",
#     "orange": "cam",
#     "broccoli": "bông cải xanh",
#     "carrot": "cà rốt",
#     "hot dog": "xúc xích kẹp",
#     "pizza": "bánh pizza",
#     "donut": "bánh vòng",
#     "cake": "bánh ngọt",
#     "chair": "ghế",
#     "couch": "ghế dài",
#     "potted plant": "cây trồng trong chậu",
#     "bed": "giường",
#     "dining table": "bàn ăn",
#     "toilet": "bồn cầu",
#     "tv": "tivi",
#     "laptop": "máy tính xách tay",
#     "mouse": "chuột máy tính",
#     "remote": "điều khiển",
#     "keyboard": "bàn phím",
#     "cell phone": "điện thoại",
#     "microwave": "lò vi sóng",
#     "oven": "lò nướng",
#     "toaster": "máy nướng bánh",
#     "sink": "bồn rửa",
#     "refrigerator": "tủ lạnh",
#     "book": "sách",
#     "clock": "đồng hồ",
#     "vase": "bình hoa",
#     "scissors": "kéo",
#     "teddy bear": "gấu bông",
#     "hair drier": "máy sấy tóc",
#     "toothbrush": "bàn chải đánh răng"
# }

# # Danh sách vật thể nguy hiểm
# dangerous_objects = {
#     "knife": "dao",
#     "scissors": "kéo",
#     "bear": "gấu",
#     "truck": "xe tải",
#     "car": "xe hơi",
#     "bus": "xe buýt",
#     "motorcycle": "xe máy"
# }

# # Cảnh báo đám đông
# last_crowd_alert_time = 0
# CROWD_ALERT_COOLDOWN = 10 # thời gian giữa các cảnh báo (giây)
# CROWD_THRESHOLD = 5 # ngưỡng số người để cảnh báo

# # Cảnh báo lặp lại vật thể
# spoken_objects = set()
# last_speak_reset_time = 0
# SPEAK_RESET_INTERVAL = 5  # reset mỗi 5 giây

# def detect_and_speak(crowd_callback=None, frame_callback=None):
#     global last_crowd_alert_time, spoken_objects, last_speak_reset_time

#     cap = cv2.VideoCapture(0)

    
#     while True:
#         ret, frame = cap.read()
#         if not ret:
#             break

#         results = model(frame, device=device)[0]
#         detected = set()
#         person_count = 0
#         current_time = time.time()

#         # Reset spoken_objects mỗi 5 giây
#         if current_time - last_speak_reset_time > SPEAK_RESET_INTERVAL:
#             spoken_objects = set()
#             last_speak_reset_time = current_time

#         for box in results.boxes:
#             cls_id = int(box.cls[0])
#             name = model.names[cls_id]
#             detected.add(name)

#             if name == "person":
#                 person_count += 1

#         # Cảnh báo đám đông
#         if person_count >= CROWD_THRESHOLD and (current_time - last_crowd_alert_time) > CROWD_ALERT_COOLDOWN:
#             message = f"Cảnh báo! Phát hiện đám đông gồm {person_count} người."
#             speak(message)
#             if crowd_callback:
#                 crowd_callback(person_count)
#             last_crowd_alert_time = current_time

#         # Xử lý từng vật thể
#         for name in detected:
#             if name not in spoken_objects:
#                 print(f"Đã phát hiện: {name}")
#                 name_vi = label_map_vi.get(name, name)

#                 if name in dangerous_objects:
#                     warning = f"Cảnh báo! Phát hiện vật thể nguy hiểm: {dangerous_objects[name]}"
#                     pygame.mixer.init()
#                     pygame.mixer.music.load('alarm.mp3')
#                     pygame.mixer.music.play()
#                     speak(warning)
#                 else:
#                     speak(name_vi)

#                 spoken_objects.add(name)

#         # Hiển thị khung hình (annotated)
#         annotated_frame = results.plot()
#         cv2.putText(annotated_frame, f"Person: {person_count}", (10, 30),
#                     cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)

#         # Gửi frame về WebSocket nếu có
#         if frame_callback:
#             frame_callback(annotated_frame)

#     cap.release()
#     cv2.destroyAllWindows()

#--------------------------------------------
# #detector.py
# import cv2
# from ultralytics import YOLO
# from src.speaker import speak
# import pygame
# import torch
# import time
# import threading

# # Kiểm tra thiết bị có GPU không
# device = "cuda" if torch.cuda.is_available() else "cpu"
# print("⚙️ Thiết bị đang sử dụng:", device)
# model = YOLO("yolov8x").to(device)

# # Bản đồ nhãn tiếng Việt
# label_map_vi = {
#     "person": "con người",
#     "bicycle": "xe đạp",
#     "car": "xe hơi",
#     "motorcycle": "xe máy",
#     "airplane": "máy bay",
#     "bus": "xe buýt",
#     "train": "tàu hỏa",
#     "truck": "xe tải",
#     "boat": "thuyền",
#     "traffic light": "đèn giao thông",
#     "fire hydrant": "trụ nước cứu hỏa",
#     "stop sign": "biển báo dừng",
#     "parking meter": "đồng hồ đỗ xe",
#     "bench": "ghế dài",
#     "bird": "chim",
#     "cat": "con mèo",
#     "dog": "con chó",
#     "horse": "con ngựa",
#     "sheep": "con cừu",
#     "cow": "con bò",
#     "elephant": "con voi",
#     "bear": "con gấu",
#     "zebra": "con ngựa vằn",
#     "giraffe": "con hươu cao cổ",
#     "backpack": "ba lô",
#     "umbrella": "ô/dù",
#     "handbag": "túi xách tay",
#     "tie": "cà vạt",
#     "suitcase": "va li",
#     "frisbee": "đĩa ném",
#     "skis": "ván trượt tuyết",
#     "snowboard": "ván trượt tuyết",
#     "sports ball": "bóng thể thao",
#     "kite": "diều",
#     "baseball bat": "gậy bóng chày",
#     "baseball glove": "găng bóng chày",
#     "skateboard": "ván trượt",
#     "surfboard": "ván lướt sóng",
#     "tennis racket": "vợt tennis",
#     "bottle": "chai nước",
#     "wine glass": "ly rượu",
#     "cup": "cái ly",
#     "fork": "nĩa",
#     "knife": "dao",
#     "spoon": "muỗng",
#     "bowl": "tô",
#     "banana": "chuối",
#     "apple": "táo",
#     "sandwich": "bánh sandwich",
#     "orange": "cam",
#     "broccoli": "bông cải xanh",
#     "carrot": "cà rốt",
#     "hot dog": "xúc xích kẹp",
#     "pizza": "bánh pizza",
#     "donut": "bánh vòng",
#     "cake": "bánh ngọt",
#     "chair": "ghế",
#     "couch": "ghế dài",
#     "potted plant": "cây trồng trong chậu",
#     "bed": "giường",
#     "dining table": "bàn ăn",
#     "toilet": "bồn cầu",
#     "tv": "tivi",
#     "laptop": "máy tính xách tay",
#     "mouse": "chuột máy tính",
#     "remote": "điều khiển",
#     "keyboard": "bàn phím",
#     "cell phone": "điện thoại",
#     "microwave": "lò vi sóng",
#     "oven": "lò nướng",
#     "toaster": "máy nướng bánh",
#     "sink": "bồn rửa",
#     "refrigerator": "tủ lạnh",
#     "book": "sách",
#     "clock": "đồng hồ",
#     "vase": "bình hoa",
#     "scissors": "kéo",
#     "teddy bear": "gấu bông",
#     "hair drier": "máy sấy tóc",
#     "toothbrush": "bàn chải đánh răng"
# }

# # Danh sách vật thể nguy hiểm
# dangerous_objects = {
#     "knife": "dao",
#     "scissors": "kéo",
#     "bear": "gấu",
#     "truck": "xe tải",
#     "car": "xe hơi",
#     "bus": "xe buýt",
#     "motorcycle": "xe máy"
# }

# # Cảnh báo đám đông
# last_crowd_alert_time = 0
# CROWD_ALERT_COOLDOWN = 10  # thời gian giữa các cảnh báo (giây)
# CROWD_THRESHOLD = 5  # ngưỡng số người để cảnh báo

# # Cảnh báo lặp lại vật thể
# spoken_objects = set()
# last_speak_reset_time = 0
# SPEAK_RESET_INTERVAL = 5  # reset mỗi 5 giây

# def detect_and_speak(crowd_callback=None, frame_callback=None, detection_running=lambda: True):
#     global last_crowd_alert_time, spoken_objects, last_speak_reset_time

#     cap = cv2.VideoCapture(0)
#     if not cap.isOpened():
#         speak("Không thể mở webcam.")
#         return

#     # Giảm độ phân giải và FPS để tối ưu
#     cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
#     cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
#     cap.set(cv2.CAP_PROP_FPS, 15)

#     try:
#         while detection_running():
#             ret, frame = cap.read()
#             if not ret:
#                 speak("Không thể đọc khung hình từ webcam.")
#                 break

#             results = model(frame, device=device)[0]
#             detected = set()
#             person_count = 0
#             current_time = time.time()

#             # Reset spoken_objects mỗi 5 giây
#             if current_time - last_speak_reset_time > SPEAK_RESET_INTERVAL:
#                 spoken_objects = set()
#                 last_speak_reset_time = current_time

#             for box in results.boxes:
#                 cls_id = int(box.cls[0])
#                 name = model.names[cls_id]
#                 detected.add(name)

#                 if name == "person":
#                     person_count += 1

#             # Cảnh báo đám đông
#             if person_count >= CROWD_THRESHOLD and (current_time - last_crowd_alert_time) > CROWD_ALERT_COOLDOWN:
#                 message = f"Cảnh báo! Phát hiện đám đông gồm {person_count} người."
#                 speak(message)
#                 if crowd_callback:
#                     crowd_callback(person_count)
#                 last_crowd_alert_time = current_time

#             # Xử lý từng vật thể
#             for name in detected:
#                 if name not in spoken_objects:
#                     print(f"Đã phát hiện: {name}")
#                     name_vi = label_map_vi.get(name, name)

#                     if name in dangerous_objects:
#                         warning = f"Cảnh báo! Phát hiện vật thể nguy hiểm: {dangerous_objects[name]}"
#                         pygame.mixer.init()
#                         pygame.mixer.music.load('alarm.mp3')
#                         pygame.mixer.music.play()
#                         speak(warning)
#                     else:
#                         speak(name_vi)

#                     spoken_objects.add(name)

#             # Hiển thị khung hình (annotated)
#             annotated_frame = results.plot()
#             cv2.putText(annotated_frame, f"Person: {person_count}", (10, 30),
#                         cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)

#             # Gửi frame về WebSocket nếu có
#             if frame_callback:
#                 frame_callback(annotated_frame)

#             # Ngừng một chút để giảm tải CPU
#             # time.sleep(0.05)

#     finally:
#         cap.release()
#         cv2.destroyAllWindows()
#         print("Webcam đã được giải phóng")



# #---------------------------------------------------------

# ✅ detector.py (thêm xử lý đa luồng để tách YOLO và speak ra riêng)
import cv2
from ultralytics import YOLO
from src.speaker import speak
import pygame
import torch
import time
import threading
import queue

# Kiểm tra thiết bị có GPU không
device = "cuda" if torch.cuda.is_available() else "cpu"
print("⚙️ Thiết bị đang sử dụng:", device)
model = YOLO("yolov8x").to(device)

# Bản đồ nhãn tiếng Việt
label_map_vi = {
    "person": "con người",
    "bicycle": "xe đạp",
    "car": "xe hơi",
    "motorcycle": "xe máy",
    "airplane": "máy bay",
    "bus": "xe buýt",
    "train": "tàu hỏa",
    "truck": "xe tải",
    "boat": "thuyền",
    "traffic light": "đèn giao thông",
    "fire hydrant": "trụ nước cứu hỏa",
    "stop sign": "biển báo dừng",
    "parking meter": "đồng hồ đỗ xe",
    "bench": "ghế dài",
    "bird": "chim",
    "cat": "con mèo",
    "dog": "con chó",
    "horse": "con ngựa",
    "sheep": "con cừu",
    "cow": "con bò",
    "elephant": "con voi",
    "bear": "con gấu",
    "zebra": "con ngựa vằn",
    "giraffe": "con hươu cao cổ",
    "backpack": "ba lô",
    "umbrella": "ô/dù",
    "handbag": "túi xách tay",
    "tie": "cà vạt",
    "suitcase": "va li",
    "frisbee": "đĩa ném",
    "skis": "ván trượt tuyết",
    "snowboard": "ván trượt tuyết",
    "sports ball": "bóng thể thao",
    "kite": "diều",
    "baseball bat": "gậy bóng chày",
    "baseball glove": "găng bóng chày",
    "skateboard": "ván trượt",
    "surfboard": "ván lướt sóng",
    "tennis racket": "vợt tennis",
    "bottle": "chai nước",
    "wine glass": "ly rượu",
    "cup": "cái ly",
    "fork": "nĩa",
    "knife": "dao",
    "spoon": "muỗng",
    "bowl": "tô",
    "banana": "chuối",
    "apple": "táo",
    "sandwich": "bánh sandwich",
    "orange": "cam",
    "broccoli": "bông cải xanh",
    "carrot": "cà rốt",
    "hot dog": "xúc xích kẹp",
    "pizza": "bánh pizza",
    "donut": "bánh vòng",
    "cake": "bánh ngọt",
    "chair": "ghế",
    "couch": "ghế dài",
    "potted plant": "cây trồng trong chậu",
    "bed": "giường",
    "dining table": "bàn ăn",
    "toilet": "bồn cầu",
    "tv": "tivi",
    "laptop": "máy tính xách tay",
    "mouse": "chuột máy tính",
    "remote": "điều khiển",
    "keyboard": "bàn phím",
    "cell phone": "điện thoại",
    "microwave": "lò vi sóng",
    "oven": "lò nướng",
    "toaster": "máy nướng bánh",
    "sink": "bồn rửa",
    "refrigerator": "tủ lạnh",
    "book": "sách",
    "clock": "đồng hồ",
    "vase": "bình hoa",
    "scissors": "kéo",
    "teddy bear": "gấu bông",
    "hair drier": "máy sấy tóc",
    "toothbrush": "bàn chải đánh răng"
}

# Danh sách vật thể nguy hiểm
dangerous_objects = {
    "knife": "dao",
    "scissors": "kéo",
    "bear": "gấu",
    "truck": "xe tải",
    "car": "xe hơi",
    "bus": "xe buýt",
    "motorcycle": "xe máy"
}

# Cảnh báo đám đông
last_crowd_alert_time = 0
CROWD_ALERT_COOLDOWN = 10
CROWD_THRESHOLD = 5

# Cảnh báo lặp lại vật thể
spoken_objects = set()
last_speak_reset_time = 0
SPEAK_RESET_INTERVAL = 5

# Queue cho nói
speak_queue = queue.Queue()

# Thread xử lý phát âm riêng
def speak_worker():
    while True:
        text = speak_queue.get()
        if text is None:
            break
        speak(text)
        speak_queue.task_done()

speak_thread = threading.Thread(target=speak_worker, daemon=True)
speak_thread.start()

def detect_and_speak(crowd_callback=None, frame_callback=None, detection_running=lambda: True):
    global last_crowd_alert_time, spoken_objects, last_speak_reset_time

    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    cap.set(cv2.CAP_PROP_FPS, 15)

    if not cap.isOpened():
        speak_queue.put("Không thể mở webcam.")
        return

    try:
        while detection_running():
            ret, frame = cap.read()
            if not ret:
                speak_queue.put("Không thể đọc khung hình từ webcam.")
                break

            results = model(frame, device=device)[0]
            detected = set()
            person_count = 0
            current_time = time.time()

            if current_time - last_speak_reset_time > SPEAK_RESET_INTERVAL:
                spoken_objects.clear()
                last_speak_reset_time = current_time

            for box in results.boxes:
                cls_id = int(box.cls[0])
                name = model.names[cls_id]
                detected.add(name)
                if name == "person":
                    person_count += 1

            if person_count >= CROWD_THRESHOLD and (current_time - last_crowd_alert_time) > CROWD_ALERT_COOLDOWN:
                message = f"Cảnh báo! Phát hiện đám đông gồm {person_count} người."
                speak_queue.put(message)
                if crowd_callback:
                    crowd_callback(person_count)
                last_crowd_alert_time = current_time

            for name in detected:
                if name not in spoken_objects:
                    name_vi = label_map_vi.get(name, name)
                    if name in dangerous_objects:
                        pygame.mixer.init()
                        pygame.mixer.music.load('alarm.mp3')
                        pygame.mixer.music.play()
                        speak_queue.put(f"Cảnh báo! Phát hiện vật thể nguy hiểm: {dangerous_objects[name]}")
                    else:
                        speak_queue.put(name_vi)
                    spoken_objects.add(name)

            annotated_frame = results.plot()
            cv2.putText(annotated_frame, f"Person: {person_count}", (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
            if frame_callback:
                frame_callback(annotated_frame)
                
            # Ngừng một chút để giảm tải CPU
            time.sleep(0.05)

    finally:
        cap.release()
        cv2.destroyAllWindows()
        speak_queue.put(None)
        print("Webcam đã được giải phóng")
