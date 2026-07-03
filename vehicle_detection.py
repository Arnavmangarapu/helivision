"""
Vehicle Detection Service

Reads shared_frame.jpg, runs TensorFlow Lite object detection,
activates LEDs, displays on OLED, speaks alerts, and saves output.
"""
import argparse
import datetime
import time
import subprocess
from pathlib import Path

import cv2
import numpy as np
import os
from tflite_runtime.interpreter import Interpreter
from tflite_runtime.interpreter import load_delegate
import RPi.GPIO as GPIO

# === OLED DISPLAY LIBRARIES ===
import board
import busio
from PIL import Image, ImageDraw
import adafruit_ssd1306

PROJECT_ROOT = Path(__file__).resolve().parent
SHARED_FRAME = PROJECT_ROOT / "shared_frame.jpg"

# === GPIO pin setup ===
LED_PINS = [5, 6, 13, 26]
GPIO.setmode(GPIO.BCM)
for pin in LED_PINS:
    GPIO.setup(pin, GPIO.OUT)
    GPIO.output(pin, GPIO.LOW)

# === OLED Setup ===
i2c = busio.I2C(board.SCL, board.SDA)
oled = adafruit_ssd1306.SSD1306_I2C(128, 64, i2c)
oled.fill(0)
oled.show()

# === TFLite model setup ===
parser = argparse.ArgumentParser()
parser.add_argument('--modeldir', required=True)
parser.add_argument('--graph', default='detect.tflite')
parser.add_argument('--labels', default='labelmap.txt')
parser.add_argument('--threshold', type=float, default=0.5)
parser.add_argument('--output_path', required=True)
parser.add_argument('--edgetpu', action='store_true')
args = parser.parse_args()

with open(os.path.join(args.modeldir, args.labels), 'r') as f:
    labels = [line.strip() for line in f.readlines()]
if labels[0] == '???': del labels[0]

model_path = os.path.join(args.modeldir, args.graph)
interpreter = Interpreter(model_path=model_path) if not args.edgetpu else Interpreter(
    model_path=model_path, experimental_delegates=[load_delegate('libedgetpu.so.1.0')])
interpreter.allocate_tensors()

input_details = interpreter.get_input_details()
output_details = interpreter.get_output_details()
height = input_details[0]['shape'][1]
width = input_details[0]['shape'][2]
floating_model = input_details[0]['dtype'] == np.float32

input_mean = 127.5
input_std = 127.5

outdir = Path(args.output_path) / datetime.datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
outdir.mkdir(parents=True, exist_ok=True)

shared_frame_path = str(SHARED_FRAME)
prev_frame = None
last_voice_time = 0
audio_start_time = None

print("Detection started. Press 'q' to quit.")

try:
    while True:
        if not os.path.exists(shared_frame_path):
            time.sleep(0.01)
            continue

        frame = cv2.imread(shared_frame_path)
        if frame is None or (prev_frame is not None and np.array_equal(prev_frame, frame)):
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

        column_counts = [0, 0, 0, 0]
        frame_w = frame.shape[1]

        # === OLED Image Buffer ===
        image = Image.new("1", (128, 64))
        draw = ImageDraw.Draw(image)

        for i in range(len(scores)):
            if scores[i] > args.threshold:
                ymin = int(max(1, boxes[i][0] * frame.shape[0]))
                xmin = int(max(1, boxes[i][1] * frame.shape[1]))
                ymax = int(min(frame.shape[0], boxes[i][2] * frame.shape[0]))
                xmax = int(min(frame.shape[1], boxes[i][3] * frame.shape[1]))
                x_center = (xmin + xmax) // 2
                y_center = (ymin + ymax) // 2

                # For LED logic
                col_index = x_center * 4 // frame_w
                col_index = min(col_index, 3)
                column_counts[col_index] += 1

                # For OLED: draw dot
                dot_x = int(x_center * 128 / frame.shape[1])
                dot_y = int(y_center * 64 / frame.shape[0])
                draw.rectangle((dot_x, dot_y, dot_x + 1, dot_y + 1), fill=255)

                # For display
                cv2.rectangle(frame, (xmin, ymin), (xmax, ymax), (10, 255, 0), 2)
                label = f'{labels[int(classes[i])]}: {int(scores[i] * 100)}%'
                cv2.putText(frame, label, (xmin, ymin - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)

        # === Optional: draw quadrant cross lines ===
        draw.line([(64, 0), (64, 64)], fill=1)
        draw.line([(0, 32), (128, 32)], fill=1)
        oled.image(image)
        oled.show()

        # === LED Control ===
        for idx, count in enumerate(column_counts):
            GPIO.output(LED_PINS[idx], GPIO.HIGH if count > 0 else GPIO.LOW)

        # === Voice output logic with cooldown and traffic signal check ===
        now = time.time()
        vehicle_detected = any(column_counts)
        traffic_signal_detected = any(labels[int(classes[i])] == "traffic signal" and scores[i] > args.threshold for i in range(len(scores)))

        if not hasattr(subprocess, 'multi_spoken'):
            subprocess.multi_spoken = False  # to track if multiple spoken
            subprocess.normal_mode = True    # to track normal mode

        if traffic_signal_detected:
            last_voice_time = now
            audio_start_time = None
            subprocess.multi_spoken = False
            subprocess.normal_mode = True
        else:
            total_left = column_counts[0] + column_counts[1]
            total_right = column_counts[2] + column_counts[3]

            if total_left > 2 or total_right > 2:
                if not subprocess.multi_spoken:
                    if total_left > 2:
                        subprocess.Popen(['espeak', 'multiple vehicles left'])
                    elif total_right > 2:
                        subprocess.Popen(['espeak', 'multiple vehicles right'])
                    last_voice_time = now
                    audio_start_time = None
                    subprocess.multi_spoken = True
                    subprocess.normal_mode = False
            elif total_left <= 2 and total_right <= 2:
                if not subprocess.normal_mode:
                    subprocess.normal_mode = True
                    subprocess.multi_spoken = False
                if vehicle_detected:
                    if audio_start_time is None:
                        audio_start_time = now
                    elif now - audio_start_time >= 5 and now - last_voice_time > 10:
                        if column_counts[0] > 0 or column_counts[1] > 0:
                            subprocess.Popen(['espeak', 'vehicle ahead left'])
                            last_voice_time = now
                            audio_start_time = None
                        elif column_counts[2] > 0 or column_counts[3] > 0:
                            subprocess.Popen(['espeak', 'vehicle ahead right'])
                            last_voice_time = now
                            audio_start_time = None
                else:
                    audio_start_time = None

        # === Save output ===
        timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S%f')
        output_path = outdir / f"{timestamp}.jpg"
        cv2.imwrite(str(output_path), frame)

        cv2.imshow("Vehicle Detection", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

        time.sleep(0.01)

except KeyboardInterrupt:
    print("Stopped by user.")

finally:
    cv2.destroyAllWindows()
    GPIO.cleanup()
    oled.fill(0)
    oled.show()
