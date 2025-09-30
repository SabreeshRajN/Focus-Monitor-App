import eel
import cv2
import dlib
from scipy.spatial import distance as dist
import numpy as np
import base64
import threading
import pygame
import os
import sys

# --- Helper function for finding asset files for PyInstaller ---
def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    try:
        # PyInstaller creates a temp folder and stores path in _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")

    # We need to look inside the 'web' folder for our assets
    return os.path.join(base_path, 'web', relative_path)

# --- Initialize Eel and Pygame ---
eel.init('web')
pygame.mixer.init()

# --- Load Audio and Model Files ---
try:
    alert_sound = pygame.mixer.Sound(resource_path("alarm_alert.wav"))
    timer_sound = pygame.mixer.Sound(resource_path("alarm_timer.wav"))
except Exception as e:
    print(f"Warning: Could not load sound files. Audio will not play. Error: {e}")
    alert_sound = timer_sound = None

print("-> Loading facial landmark predictor...")
try:
    detector = dlib.get_frontal_face_detector()
    predictor = dlib.shape_predictor(resource_path("shape_predictor_68_face_landmarks.dat"))
except Exception as e:
    print(f"Fatal Error: Could not load Dlib model. Exiting. Error: {e}")
    exit()

# --- Drowsiness Detection Constants ---
EAR_THRESHOLD = 0.22
CONSECUTIVE_FRAMES_EYES = 30
MAR_THRESHOLD = 0.65
CONSECUTIVE_FRAMES_YAWN = 25
NOD_RATIO_THRESHOLD = 0.55
CONSECUTIVE_FRAMES_NOD = 30

# Landmark indices for facial features
(lStart, lEnd) = (42, 48)
(rStart, rEnd) = (36, 42)
(mStart, mEnd) = (48, 68)

# --- Helper Functions ---
def eye_aspect_ratio(eye):
    A = dist.euclidean(eye[1], eye[5])
    B = dist.euclidean(eye[2], eye[4])
    C = dist.euclidean(eye[0], eye[3])
    return (A + B) / (2.0 * C)

def mouth_aspect_ratio(mouth):
    A = dist.euclidean(mouth[13], mouth[19])
    B = dist.euclidean(mouth[14], mouth[18])
    C = dist.euclidean(mouth[15], mouth[17])
    D = dist.euclidean(mouth[12], mouth[16])
    return (A + B + C) / (3.0 * D)

# --- Main Monitoring Logic ---
stop_monitoring_flag = False

def monitor_loop():
    global stop_monitoring_flag
    
    eye_frame_counter, yawn_frame_counter, nod_frame_counter = 0, 0, 0
    
    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    
    if not cap.isOpened():
        print("Error: Could not open video stream in thread.")
        eel.hide_loading_indicator()()
        return

    print("-> Video stream started successfully in background thread.")
    eel.hide_loading_indicator()()

    while not stop_monitoring_flag:
        ret, frame = cap.read()
        if not ret:
            break

        frame = cv2.flip(frame, 1)
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = detector(gray, 0)

        for face in faces:
            shape = predictor(gray, face)
            shape_np = np.array([(p.x, p.y) for p in shape.parts()])

            leftEye = shape_np[lStart:lEnd]
            rightEye = shape_np[rStart:rEnd]
            mouth = shape_np[mStart:mEnd]
            nose_tip = shape_np[33]
            chin = shape_np[8]
            left_eye_corner = shape_np[36]
            right_eye_corner = shape_np[45]

            ear = (eye_aspect_ratio(leftEye) + eye_aspect_ratio(rightEye)) / 2.0
            mar = mouth_aspect_ratio(mouth)
            nod_ratio = dist.euclidean(nose_tip, chin) / dist.euclidean(left_eye_corner, right_eye_corner)

            if ear < EAR_THRESHOLD: eye_frame_counter += 1
            else: eye_frame_counter = 0

            if mar > MAR_THRESHOLD: yawn_frame_counter += 1
            else: yawn_frame_counter = 0

            if nod_ratio < NOD_RATIO_THRESHOLD: nod_frame_counter += 1
            else: nod_frame_counter = 0

            if (eye_frame_counter >= CONSECUTIVE_FRAMES_EYES or 
                yawn_frame_counter >= CONSECUTIVE_FRAMES_YAWN or
                nod_frame_counter >= CONSECUTIVE_FRAMES_NOD):
                
                if alert_sound:
                    alert_sound.play()
                
                eel.show_alert_js()()
                eye_frame_counter, yawn_frame_counter, nod_frame_counter = 0, 0, 0

        _, buffer = cv2.imencode('.jpg', frame)
        jpg_as_text = base64.b64encode(buffer).decode('utf-8')
        eel.update_video_feed(jpg_as_text)
        eel.sleep(0.01)

    cap.release()
    print("-> Monitoring thread stopped.")

# --- Functions Exposed to JavaScript ---
@eel.expose
def start_monitoring():
    global stop_monitoring_flag
    stop_monitoring_flag = False
    thread = threading.Thread(target=monitor_loop)
    thread.start()

@eel.expose
def stop_monitoring():
    global stop_monitoring_flag
    stop_monitoring_flag = True

@eel.expose
def play_timer_sound():
    if timer_sound:
        timer_sound.play()

@eel.expose
def stop_all_sounds():
    pygame.mixer.stop()

# --- Start the Application ---
if __name__ == "__main__":
    print("-> UI is about to start...")
    try:
        eel.start('welcome.html', size=(1100, 700), mode='edge')
    except Exception as e:
        print(f"--- ERROR LAUNCHING EEL --- \n{e}")