import cv2
import time
import requests
import serial
from ultralytics import YOLO

# ================= TELEGRAM CONFIG =================
BOT_TOKEN = "8381069977:AAEo4FTfhdxM7C_fn9ia_6o4SZBrAtMC3Vo"
CHAT_ID = "5921750517"

# ================= SERIAL CONFIG =================
SERIAL_PORT = "COM5"   # ⚠️ Change this to your port (Check Device Manager)
BAUD_RATE = 9600

try:
    ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
    time.sleep(2)  # wait for Arduino reset
    print("✅ Serial connected")
except:
    ser = None
    print("❌ Serial not connected")

def send_telegram_alert(image_path, detected_object):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendPhoto"
    caption = (
        "🚨 EMERGENCY ALERT 🚨\n\n"
        "Suspicious activity detected!\n"
        f"Object: {detected_object.upper()}"
    )

    with open(image_path, 'rb') as photo:
        requests.post(
            url,
            data={"chat_id": CHAT_ID, "caption": caption},
            files={"photo": photo},
            timeout=5
        )

# ================= CAMERA AUTO-DETECTION =================
def get_working_camera():
    for i in range(6):
        cap = cv2.VideoCapture(i, cv2.CAP_DSHOW)
        if cap.isOpened():
            print(f"✅ Camera found at index {i}")
            return cap
        cap.release()
    return None

# ================= LIVE CAMERA DETECTION =================
def detect_objects_live_camera():
    model = YOLO('./runs/detect/Normal_Compressed/weights/best.pt')

    cap = get_working_camera()
    if cap is None:
        print("❌ No working camera found")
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

        # ================= EMERGENCY SECTION =================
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
                # Send Telegram
                img_path = "alert_image.jpg"
                cv2.imwrite(img_path, frame)
                send_telegram_alert(img_path, detected_label)

                # 🔴 SEND SERIAL "1"
                if ser:
                    ser.write(b'1\n')
                    print("📡 Serial Sent: 1")

                alert_active = True
        else:
            # 🟢 Send "0" when object disappears
            if alert_active:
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
