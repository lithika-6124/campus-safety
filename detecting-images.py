import cv2
import time
import requests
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

    with open(image_path, 'rb') as photo:
        requests.post(
            url,
            data={"chat_id": CHAT_ID, "caption": caption},
            files={"photo": photo},
            timeout=5
        )

# ================= LIVE CAMERA DETECTION =================
def detect_objects_live_camera():
    model = YOLO('./runs/detect/Normal_Compressed/weights/best.pt')
    cap = cv2.VideoCapture(0)

    if not cap.isOpened():
        print("❌ Camera not opened")
        return

    # Keywords to catch ALL gun-related labels
    suspicious_keywords = [
        "gun", "knife", "pistol", "firearm",
        "weapon", "handgun", "revolver"
    ]

    alert_active = False  # resets when object disappears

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

                    # -------- FIXED GUN / KNIFE CHECK --------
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

        # ================= EMERGENCY ALERT =================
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

            # Send alert IMMEDIATELY (once per detection event)
            if not alert_active:
                img_path = "alert_image.jpg"
                cv2.imwrite(img_path, frame)
                send_telegram_alert(img_path, detected_label)
                alert_active = True
        else:
            # Reset alert when no suspicious object
            alert_active = False

        cv2.imshow("YOLO Live Security Monitoring", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()

# ================= RUN =================
detect_objects_live_camera()
