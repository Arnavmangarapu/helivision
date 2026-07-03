import time
import numpy as np
import cv2
import pyttsx3
from picamera2 import Picamera2
from tflite_runtime.interpreter import Interpreter

# --------------------- SETUP ---------------------

# Initialize TTS engine
engine = pyttsx3.init()
engine.setProperty('rate', 150)

def speak(text):
    engine.say(text)
    engine.runAndWait()

# Load TFLite model
MODEL_PATH = "detect.tflite"
LABEL_PATH = "labelmap.txt"
interpreter = Interpreter(model_path=MODEL_PATH)
interpreter.allocate_tensors()

# Get input/output details
input_details = interpreter.get_input_details()
output_details = interpreter.get_output_details()

height = input_details[0]['shape'][1]
width = input_details[0]['shape'][2]

# Load labels
with open(LABEL_PATH, 'r') as f:
    labels = [line.strip() for line in f.readlines()]

# Define vehicle labels
vehicle_labels = {"car", "bus", "truck", "motorcycle"}

# ------------------ CAMERA SETUP ------------------

picam2 = Picamera2()
picam2.preview_configuration.main.size = (width, height)
picam2.preview_configuration.main.format = "RGB888"
picam2.preview_configuration.align()
picam2.configure("preview")
picam2.start()

print("Vehicle detection started...")

last_spoken = 0

try:
    while True:
        frame = picam2.capture_array()
        input_data = np.expand_dims(frame, axis=0).astype(np.uint8)

        # Run inference
        interpreter.set_tensor(input_details[0]['index'], input_data)
        interpreter.invoke()

        boxes = interpreter.get_tensor(output_details[0]['index'])[0]  # Bounding box coordinates
        classes = interpreter.get_tensor(output_details[1]['index'])[0]  # Class index
        scores = interpreter.get_tensor(output_details[2]['index'])[0]  # Confidence scores

        vehicle_detected = False

        for i in range(len(scores)):
            if scores[i] > 0.6:
                class_id = int(classes[i])
                label = labels[class_id]

                if label in vehicle_labels:
                    vehicle_detected = True
                    ymin, xmin, ymax, xmax = boxes[i]
                    (left, top, right, bottom) = (int(xmin * width), int(ymin * height),
                                                  int(xmax * width), int(ymax * height))
                    cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 0), 2)
                    cv2.putText(frame, label, (left, top - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)

        # Show frame
        cv2.imshow("Vehicle Detection", frame)

        # Speak only if not spoken in last 3 seconds
        if vehicle_detected and time.time() - last_spoken > 3:
            speak("Vehicle ahead")
            last_spoken = time.time()

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

except KeyboardInterrupt:
    print("Stopped by user")

finally:
    picam2.stop()
    cv2.destroyAllWindows()
