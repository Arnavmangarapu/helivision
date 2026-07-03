import RPi.GPIO as GPIO
import cv2
from time import sleep, time
import threading
from gtts import gTTS
import os
import queue

# GPIO setup
GPIO.setmode(GPIO.BCM)
GPIO.setwarnings(False)

# Pin assignments
LEFT_RADAR_PIN = 19
RIGHT_RADAR_PIN = 21
POTHOLE_TRIG = 17
POTHOLE_ECHO = 27
SPEEDBREAKER_TRIG = 23
SPEEDBREAKER_ECHO = 24

# Setup radar pins as input
GPIO.setup(LEFT_RADAR_PIN, GPIO.IN, pull_up_down=GPIO.PUD_DOWN)
GPIO.setup(RIGHT_RADAR_PIN, GPIO.IN, pull_up_down=GPIO.PUD_DOWN)

# Camera setup using OpenCV
camera = cv2.VideoCapture(0)
if not camera.isOpened():
    print("Error: Could not open camera")
    exit()

event_queue = queue.Queue()
ULTRASONIC_THRESHOLD = 0.3  # 30cm
RADAR_TIMEOUT = 2  # seconds

def text_to_speech(text):
    tts = gTTS(text=text, lang='en')
    tts.save("alert.mp3")
    os.system("mpg321 alert.mp3")

def capture_image(filename):
    ret, frame = camera.read()
    if ret:
        cv2.imwrite(filename, frame)

def radar_poll(pin, side_name):
    last_trigger = 0
    while True:
        if GPIO.input(pin):
            if time() - last_trigger > RADAR_TIMEOUT:
                event_queue.put(f"{side_name.capitalize()} vehicle detected")
                capture_image(f"{int(time())}_{side_name}_vehicle.jpg")
                last_trigger = time()
        sleep(0.1)

# Dummy ultrasonic polling (replace with your own code)
def ultrasonic_monitor(sensor_name):
    # Implement your own ultrasonic polling here
    # For now, just a placeholder
    while True:
        # Simulate detection for demo purposes
        sleep(5)
        event_queue.put(f"{sensor_name} detected")
        text_to_speech(f"{sensor_name} detected")
        capture_image(f"{int(time())}_{sensor_name}.jpg")

def process_events():
    while True:
        if not event_queue.empty():
            event = event_queue.get()
            print(f"ALERT: {event}")
        sleep(0.1)

# Thread setup
radar_left_thread = threading.Thread(target=radar_poll, args=(LEFT_RADAR_PIN, 'left'))
radar_right_thread = threading.Thread(target=radar_poll, args=(RIGHT_RADAR_PIN, 'right'))
pothole_thread = threading.Thread(target=ultrasonic_monitor, args=("Pothole",))
speedbreaker_thread = threading.Thread(target=ultrasonic_monitor, args=("Speedbreaker",))
event_thread = threading.Thread(target=process_events)

try:
    radar_left_thread.start()
    radar_right_thread.start()
    pothole_thread.start()
    speedbreaker_thread.start()
    event_thread.start()
    
    while True:
        sleep(1)
except KeyboardInterrupt:
    print("Cleaning up...")
    GPIO.cleanup()
    camera.release()
    cv2.destroyAllWindows()
