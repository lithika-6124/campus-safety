import cv2
import time
import requests
import serial
from ultralytics import YOLO

# ================= TELEGRAM CONFIG =================
BOT_TOKEN = "5888929193:AAFEivss3vTNg5h0xZzVXWfcVpiG0ZRz8Uw"
CHAT_ID = "1460273798"

def send_telegram_alert(image_path, detected_object):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendPhoto"
    caption = (
        "🚨 EMERGENCY ALERT 🚨\n\n"
        "Suspicious activity detected!\n"
        f"Object: {detected_object.upper()}"
    )

    try:
        with open(image_path, 'rb') as photo:
            requests.post(
                url,
                data={"chat_id": CHAT_ID, "caption": caption},
                files={"photo": photo},
                timeout=5
            )
        print("📨 Telegram alert sent")
    except:
        print("❌ Failed to send Telegram alert")

# ================= SERIAL CONFIG =================
SERIAL_PORT = "COM5"   # ⚠️ Change if needed (check Device Manager)
BAUD_RATE = 9600

try:
    ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
    time.sleep(2)
    print("✅ Serial connected")
except:
    ser = None
    print("❌ Serial not connected")

# ================= LIVE CAMERA DETECTION =================
def detect_objects_live_camera():
    model = YOLO('./runs/detect/Normal_Compressed/weights/best.pt')

    # 🔥 Windows 11 USB Camera Setup
    cap = cv2.VideoCapture(1, cv2.CAP_MSMF)

    if not cap.isOpened():
        print("Trying alternate index...")
        cap = cv2.VideoCapture(2, cv2.CAP_MSMF)

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    if not cap.isOpened():
        print("❌ USB Camera not opened")
        return

    suspicious_keywords = [
        "gun", "knife", "pistol", "firearm",
        "weapon", "handgun", "revolver"
    ]

    alert_active = False

    print("✅ Live camera started... Press 'q' to exit")

    while True:
        ret, frame = cap.read()
        if not ret:
            print("❌ Failed to grab frame")
            break

        results = model(frame)
        emergency_detected = False
        detected_label = ""

        for result in results:
            classes = result.names
            boxes = result.boxes

            for i in range(len(boxes)):
                cls_id = int(boxes.cls[i])
                conf = float(boxes.conf[i])
                x1, y1, x2, y2 = map(int, boxes.xyxy[i])

                label_name = classes[cls_id].lower()

                if conf >= 0.5:
                    color = (0, 255, 0)

                    if any(word in label_name for word in suspicious_keywords):
                        emergency_detected = True
                        detected_label = label_name
                        color = (0, 0, 255)

                    cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
                    cv2.putText(
                        frame,
                        f"{label_name} {conf:.2f}",
                        (x1, y1 - 10),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.6,
                        color,
                        2
                    )

        # ================= EMERGENCY ACTION =================
        if emergency_detected:
            cv2.putText(
                frame,
                "🚨 EMERGENCY ALERT: SUSPICIOUS ACTIVITY DETECTED!",
                (20, 50),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.9,
                (0, 0, 255),
                3
            )

            if not alert_active:
                img_path = "alert_image.jpg"
                cv2.imwrite(img_path, frame)

                send_telegram_alert(img_path, detected_label)

                # 🔴 Send Serial 1
                if ser:
                    ser.write(b'1\n')
                    print("📡 Serial Sent: 1")

                alert_active = True
        else:
            if alert_active:
                # 🟢 Send Serial 0
                if ser:
                    ser.write(b'0\n')
                    print("📡 Serial Sent: 0")

            alert_active = False

        cv2.imshow("YOLO Live Security Monitoring", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()

# ================= RUN =================
detect_objects_live_camera()
