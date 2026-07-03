"""
Ultrasonic and Radar Sensor Service

Manages background threads for monitoring ultrasonic distance (speed breakers)
and left/right radar detection, triggering haptic feedback upon detection.
"""
import os
import threading
import time

import RPi.GPIO as GPIO

# GPIO pin assignments
TRIG = 23
ECHO = 24
HAPTIC = 18

RADAR_LEFT = 21
RADAR_RIGHT = 19

# Alert debounce tracking for radar
last_left_alert = 0
last_right_alert = 0
radar_active_duration = 1  # seconds to buzz
radar_cooldown = 3         # cooldown before next alert

GPIO.setmode(GPIO.BCM)
GPIO.setup(TRIG, GPIO.OUT)
GPIO.setup(ECHO, GPIO.IN)
GPIO.setup(HAPTIC, GPIO.OUT)
GPIO.setup(RADAR_LEFT, GPIO.IN)
GPIO.setup(RADAR_RIGHT, GPIO.IN)

GPIO.output(TRIG, False)
GPIO.output(HAPTIC, False)


def distance_cm():
    """
    Triggers the HC-SR04 ultrasonic sensor and calculates the distance.
    
    :return: Distance in centimeters.
    """
    GPIO.output(TRIG, True)
    time.sleep(0.00001)
    GPIO.output(TRIG, False)

    start = time.time()
    while GPIO.input(ECHO) == 0:
        start = time.time()
    while GPIO.input(ECHO) == 1:
        stop = time.time()

    elapsed = stop - start
    distance = (elapsed * 34300) / 2  # cm
    return distance


def haptic_buzz(duration=0.5):
    """
    Activates the haptic motor for a specified duration.
    
    :param duration: Time in seconds to buzz.
    """
    GPIO.output(HAPTIC, True)
    time.sleep(duration)
    GPIO.output(HAPTIC, False)


def check_speed_breaker_loop():
    """
    Monitors distance continuously to detect speed breakers based on 
    hypotenuse calculations from the sensor's mounting height.
    """
    vertical_height = 50  # cm (sensor mounted at 50 cm height)
    horizontal_distance = 250  # cm (2.5 m)

    # Calculate required hypotenuse
    required_hypotenuse = (vertical_height**2 + horizontal_distance**2)**0.5

    while True:
        dist = distance_cm()
        if dist < required_hypotenuse * 0.95:  # small margin of detection
            print("Speedbreaker Detected!")
            haptic_buzz()
            time.sleep(1)
        time.sleep(0.2)


def check_radar_loop():
    """
    Monitors left and right radar sensors with debouncing and vibration 
    suppression to prevent overwhelming the user with continuous alerts.
    """
    global last_left_alert, last_right_alert

    vibration_history = []
    suppressed = False
    suppression_start_time = None
    clear_start_time = None

    while True:
        now = time.time()
        left_detected = GPIO.input(RADAR_LEFT) == 1
        right_detected = GPIO.input(RADAR_RIGHT) == 1

        if suppressed:
            if not left_detected and not right_detected:
                if clear_start_time is None:
                    clear_start_time = now
                elif now - clear_start_time >= 3:
                    print("Radar: No detection for 3s — waiting 2s before normal mode")
                    time.sleep(2)
                    suppressed = False
                    suppression_start_time = None
                    clear_start_time = None
                    vibration_history.clear()
            else:
                clear_start_time = None
            time.sleep(0.1)
            continue

        triggered = False

        if left_detected and (now - last_left_alert) > radar_cooldown:
            print("Radar Left: Vehicle detected — Vibrating")
            GPIO.output(HAPTIC, True)
            time.sleep(radar_active_duration)
            GPIO.output(HAPTIC, False)
            last_left_alert = time.time()
            triggered = True

        if right_detected and (now - last_right_alert) > radar_cooldown:
            print("Radar Right: Vehicle detected — Vibrating")
            GPIO.output(HAPTIC, True)
            time.sleep(radar_active_duration)
            GPIO.output(HAPTIC, False)
            last_right_alert = time.time()
            triggered = True

        if triggered:
            vibration_history.append(now)

        # Keep vibration history within last 5 seconds
        vibration_history = [t for t in vibration_history if now - t <= 5]

        if sum(1 for t in vibration_history if now - t <= 5) >= 5:
            print("Radar: Too frequent vibration — suppressing")
            suppressed = True
            suppression_start_time = now
            clear_start_time = None

        time.sleep(0.1)


if __name__ == "__main__":
    # Start threads
    try:
        threading.Thread(target=check_speed_breaker_loop, daemon=True).start()
        threading.Thread(target=check_radar_loop, daemon=True).start()

        while True:
            time.sleep(1)  # main thread idle

    except KeyboardInterrupt:
        print("Exiting...")
        GPIO.cleanup()
