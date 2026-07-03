#!/usr/bin/env python3
import RPi.GPIO as GPIO
import time
import cv2
import os

# === GPIO SETUP ===
GPIO.setmode(GPIO.BCM)
GPIO.setwarnings(False)

# Pin Definitions
TRIG_FRONT = 23
ECHO_FRONT = 24

TRIG_POTHOLE = 17
ECHO_POTHOLE = 27

RADAR_LEFT = 19
RADAR_RIGHT = 21

LED_LEFT = 26
LED_RIGHT = 6
LED_FRONT = 5

# Setup Ultrasonic Pins
GPIO.setup(TRIG_FRONT, GPIO.OUT)
GPIO.setup(ECHO_FRONT, GPIO.IN)
GPIO.setup(TRIG_POTHOLE, GPIO.OUT)
GPIO.setup(ECHO_POTHOLE, GPIO.IN)

# Setup Radar Pins
GPIO.setup(RADAR_LEFT, GPIO.IN)
GPIO.setup(RADAR_RIGHT, GPIO.IN)

# Setup LED Pins
GPIO.setup(LED_LEFT, GPIO.OUT)
GPIO.setup(LED_RIGHT, GPIO.OUT)
GPIO.setup(LED_FRONT, GPIO.OUT)

# === Helper Functions ===
def test_ultrasonic(trig, echo, label):
    GPIO.output(trig, False)
    time.sleep(0.1)
    GPIO.output(trig, True)
    time.sleep(0.00001)
    GPIO.output(trig, False)

    pulse_start = time.time()
    timeout = pulse_start + 0.04

    while GPIO.input(echo) == 0:
        pulse_start = time.time()
        if pulse_start > timeout:
            print(f"{label}: No echo received (timeout)")
            return

    pulse_end = time.time()
    while GPIO.input(echo) == 1:
        pulse_end = time.time()
        if pulse_end - pulse_start > 0.04:
            print(f"{label}: Echo too long (timeout)")
            return

    duration = pulse_end - pulse_start
    distance = duration * 17150
    distance = round(distance, 2)

    print(f"{label} Distance: {distance} cm")

def test_radar(pin, label):
    status = GPIO.input(pin)
    print(f"{label} Radar Detected: {'Yes' if status else 'No'}")

def test_led(pin, label):
    print(f"Testing {label} LED...")
    GPIO.output(pin, True)
    time.sleep(0.5)
    GPIO.output(pin, False)
    print(f"{label} LED OK")

def test_camera():
    print("Testing Pi Camera...")
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("❌ Camera not detected")
        return
    ret, frame = cap.read()
    if ret:
        print("✅ Camera frame captured successfully")
        cv2.imwrite("test_frame.jpg", frame)
        print("Frame saved as test_frame.jpg")
    else:
        print("❌ Failed to capture frame")
    cap.release()

# === MAIN TEST SEQUENCE ===
try:
    print("Starting Component Test...\n")

    # Ultrasonic
    test_ultrasonic(TRIG_FRONT, ECHO_FRONT, "Front Ultrasonic")
    test_ultrasonic(TRIG_POTHOLE, ECHO_POTHOLE, "Pothole Ultrasonic")

    # Radar
    test_radar(RADAR_LEFT, "Left")
    test_radar(RADAR_RIGHT, "Right")

    # LEDs
    test_led(LED_LEFT, "Left")
    test_led(LED_RIGHT, "Right")
    test_led(LED_FRONT, "Front")

    # Camera
    test_camera()

except KeyboardInterrupt:
    print("Test interrupted")
finally:
    GPIO.cleanup()
    print("\nGPIO cleaned up. Test complete.")

