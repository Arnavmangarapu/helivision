import cv2
import numpy as np
import os
import time
import datetime
import pathlib
import argparse
import RPi.GPIO as GPIO
from tflite_runtime.interpreter import Interpreter
from tflite_runtime.interpreter import load_delegate

# GPIO Setup
LED_PINS = {
    'leftmost': 7,
    'left': 5,
    'right': 6,
    'rightmost': 26
}
GPIO.setmode(GPIO.BCM)
for pin in LED_PINS.values():
    GPIO.setup(pin, GPIO.OUT)
    GPIO.output(pin, False)

def indicate_led(column_index):
    # Turn off all LEDs first
    for pin in LED_PINS.values():
        GPIO.output(pin, False)
    # Light up the corresponding LED
    columns = ['leftmost', 'left', 'right', 'rightmost']
    if 0 <= column_index < 4:
        GPIO.output(LED_PINS[columns[column_index]], True)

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
if labels[0] == '???': del labels[0]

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

print("Detection started. Press 'q' to quit.")

try:
    while True:
        if not os.path.exists(shared_frame_path):
            time.sleep(0.1)
            continue

        frame = cv2.imread(shared_frame_path)
        if frame is None:
            time.sleep(0.1)
            continue

        # Skip repeated frame
        if prev_frame is not None and np.array_equal(prev_frame, frame):
            time.sleep(0.1)
            continue
        prev_frame = frame.copy()

        # Preprocess
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        frame_resized = cv2.resize(frame_rgb, (width, height))
        input_data = np.expand_dims(frame_resized, axis=0)
        if floating_model:
            input_data = (np.float32(input_data) - input_mean) / input_std

        # Run detection
        interpreter.set_tensor(input_details[0]['index'], input_data)
        interpreter.invoke()

        boxes = interpreter.get_tensor(output_details[0]['index'])[0]
        classes = interpreter.get_tensor(output_details[1]['index'])[0]
        scores = interpreter.get_tensor(output_details[2]['index'])[0]

        # Determine frame width for column slicing
        frame_width = frame.shape[1]
        column_width = frame_width / 4
        led_set = False

        for i in range(len(scores)):
            if scores[i] > args.threshold:
                ymin = int(max(1, boxes[i][0] * frame.shape[0]))
                xmin = int(max(1, boxes[i][1] * frame.shape[1]))
                ymax = int(min(frame.shape[0], boxes[i][2] * frame.shape[0]))
                xmax = int(min(frame.shape[1], boxes[i][3] * frame.shape[1]))

                # Draw rectangle
                cv2.rectangle(frame, (xmin, ymin), (xmax, ymax), (10, 255, 0), 2)
                label = f'{labels[int(classes[i])]}: {int(scores[i] * 100)}%'
                cv2.putText(frame, label, (xmin, ymin - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)

                # LED Logic - single object trigger only one LED
                if not led_set:
                    center_x = (xmin + xmax) / 2
                    column_index = int(center_x // column_width)
                    indicate_led(column_index)
                    led_set = True

        if not led_set:
            for pin in LED_PINS.values():
                GPIO.output(pin, False)

        # Save result
        timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S%f')
        output_path = outdir / f"{timestamp}.jpg"
        cv2.imwrite(str(output_path), frame)

        # Optional: show live
        cv2.imshow("Vehicle Detection", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

        time.sleep(0.1)

except KeyboardInterrupt:
    print("Detection stopped.")
finally:
    GPIO.cleanup()
    cv2.destroyAllWindows()
