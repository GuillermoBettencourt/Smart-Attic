"""Raspberry Pi 2: takes a photo with the phone when the motion sensor fires."""
import time

import cv2
import requests
from gpiozero import MotionSensor

import config


def take_photo():
    """Turn the phone's flash on, grab one frame, and return it as JPEG bytes."""
    requests.get(f"{config.CAMERA_URL}/enabletorch", timeout=5)
    try:
        time.sleep(0.5)
        camera = cv2.VideoCapture(f"{config.CAMERA_URL}/video")
        try:
            ok, frame = camera.read()
        finally:
            camera.release()
    finally:
        requests.get(f"{config.CAMERA_URL}/disabletorch", timeout=5)
    if not ok:
        raise RuntimeError("image capture failed")
    return cv2.imencode(".jpg", frame)[1].tobytes()


def report_motion():
    status = requests.get(f"{config.SERVER_URL}/get_security_status", timeout=5)
    if not status.json()["isEnabled"]:
        return
    response = requests.post(
        f"{config.SERVER_URL}/intruder_detected",
        files={"image": ("capture.jpg", take_photo(), "image/jpeg")},
        timeout=15,
    )
    print(response.json())


sensor = MotionSensor(12)

while True:
    sensor.wait_for_motion()
    print("Motion detected")
    try:
        report_motion()
    except (RuntimeError, requests.RequestException) as error:
        print(f"Could not report motion: {error}")
    sensor.wait_for_no_motion()
