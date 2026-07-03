import RPi.GPIO as GPIO
import time
import subprocess

# GPIO Mode
GPIO.setmode(GPIO.BCM)

# Ultrasonic sensor pins
TRIG1 = 23   # Pothole
ECHO1 = 24

TRIG2 = 17   # Speed breaker
ECHO2 = 27

# Radar sensor pins (digital input)
RADAR_LEFT = 19
RADAR_RIGHT = 21

# Setup GPIO
GPIO.setup(TRIG1, GPIO.OUT)
GPIO.setup(ECHO1, GPIO.IN)
GPIO.setup(TRIG2, GPIO.OUT)
GPIO.setup(ECHO2, GPIO.IN)
GPIO.setup(RADAR_LEFT, GPIO.IN)
GPIO.setup(RADAR_RIGHT, GPIO.IN)

# Distance measurement function
def get_distance(trig, echo):
    GPIO.output(trig, False)
    time.sleep(0.002)
    GPIO.output(trig, True)
    time.sleep(0.00001)
    GPIO.output(trig, False)

    start, stop = time.time(), time.time()
    timeout = start + 0.05

    while GPIO.input(echo) == 0 and time.time() < timeout:
        start = time.time()
    while GPIO.input(echo) == 1 and time.time() < timeout:
        stop = time.time()

    elapsed = stop - start
    distance = (elapsed * 34300) / 2  # in cm
    return distance

# Speak function with cooldown
last_spoken = {}
cooldown = 1.5  # seconds

def speak(msg, key):
    now = time.time()
    if key not in last_spoken or now - last_spoken[key] > cooldown:
        subprocess.Popen(['espeak', msg])
        last_spoken[key] = now

print("Sensor test started...")

try:
    while True:
        # Ultrasonic: Pothole
        d1 = get_distance(TRIG1, ECHO1)
        if 2 < d1 < 300 and d1 < 60:
            print(f"Pothole detected at {int(d1)} cm")
            speak("Pothole detected", "pothole")

        # Ultrasonic: Speedbreaker
        d2 = get_distance(TRIG2, ECHO2)
        if 2 < d2 < 300 and d2 < 60:
            print(f"Speedbreaker detected at {int(d2)} cm")
            speak("Speed breaker ahead", "speedbreaker")

        # Radar Left
        if GPIO.input(RADAR_LEFT):
            print("Obstacle on the left")
            speak("Obstacle at left", "left")

        # Radar Right
        if GPIO.input(RADAR_RIGHT):
            print("Obstacle on the right")
            speak("Obstacle at right", "right")

        time.sleep(0.1)

except KeyboardInterrupt:
    print("Exiting...")

finally:
    GPIO.cleanup()
