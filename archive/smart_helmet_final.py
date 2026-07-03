#!/usr/bin/env python3
import cv2
import numpy as np
import tflite_runtime.interpreter as tflite
import time
import os
import threading
import RPi.GPIO as GPIO

# === GPIO PIN ASSIGNMENTS ===
# Ultrasonic Sensor for Vehicle Detection (Front)
TRIG_FRONT_VEHICLE = 23
ECHO_FRONT_VEHICLE = 24

# Ultrasonic Sensor for Pothole Detection (Front)
TRIG_FRONT_POTHOLE = 17
ECHO_FRONT_POTHOLE = 27

# Radar Sensors (left and right)
RADAR_LEFT = 19
RADAR_RIGHT = 21

# LED Indicators
LED_LEFT = 26
LED_RIGHT = 6
LED_FRONT = 29
LED_POTHOLE = 25

# === GPIO Setup ===
GPIO.setmode(GPIO.BCM)
GPIO.setwarnings(False)

# Setup Ultrasonic sensors
GPIO.setup(TRIG_FRONT_VEHICLE, GPIO.OUT)
GPIO.setup(ECHO_FRONT_VEHICLE, GPIO.IN)
GPIO.setup(TRIG_FRONT_POTHOLE, GPIO.OUT)
GPIO.setup(ECHO_FRONT_POTHOLE, GPIO.IN)

# Radar sensors
GPIO.setup(RADAR_LEFT, GPIO.IN)
GPIO.setup(RADAR_RIGHT, GPIO.IN)

# LEDs
GPIO.setup(LED_LEFT, GPIO.OUT)
GPIO.setup(LED_RIGHT, GPIO.OUT)
GPIO.setup(LED_FRONT, GPIO.OUT)
GPIO.setup(LED_POTHOLE, GPIO.OUT)

# === Voice Alert ===
def speak(message):
    os.system('espeak "{}"'.format(message))

# === Camera Vehicle Detection ===
interpreter = tflite.Interpreter(model_path="/home/helmet/vehicle-detector/detect.tflite")
interpreter.allocate_tensors()
input_details = interpreter.get_input_details()
output_details = interpreter.get_output_details()

def detect_vehicle(frame):
    input_shape = input_details[0]['shape']
    img = cv2.resize(frame, (input_shape[2], input_shape[1]))
    img = np.expand_dims(img, axis=0)
    img = (np.float32(img) - 127.5) / 127.5

    interpreter.set_tensor(input_details[0]['index'], img)
    interpreter.invoke()
    predictions = interpreter.get_tensor(output_details[0]['index'])

    for obj in predictions[0]:
        conf = obj[1]
        if conf > 0.5:
            xpos = (obj[2] + obj[4]) / 2
            if xpos < 0.4:
                speak("Vehicle from left")
                GPIO.output(LED_LEFT, True)
                time.sleep(0.5)
                GPIO.output(LED_LEFT, False)
            elif xpos > 0.6:
                speak("Vehicle from right")
                GPIO.output(LED_RIGHT, True)
                time.sleep(0.5)
                GPIO.output(LED_RIGHT, False)
            else:
                speak("Vehicle ahead")
                GPIO.output(LED_FRONT, True)
                time.sleep(0.5)
                GPIO.output(LED_FRONT, False)

def camera_thread():
    cap = cv2.VideoCapture(0)
    while True:
        ret, frame = cap.read()
        if ret:
            detect_vehicle(frame)
        time.sleep(1)

# === Distance Reading Function ===
def get_distance(trig, echo):
    GPIO.output(trig, False)
    time.sleep(0.0002)
    GPIO.output(trig, True)
    time.sleep(0.00001)
    GPIO.output(trig, False)

    pulse_start = time.time()
    timeout = pulse_start + 0.04
    while GPIO.input(echo) == 0 and time.time() < timeout:
        pulse_start = time.time()

    while GPIO.input(echo) == 1 and time.time() < timeout:
        pulse_end = time.time()

    pulse_duration = pulse_end - pulse_start
    distance = pulse_duration * 17150
    return distance

def ultrasonic_thread():
    while True:
        try:
            dist_vehicle = get_distance(TRIG_FRONT_VEHICLE, ECHO_FRONT_VEHICLE)
            dist_pothole = get_distance(TRIG_FRONT_POTHOLE, ECHO_FRONT_POTHOLE)

            if 300 <= dist_vehicle <= 500:
                speak("Speed breaker ahead")
                GPIO.output(LED_FRONT, True)
                time.sleep(0.5)
                GPIO.output(LED_FRONT, False)

            if dist_pothole > 800:
                speak("Pothole ahead")
                GPIO.output(LED_POTHOLE, True)
                time.sleep(0.5)
                GPIO.output(LED_POTHOLE, False)
        except:
            pass

        time.sleep(0.5)

# === Radar Sensor Thread ===
def radar_thread():
    while True:
        if GPIO.input(RADAR_LEFT):
            speak("Vehicle approaching from left")
            GPIO.output(LED_LEFT, True)
            time.sleep(0.5)
            GPIO.output(LED_LEFT, False)
        if GPIO.input(RADAR_RIGHT):
            speak("Vehicle approaching from right")
            GPIO.output(LED_RIGHT, True)
            time.sleep(0.5)
            GPIO.output(LED_RIGHT, False)
        time.sleep(0.2)

# === Main ===
if __name__ == "__main__":
    try:
        t1 = threading.Thread(target=camera_thread)
        t2 = threading.Thread(target=ultrasonic_thread)
        t3 = threading.Thread(target=radar_thread)
        t1.daemon = True
        t2.daemon = True
        t3.daemon = True
        t1.start()
        t2.start()
        t3.start()


        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("Exiting...")
    finally:
        GPIO.cleanup()
