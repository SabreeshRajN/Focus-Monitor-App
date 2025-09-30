import dlib
print("-> Attempting to load Dlib predictor...")
try:
    predictor = dlib.shape_predictor("shape_predictor_68_face_landmarks.dat")
    print(">>> SUCCESS! Dlib predictor loaded correctly. <<<")
except Exception as e:
    print(f"--- ERROR loading Dlib predictor: {e} ---")