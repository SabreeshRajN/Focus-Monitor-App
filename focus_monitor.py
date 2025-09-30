import cv2
import dlib
from scipy.spatial import distance as dist
import pygame
import tkinter as tk
from tkinter import messagebox
import numpy as np

# --- Function to calculate Eye Aspect Ratio (EAR) ---
def eye_aspect_ratio(eye):
    A = dist.euclidean(eye[1], eye[5])
    B = dist.euclidean(eye[2], eye[4])
    C = dist.euclidean(eye[0], eye[3])
    ear = (A + B) / (2.0 * C)
    return ear

# --- Function to calculate Mouth Aspect Ratio (MAR) ---
def mouth_aspect_ratio(mouth):
    A = dist.euclidean(mouth[13], mouth[19])
    B = dist.euclidean(mouth[14], mouth[18])
    C = dist.euclidean(mouth[15], mouth[17])
    D = dist.euclidean(mouth[12], mouth[16])
    mar = (A + B + C) / (3.0 * D)
    return mar

# --- Function to show the alert popup ---
def show_alert():
    root = tk.Tk()
    root.withdraw()
    messagebox.showwarning("ALERT!", "You seem drowsy! Please take a short break to fresh up.")
    root.destroy()

# --- Main Part of the Code ---

pygame.mixer.init()
pygame.mixer.music.load("alarm 1.wav")

# Define constants for drowsiness detection
EAR_THRESHOLD = 0.17
CONSECUTIVE_FRAMES_EYES = 30
MAR_THRESHOLD = 0.65
CONSECUTIVE_FRAMES_YAWN = 25
NOD_RATIO_THRESHOLD = 0.55 # HEAD POSE
CONSECUTIVE_FRAMES_NOD = 30   # HEAD POSE

# Initialize counters and flags
eye_frame_counter = 0
yawn_frame_counter = 0
nod_frame_counter = 0 # HEAD POSE
alarm_on = False

print("-> Loading facial landmark predictor...")
detector = dlib.get_frontal_face_detector()
predictor = dlib.shape_predictor("shape_predictor_68_face_landmarks.dat")

# Get landmark indices for facial features
(lStart, lEnd) = (42, 48)
(rStart, rEnd) = (36, 42)
(mStart, mEnd) = (48, 68)

print("-> Starting video stream...")
cap = cv2.VideoCapture(0)

while True:
    ret, frame = cap.read()
    if not ret:
        break
    
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY) # <-- THIS IS THE CORRECTED LINE
    faces = detector(gray, 0)

    for face in faces:
        shape = predictor(gray, face)
        shape_np = np.array([(shape.part(i).x, shape.part(i).y) for i in range(68)])

        # Extract features
        leftEye = shape_np[lStart:lEnd]
        rightEye = shape_np[rStart:rEnd]
        mouth = shape_np[mStart:mEnd]
        nose_tip = shape_np[33]      # HEAD POSE
        chin = shape_np[8]           # HEAD POSE
        left_eye_corner = shape_np[36] # HEAD POSE
        right_eye_corner = shape_np[45]# HEAD POSE

        # Calculate ratios
        ear = (eye_aspect_ratio(leftEye) + eye_aspect_ratio(rightEye)) / 2.0
        mar = mouth_aspect_ratio(mouth)

        # HEAD POSE: Calculate Nod Ratio
        nose_chin_dist = dist.euclidean(nose_tip, chin)
        eye_corners_dist = dist.euclidean(left_eye_corner, right_eye_corner)
        nod_ratio = nose_chin_dist / eye_corners_dist

        # Visualize features
        cv2.drawContours(frame, [cv2.convexHull(leftEye)], -1, (0, 255, 0), 1)
        cv2.drawContours(frame, [cv2.convexHull(rightEye)], -1, (0, 255, 0), 1)
        cv2.drawContours(frame, [cv2.convexHull(mouth)], -1, (0, 255, 0), 1)

        # --- Check Drowsiness Conditions ---
        # 1. Eye Closure
        if ear < EAR_THRESHOLD:
            eye_frame_counter += 1
        else:
            eye_frame_counter = 0

        # 2. Yawn
        if mar > MAR_THRESHOLD:
            yawn_frame_counter += 1
        else:
            yawn_frame_counter = 0

        # 3. Head Nod
        if nod_ratio < NOD_RATIO_THRESHOLD:
            nod_frame_counter += 1
        else:
            nod_frame_counter = 0

        # --- Trigger Alarm ---
        if (eye_frame_counter >= CONSECUTIVE_FRAMES_EYES or 
            yawn_frame_counter >= CONSECUTIVE_FRAMES_YAWN or
            nod_frame_counter >= CONSECUTIVE_FRAMES_NOD):
            if not alarm_on:
                alarm_on = True
                pygame.mixer.music.play(-1)
                show_alert()
        else:
            alarm_on = False
            pygame.mixer.music.stop()

        # Display values on screen
        cv2.putText(frame, "EAR: {:.2f}".format(ear), (300, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
        cv2.putText(frame, "MAR: {:.2f}".format(mar), (300, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
        cv2.putText(frame, "Nod: {:.2f}".format(nod_ratio), (300, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2) # HEAD POSE

    cv2.imshow("Focus Monitor", frame)
    key = cv2.waitKey(1) & 0xFF

    if key == ord("q"):
        break

cv2.destroyAllWindows()
cap.release()