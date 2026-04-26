import cv2
import pytesseract
import datetime
import warnings
import threading
import time
import numpy as np

warnings.filterwarnings("ignore", category=UserWarning)

# --- TESSERACT YOLUNU TANITIN (Kurduğunuz yere göre burayı güncelleyin) ---
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

# Tesseract Ayarı:
# --psm 7: Görüntüyü tek bir satır metin olarak kabul et.
# -c tessedit_char_whitelist=0123456789: SADECE BU RAKAMLARI TANI (Harf okumaz)
tess_config = '--psm 7 -c tessedit_char_whitelist=0123456789'

video_yolu = 'videoplayback2.mp4'
cap = cv2.VideoCapture(video_yolu)

# Videoyu 8. dakikaya atlat
cap.set(cv2.CAP_PROP_POS_MSEC, (8 * 60 + 35) * 1000)

hedef_sayi = "393997"
fps = cap.get(cv2.CAP_PROP_FPS) or 30
width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

# --- HASSAS KUTUCUK KOORDİNATLARI (Daha önce ayarladığımız yer) ---
box_w, box_h = 140, 50
roi_x1 = 70
roi_x2 = roi_x1 + box_w
roi_y1 = height - 180 + 50
roi_y2 = roi_y1 + box_h

son_okunan = "---"
is_processing = False
processed_roi = None


def ocr_worker(roi_img, zaman_str):
    global son_okunan, is_processing, processed_roi
    try:
        # Hiçbir işlem yok, ekranda ne görüyorsa o
        processed_roi = roi_img

        # Tesseract Okuma (Doğrudan ham görüntü üzerinden)
        # --psm 7: Görüntüyü tek bir satır sayı olarak kabul et
        custom_config = r'--oem 3 --psm 7 -c tessedit_char_whitelist=0123456789'
        numara = pytesseract.image_to_string(roi_img, config=custom_config).strip()

        if numara:
            son_okunan = numara
            print(f"[{zaman_str}] Okunan: {numara}")

            if hedef_sayi in numara:
                print(f"!!! EŞLEŞME BULDUM: {numara} !!!")
                with open("sonuclar.txt", "a") as f:
                    f.write(f"[{zaman_str}] {numara} bulundu\n")
    except Exception as e:
        print(f"Hata: {e}")
    finally:
        is_processing = False

print("Tesseract ile Akıcı Takip Başladı...")

last_scan_time = 0
scan_interval = 0.33  # Saniyede 3 tarama

while cap.isOpened():
    ret, frame = cap.read()
    if not ret: break

    current_real_time = time.time()
    milisaniye = cap.get(cv2.CAP_PROP_POS_MSEC)
    zaman_formati = str(datetime.timedelta(seconds=int(milisaniye / 1000)))

    if current_real_time - last_scan_time >= scan_interval:
        if not is_processing:
            is_processing = True
            last_scan_time = current_real_time
            roi = frame[roi_y1:roi_y2, roi_x1:roi_x2].copy()
            threading.Thread(target=ocr_worker, args=(roi, zaman_formati), daemon=True).start()

    # Pencereler
    if processed_roi is not None:
        cv2.imshow('Tesseract Neyi Goruyor', processed_roi)

    cv2.rectangle(frame, (roi_x1, roi_y1), (roi_x2, roi_y2), (0, 0, 255), 2)
    cv2.putText(frame, f"Tesseract: {son_okunan}", (roi_x1, roi_y1 - 10),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

    display_frame = cv2.resize(frame, (640, 360))

    cv2.imshow('Kura Takip', display_frame)

    if cv2.waitKey(int(1000 / fps)) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()