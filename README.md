# HeliVision

An embedded assistive navigation system built using a Raspberry Pi, computer vision, and multimodal feedback to enhance situational awareness for visually impaired users.

<p align="center">
    <img src="images/prototype_render.jpg" width="420" alt="HeliVision concept render">
</p>

The project explored multiple sensing modalities, including computer vision, ultrasonic sensors, and radar sensors. During development, several sensor-fusion prototypes were implemented and evaluated. Due to hardware integration challenges and stability considerations, the final working prototype focuses on a vision-based pipeline using the Raspberry Pi Camera, TensorFlow Lite object detection, LED indicators, OLED visualization, and voice alerts. Motor feedback is demonstrated separately in `motor.py` and the experimental sensor script `ultra_test.py`.

> **Project Background**
>
> This project was developed during my first year of B.Tech as an exploration of embedded systems, Raspberry Pi, computer vision, and assistive technology. The concepts explored in this project later formed the basis of a published patent application. The repository has been cleaned and documented for public release while preserving the original implementation and design decisions.

---

# Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Hardware Components](#hardware-components)
- [Software Stack](#software-stack)
- [System Architecture](#system-architecture)
- [Repository Structure](#repository-structure)
- [How It Works](#how-it-works)
- [Installation](#installation)
- [Running the Project](#running-the-project)
- [Startup Automation](#startup-automation)
- [GPIO Connections](#gpio-connections)
- [Runtime Modules](#runtime-modules)
- [Limitations](#limitations)
- [Future Improvements](#future-improvements)
- [License](#license)
- [Acknowledgements](#acknowledgements)

---

# Overview

Navigating busy roads presents numerous challenges for visually impaired individuals. Traditional white canes are highly effective for detecting immediate obstacles on the ground but provide limited awareness of approaching vehicles and hazards beyond physical contact.

HeliVision was developed as an assistive navigation prototype to improve environmental awareness using embedded computer vision.

The system performs all inference locally on the Raspberry Pi using TensorFlow Lite, allowing it to operate without Internet connectivity. It interprets the user's surroundings and delivers immediate directional cues through voice alerts and LEDs, while an OLED display assists developers and caretakers with diagnostics.

---

### Helmet Layout

<p align="center">
    <img src="images/helmet_layout.png" width="700" alt="Helmet Layout">
</p>

The figure illustrates the placement of the Raspberry Pi, camera module, OLED display, visor, and their orientation relative to the user's field of view.

---

# Features

- Offline TensorFlow Lite inference
- Real-time object detection using the Raspberry Pi Camera
- Voice alerts using **espeak**
- Separate motor and sensor experiments for haptic feedback
- OLED visualization of detected objects
- LED status indication
- Automatic image cleanup service for storage management
- Experimental ultrasonic and radar sensor modules preserved for reference

---

# Hardware Components

| Component | Purpose | Status |
|------------|---------|--------|
| Raspberry Pi | Main processing unit | Final |
| Raspberry Pi Camera | Image acquisition | Final |
| Haptic Motors | Physical vibration feedback | Separate test scripts |
| OLED Display (I2C) | Development and diagnostic visualization | Final |
| LEDs | Status and directional indication | Final |
| Speaker / Earphones | Voice alerts via `espeak` | Final |
| Ultrasonic Sensors | Ground obstacle detection | Experimental |
| Radar Sensors | Side obstacle detection | Experimental |

---

# Software Stack

### Languages

- Python
- Bash

### Libraries

- OpenCV
- TensorFlow Lite
- Picamera2
- NumPy
- Pillow
- RPi.GPIO
- espeak
- Adafruit SSD1306

### Platform

- Raspberry Pi OS

---

# System Architecture

The system separates frame acquisition from object detection, allowing each service to run independently.

```text
                    Raspberry Pi Camera
                            │
                            ▼
                    camera_service.py
                            │
              shared_frame.jpg (latest frame)
                            │
                            ▼
                vehicle_detection.py
                            │
        ┌───────────────────┼───────────────────┐
        │                   │                   │
      LEDs              OLED Display      Voice Alerts
                            │
                            ▼
                     Image Logging
                            │
                            ▼
                  cleanup_service.py
```

---

### User View

<p align="center">
    <img src="images/visor_layout.png" width="700" alt="Visor Layout">
</p>

The visor is divided into four directional regions using LEDs, while the OLED display provides a simplified visualization of detected objects for debugging and demonstration purposes.

---

# Repository Structure

```text
helivision/
│
├── README.md
├── LICENSE
├── requirements.txt
├── .gitignore
│
├── camera_service.py
├── vehicle_detection.py
├── cleanup_service.py
├── display.py
├── motor.py
├── ultra_test.py
│
├── camera.sh
├── detect.sh
│
├── detect.tflite
├── labelmap.txt
│
├── images/
│   ├── prototype_render.jpg
│   ├── helmet_layout.png
│   ├── visor_layout.png
│   └── connections.png
│
└── archive/
```

The `archive/` directory contains earlier iterations, experimental sensor integrations, and prototype implementations preserved for reference.

---

# How It Works

The system follows an asynchronous processing pipeline.

1. **Frame Capture** 
   The camera service continuously captures frames and updates `shared_frame.jpg`.

2. **Inference** 
   The detection service reads the latest frame and performs TensorFlow Lite inference.

3. **Classification** 
   Supported object classes such as vehicles and traffic signals are identified.

4. **Position Estimation** 
   The horizontal position of each bounding box determines which of four LED regions contains the detection.

5. **Feedback Generation**

   - Voice alerts using `espeak`
   - LED status indication
   - OLED visualization

6. **Logging & Cleanup**

   Processed frames are saved for debugging while the cleanup daemon periodically removes older images to prevent the SD card from filling.

---

# Installation

Clone the repository.

```bash
git clone https://github.com/Arnavmangarapu/helivision.git
cd helivision
```

Create and activate a virtual environment.

```bash
python3 -m venv venv
source venv/bin/activate
```

Install the dependencies.

```bash
pip install -r requirements.txt
```

Create the output directory.

```bash
mkdir output
```

Place the TensorFlow Lite model files in the project root.

```text
detect.tflite
labelmap.txt
```

Connect the required hardware before running the application.

---

# Running the Project

Start the camera and cleanup services.

```bash
./camera.sh
```

In another terminal, start the detection service.

```bash
./detect.sh
```

To test the experimental sensor modules independently,

```bash
source venv/bin/activate
python3 ultra_test.py
```

---

# Startup Automation

The repository includes two helper shell scripts for automatic startup on Raspberry Pi OS.

### `camera.sh`

- Starts the camera service
- Launches the cleanup daemon in the background

### `detect.sh`

- Starts the TensorFlow Lite object detection pipeline

These scripts can be configured through:

- LXDE Autostart
- `systemd` services

depending on the deployment preference.

---

## GPIO Connections

The following diagram illustrates the hardware wiring used during development.

<p align="center">
    <img src="images/connections.png" width="700" alt="GPIO Connections">
</p>

> **Note**
>
> GPIO assignments depend on the Raspberry Pi model and custom hardware configuration used during development. Verify the source code before wiring any components.

| Component | Default GPIO (BCM) | Purpose |
|------------|-------------------|---------|
| LED Array | 5, 6, 13, 26 | Status indication |
| OLED Display | SDA / SCL | I2C display |
| Haptic Motor | 18 | Vibration feedback |
| Radar Sensors | 19, 21 | Experimental side detection |
| Ultrasonic Sensor | TRIG: 23, ECHO: 24 | Experimental distance sensing |

---

# Runtime Modules

### `camera_service.py`

Captures frames from the Raspberry Pi Camera and continuously updates the shared frame.

### `vehicle_detection.py`

The primary inference engine responsible for:

- TensorFlow Lite inference
- Bounding box parsing
- OLED rendering
- LED control
- Voice alerts
- Image logging

### `cleanup_service.py`

Monitors the `output/` directory and automatically removes older images to limit storage usage.

### `ultra_test.py`

Experimental multithreaded implementation for ultrasonic and radar sensor evaluation.

---

# Limitations

As an early-stage engineering prototype, the project has several limitations.

- Detection performance depends on lighting conditions.
- TensorFlow Lite inference speed is limited by Raspberry Pi hardware.
- Object position estimation is based on 2D bounding boxes and is only an approximation of real-world spatial positioning.
- GPIO assignments are hardware-specific.
- The project has not been validated for real-world assistive deployment.

---

# Future Improvements

Potential future enhancements include:

- Custom-trained TensorFlow Lite model
- Improved sensor fusion
- Object tracking across frames
- Battery optimization
- Bluetooth companion application
- GPS-assisted navigation
- Weather-resistant enclosure
- Improved OLED interface
- Edge TPU support

---

# License

This project is licensed under the MIT License.

See the `LICENSE` file for additional information.

---

# Acknowledgements

Parts of the TensorFlow Lite object detection pipeline were adapted from publicly available TensorFlow Lite Raspberry Pi examples and the broader open-source community.

Special thanks to the maintainers of:

- OpenCV
- TensorFlow Lite
- Picamera2
- Adafruit CircuitPython
- RPi.GPIO

whose libraries made this project possible.

## Intellectual Property

This project formed the basis of the Indian patent application **HELIVISION** (Application No. 202541100066).

Patent Status:
- Filed: 16 October 2025
- Published: 28 November 2025
- Publication lists Mangarapu Sree Arnav among the co-inventors.

The repository contains the prototype implementation developed during the project and is shared for educational and research purposes.
