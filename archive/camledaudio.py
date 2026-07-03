import cv2
import numpy as np
import os
import time
import datetime
import pathlib
import argparse
import subprocess
import RPi.GPIO as GPIO
from tflite_runtime.interpreter import Interpreter
from tflite_runtime.interpreter import load_delegate

# Argument parsing
parser = argparse.ArgumentParser()
parser.add_argument('--modeldir', required=True, help='Folder containing .tflite and labelmap')
parser.add_argument('--graph', default='detect.tflite', help='.tflite model filename')
parser.add_argument('--labels', default='labelmap.txt', help='Labelmap filename')
parser.add_argument('--threshold', type=float, default=0.5, help='Confidence threshold')
parser.add_argument('--output_path', required=True, help='Output directory')
parser.add_argument('--edgetpu', action='store_true', help='Use Edge TPU')
args = parser.parse_args()

# Load labels
with open(os.path.join(args.modeldir, args.labels), 'r') as f:
    labels = [line.strip() for line in f.readlines()]
if labels[0] == '???':
    del labels[0]

# Load TFLite model
model_path = os.path.join(args.modeldir, args.graph)
if args.edgetpu:
    interpreter = Interpreter(model_path=model_path, experimental_delegates=[load_delegate('libedgetpu.so.1.0')])
else:
    interpreter = Interpreter(model_path=model_path)
interpreter.allocate_tensors()

# Model details
input_details = interpreter.get_input_details()
output_details = interpreter.get_output_details()
height = input_details[0]['shape'][1]
width = input_details[0]['shape'][2]
floating_model = (input_details[0]['dtype'] == np.float32)
input_mean = 127.5
input_std = 127.5

# Output directory
outdir = pathlib.Path(args.output_path) / datetime.datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
outdir.mkdir(parents=True, exist_ok=True)

shared_frame_path = "shared_frame.jpg"
prev_frame = None

# GPIO Setup
GPIO.setmode(GPIO.BCM)
LED_LEFTMOST = 7
LED_LEFT = 5
LED_RIGHT = 6
LED_RIGHTMOST = 26
led_pins = [LED_LEFTMOST, LED_LEFT, LED_RIGHT, LED_RIGHTMOST]
GPIO.setup(led_pins, GPIO.OUT)

def speak(text):
    subprocess.run(["espeak", text])

print("Detection started. Press 'q' to quit.")

try:
    while True:
        if not os.path.exists(shared_frame_path):
            time.sleep(0.01)
            continue

        frame = cv2.imread(shared_frame_path)
        if frame is None:
            time.sleep(0.01)
            continue

        if prev_frame is not None and np.array_equal(prev_frame, frame):
            time.sleep(0.01)
            continue
        prev_frame = frame.copy()

        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        frame_resized = cv2.resize(frame_rgb, (width, height))
        input_data = np.expand_dims(frame_resized, axis=0)
        if floating_model:
            input_data = (np.float32(input_data) - input_mean) / input_std

        interpreter.set_tensor(input_details[0]['index'], input_data)
        interpreter.invoke()

        boxes = interpreter.get_tensor(output_details[0]['index'])[0]
        classes = interpreter.get_tensor(output_details[1]['index'])[0]
        scores = interpreter.get_tensor(output_details[2]['index'])[0]

        # Reset all LEDs
        for pin in led_pins:
            GPIO.output(pin, GPIO.LOW)

        # Frame width division for 4 columns
        col_w = frame.shape[1] // 4
        led_states = [False, False, False, False]

        for i in range(len(scores)):
            if scores[i] > args.threshold:
                ymin = int(max(1, boxes[i][0] * frame.shape[0]))
                xmin = int(max(1, boxes[i][1] * frame.shape[1]))
                ymax = int(min(frame.shape[0], boxes[i][2] * frame.shape[0]))
                xmax = int(min(frame.shape[1], boxes[i][3] * frame.shape[1]))

                cx = (xmin + xmax) // 2

                if cx < col_w:
                    GPIO.output(LED_LEFTMOST, GPIO.HIGH)
                    led_states[0] = True
                elif cx < col_w * 2:
                    GPIO.output(LED_LEFT, GPIO.HIGH)
                    led_states[1] = True
                elif cx < col_w * 3:
                    GPIO.output(LED_RIGHT, GPIO.HIGH)
                    led_states[2] = True
                else:
                    GPIO.output(LED_RIGHTMOST, GPIO.HIGH)
                    led_states[3] = True

                label = f'{labels[int(classes[i])]}: {int(scores[i] * 100)}%'
                cv2.rectangle(frame, (xmin, ymin), (xmax, ymax), (10, 255, 0), 2)
                cv2.putText(frame, label, (xmin, ymin - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)

        if led_states[0] or led_states[1]:
            speak("vehicle ahead left")
        elif led_states[2] or led_states[3]:
            speak("vehicle ahead right")

        timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S%f')
        output_path = outdir / f"{timestamp}.jpg"
        cv2.imwrite(str(output_path), frame)

        cv2.imshow("Vehicle Detection", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

except KeyboardInterrupt:
    print("Detection stopped.")
finally:
    GPIO.cleanup()
    cv2.destroyAllWindows()
