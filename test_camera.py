import cv2
CAMERA_INDEX = 0 # Try 0, then 1, then 2

cap = cv2.VideoCapture(CAMERA_INDEX)

if not cap.isOpened():
    print(f"FATAL ERROR: Cannot open camera at index {CAMERA_INDEX}")
else:
    print(f"Success! Camera at index {CAMERA_INDEX} is working. Press 'q' to quit.")
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        cv2.imshow('Camera Test', frame)
        if cv2.waitKey(1) == ord('q'):
            break
    cap.release()
    cv2.destroyAllWindows()