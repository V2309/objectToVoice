# #dector.py
# import cv2
# from ultralytics import YOLO
# from src.speaker import speak
# import pygame
# import torch
# import time
# import threading
# import queue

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

# def capture_frames(cap, frame_queue, stop_event):
#     """Thread để capture frame từ webcam."""
#     try:
#         while not stop_event.is_set():
#             ret, frame = cap.read()
#             if not ret:
#                 print("Không thể đọc khung hình từ webcam.")
#                 break
#             # Đặt frame vào queue
#             try:
#                 frame_queue.put_nowait((frame, time.time()))
#             except queue.Full:
#                 pass  # Bỏ qua nếu queue đầy
#     except Exception as e:
#         print(f"Lỗi capture frame: {str(e)}")
#     finally:
#         cap.release()

# def process_detections(frame_queue, detection_queue, stop_event, frame_callback=None):
#     """Thread để xử lý detection với YOLO."""
#     global last_crowd_alert_time, spoken_objects, last_speak_reset_time
#     try:
#         while not stop_event.is_set():
#             try:
#                 # Lấy frame từ queue
#                 frame, frame_time = frame_queue.get(timeout=1.0)
#             except queue.Empty:
#                 continue

#             # Xử lý detection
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
#                 detection_queue.put(("crowd", message, person_count))
#                 last_crowd_alert_time = current_time

#             # Xử lý từng vật thể
#             for name in detected:
#                 if name not in spoken_objects:
#                     name_vi = label_map_vi.get(name, name)
#                     if name in dangerous_objects:
#                         warning = f"Cảnh báo! Phát hiện vật thể nguy hiểm: {dangerous_objects[name]}"
#                         detection_queue.put(("dangerous", warning, name))
#                     else:
#                         detection_queue.put(("normal", name_vi, name))
#                     spoken_objects.add(name)

#             # Hiển thị khung hình (annotated)
#             annotated_frame = results.plot()
#             cv2.putText(annotated_frame, f"Person: {person_count}", (10, 30),
#                         cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)

#             # Gửi frame qua callback
#             if frame_callback:
#                 frame_callback(annotated_frame)

#     except Exception as e:
#         print(f"Lỗi detection: {str(e)}")

# def speak_detections(detection_queue, stop_event, crowd_callback=None):
#     """Thread để phát âm các detection."""
#     pygame.mixer.init()
#     try:
#         while not stop_event.is_set():
#             try:
#                 # Lấy detection từ queue
#                 detection_type, message, data = detection_queue.get(timeout=1.0)
#             except queue.Empty:
#                 continue

#             if detection_type == "crowd":
#                 speak(message)
#                 if crowd_callback:
#                     crowd_callback(data)
#             elif detection_type == "dangerous":
#                 pygame.mixer.music.load('alarm.mp3')
#                 pygame.mixer.music.play()
#                 speak(message)
#             elif detection_type == "normal":
#                 speak(message)
#     except Exception as e:
#         print(f"Lỗi speaking: {str(e)}")

# def detect_and_speak(crowd_callback=None, frame_callback=None, detection_running=lambda: True):
#     """Hàm chính để chạy detection với đa luồng."""
#     global last_crowd_alert_time, spoken_objects, last_speak_reset_time

#     # Khởi tạo webcam
#     cap = cv2.VideoCapture(0)
#     if not cap.isOpened():
#         speak("Không thể mở webcam.")
#         return

#     # Cấu hình webcam
#     cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
#     cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
#     cap.set(cv2.CAP_PROP_FPS, 15)

#     # Khởi tạo queues và stop event
#     frame_queue = queue.Queue(maxsize=10)  # Giới hạn queue để tránh tràn
#     detection_queue = queue.Queue(maxsize=20)
#     stop_event = threading.Event()

#     # Khởi tạo threads
#     capture_thread = threading.Thread(
#         target=capture_frames,
#         args=(cap, frame_queue, stop_event),
#         daemon=True
#     )
#     detection_thread = threading.Thread(
#         target=process_detections,
#         args=(frame_queue, detection_queue, stop_event, frame_callback),
#         daemon=True
#     )
#     speak_thread = threading.Thread(
#         target=speak_detections,
#         args=(detection_queue, stop_event, crowd_callback),
#         daemon=True
#     )

#     try:
#         # Bắt đầu threads
#         capture_thread.start()
#         detection_thread.start()
#         speak_thread.start()

#         # Main loop kiểm tra detection_running
#         while detection_running() and not stop_event.is_set():
#             time.sleep(0.1)  # Giảm tải CPU

#     except KeyboardInterrupt:
#         print("Đã nhận lệnh dừng từ người dùng")
#     except Exception as e:
#         print(f"Lỗi trong detect_and_speak: {str(e)}")
#     finally:
#         # Dừng threads
#         stop_event.set()
#         capture_thread.join(timeout=2)
#         detection_thread.join(timeout=2)
#         speak_thread.join(timeout=2)
#         cap.release()
#         cv2.destroyAllWindows()
#         print("Webcam đã được giải phóng")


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
CROWD_ALERT_COOLDOWN = 10  # thời gian giữa các cảnh báo (giây)
CROWD_THRESHOLD = 5  # ngưỡng số người để cảnh báo

# Cảnh báo lặp lại vật thể
spoken_objects = set()
last_speak_reset_time = 0
SPEAK_RESET_INTERVAL = 5  # reset mỗi 5 giây

# Khởi tạo pygame mixer trước để giảm độ trễ
pygame.mixer.pre_init(44100, -16, 2, 2048)
pygame.mixer.init()

def capture_frames(cap, frame_queue, stop_event):
    """Thread để capture frame từ webcam."""
    try:
        while not stop_event.is_set():
            ret, frame = cap.read()
            if not ret:
                print("Không thể đọc khung hình từ webcam.")
                break
            # Đặt frame vào queue
            try:
                frame_queue.put_nowait((frame, time.time()))
            except queue.Full:
                pass  # Bỏ qua nếu queue đầy
    except Exception as e:
        print(f"Lỗi capture frame: {str(e)}")
    finally:
        cap.release()

def process_detections(frame_queue, detection_queue, stop_event, frame_callback=None):
    """Thread để xử lý detection với YOLO."""
    global last_crowd_alert_time, spoken_objects, last_speak_reset_time
    try:
        while not stop_event.is_set():
            try:
                # Lấy frame từ queue
                frame, frame_time = frame_queue.get(timeout=1.0)
            except queue.Empty:
                continue

            # Xử lý detection
            start_time = time.time()
            results = model(frame, device=device)[0]
            detection_time = time.time() - start_time

            detected = set()
            person_count = 0
            current_time = time.time()

            # Reset spoken_objects mỗi 5 giây
            if current_time - last_speak_reset_time > SPEAK_RESET_INTERVAL:
                spoken_objects = set()
                last_speak_reset_time = current_time

            for box in results.boxes:
                cls_id = int(box.cls[0])
                name = model.names[cls_id]
                detected.add(name)
                if name == "person":
                    person_count += 1

            # Cảnh báo đám đông
            if person_count >= CROWD_THRESHOLD and (current_time - last_crowd_alert_time) > CROWD_ALERT_COOLDOWN:
                message = f"Cảnh báo! Phát hiện đám đông gồm {person_count} người."
                detection_queue.put(("crowd", message, person_count, current_time))
                last_crowd_alert_time = current_time

            # Xử lý từng vật thể
            for name in detected:
                if name not in spoken_objects:
                    name_vi = label_map_vi.get(name, name)
                    if name in dangerous_objects:
                        warning = f"Cảnh báo! Phát hiện vật thể nguy hiểm: {dangerous_objects[name]}"
                        detection_queue.put(("dangerous", warning, name, current_time))
                    else:
                        detection_queue.put(("normal", name_vi, name, current_time))
                    spoken_objects.add(name)

            # Hiển thị khung hình (annotated)
            annotated_frame = results.plot()
            cv2.putText(annotated_frame, f"Person: {person_count}", (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)

            # Gửi frame qua callback
            if frame_callback:
                frame_callback(annotated_frame)

            # Log thời gian detection
            print(f"Thời gian detection: {detection_time:.3f}s")

    except Exception as e:
        print(f"Lỗi detection: {str(e)}")

def speak_detections(detection_queue, stop_event, crowd_callback=None):
    """Thread để phát âm các detection với độ trễ tối thiểu."""
    try:
        while not stop_event.is_set():
            try:
                # Lấy detection mới nhất, bỏ qua các mục cũ
                latest_detection = None
                detection_time = 0
                while True:
                    try:
                        detection = detection_queue.get_nowait()
                        detection_time = detection[3]  # Thời gian detection
                        latest_detection = detection
                    except queue.Empty:
                        break

                if latest_detection is None:
                    time.sleep(0.01)  # Giảm tải CPU khi không có detection
                    continue

                detection_type, message, data, _ = latest_detection
                start_speak_time = time.time()

                # Phát âm hoặc phát cảnh báo
                if detection_type == "crowd":
                    speak(message)
                    if crowd_callback:
                        crowd_callback(data)
                elif detection_type == "dangerous":
                    pygame.mixer.music.load('alarm.mp3')
                    pygame.mixer.music.play()
                    speak(message)
                elif detection_type == "normal":
                    speak(message)

                speak_duration = time.time() - start_speak_time
                print(f"Thời gian phát âm: {speak_duration:.3f}s (Tin nhắn: {message})")

            except Exception as e:
                print(f"Lỗi speaking: {str(e)}")
                time.sleep(0.01)

    except Exception as e:
        print(f"Lỗi trong speak_detections: {str(e)}")

def detect_and_speak(crowd_callback=None, frame_callback=None, detection_running=lambda: True):
    """Hàm chính để chạy detection với đa luồng."""
    global last_crowd_alert_time, spoken_objects, last_speak_reset_time

    # Khởi tạo webcam
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        speak("Không thể mở webcam.")
        return

    # Cấu hình webcam
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    cap.set(cv2.CAP_PROP_FPS, 15)

    # Khởi tạo queues và stop event
    frame_queue = queue.Queue(maxsize=5)  # Giảm kích thước queue để giảm độ trễ
    detection_queue = queue.Queue(maxsize=10)  # Giảm kích thước queue
    stop_event = threading.Event()

    # Khởi tạo threads
    capture_thread = threading.Thread(
        target=capture_frames,
        args=(cap, frame_queue, stop_event),
        daemon=True
    )
    detection_thread = threading.Thread(
        target=process_detections,
        args=(frame_queue, detection_queue, stop_event, frame_callback),
        daemon=True
    )
    speak_thread = threading.Thread(
        target=speak_detections,
        args=(detection_queue, stop_event, crowd_callback),
        daemon=True
    )

    try:
        # Bắt đầu threads
        capture_thread.start()
        detection_thread.start()
        speak_thread.start()

        # Main loop kiểm tra detection_running
        while detection_running() and not stop_event.is_set():
            time.sleep(0.1)  # Giảm tải CPU

    except KeyboardInterrupt:
        print("Đã nhận lệnh dừng từ người dùng")
    except Exception as e:
        print(f"Lỗi trong detect_and_speak: {str(e)}")
    finally:
        # Dừng threads
        stop_event.set()
        capture_thread.join(timeout=2)
        detection_thread.join(timeout=2)
        speak_thread.join(timeout=2)
        cap.release()
        cv2.destroyAllWindows()
        print("Webcam đã được giải phóng")