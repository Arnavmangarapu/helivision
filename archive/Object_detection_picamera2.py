import time
import pygame
import numpy as np
import cv2
from picamera2 import Picamera2
from tflite_runtime.interpreter import Interpreter
from gtts import gTTS
import os

# Constants
IM_WIDTH = 640
IM_HEIGHT = 480
MIN_CONF_THRESHOLD = 0.6
VEHICLE_CLASSES = [3, 4, 6, 8]  # car, motorcycle, bus, truck

# Load TFLite model
interpreter = Interpreter(model_path="detect.tflite")
interpreter.allocate_tensors()

input_details = interpreter.get_input_details()
output_details = interpreter.get_output_details()

# Setup Picamera2
picam2 = Picamera2()
picam2.configure(picam2.create_preview_configuration(main={"format": 'RGB888', "size": (IM_WIDTH, IM_HEIGHT)}))
picam2.start()

# Setup pygame audio
pygame.mixer.init()

def speak(text):
    tts = gTTS(text=text, lang='en')
    tts.save('vehicle_alert.mp3')
    pygame.mixer.music.load('vehicle_alert.mp3')
    pygame.mixer.music.play()
    while pygame.mixer.music.get_busy():
        continue

last_alert_time = time.time()

print("Starting vehicle detection... Press Ctrl+C to stop.")

try:
    while True:
        frame = picam2.capture_array()
        input_data = cv2.resize(frame, (input_details[0]['shape'][2], input_details[0]['shape'][1]))
        input_data = np.expand_dims(input_data, axis=0).astype(np.uint8)

        interpreter.set_tensor(input_details[0]['index'], input_data)
        interpreter.invoke()

        boxes = interpreter.get_tensor(output_details[0]['index'])[0]
        classes = interpreter.get_tensor(output_details[1]['index'])[0].astype(np.int32)
        scores = interpreter.get_tensor(output_details[2]['index'])[0]

        detected_vehicles = False
        for i in range(len(scores)):
            if scores[i] > MIN_CONF_THRESHOLD and classes[i] in VEHICLE_CLASSES:
                print(f"Detected class {classes[i]} with confidence {scores[i]:.2f}")
                detected_vehicles = True
                break

        if detected_vehicles and (time.time() - last_alert_time > 5):
            speak("Vehicle detected")
            last_alert_time = time.time()

except KeyboardInterrupt:
    print("Stopping detection...")
finally:
    pygame.mixer.quit()
    picam2.stop()
