"""Raspberry Pi 1: sends DHT11 readings to the server every 10 seconds."""
import time

import adafruit_dht
import board
import requests

import config

sensor = adafruit_dht.DHT11(board.D17)

while True:
    try:
        temperature, humidity = sensor.temperature, sensor.humidity
        if temperature is None or humidity is None:
            raise RuntimeError("no reading from sensor")
        response = requests.post(
            f"{config.SERVER_URL}/th_data",
            json={"temperature": temperature, "humidity": humidity},
            timeout=5,
        )
        response.raise_for_status()
        print(f"Sent {temperature} °C, {humidity} %")
        time.sleep(10)
    except (RuntimeError, requests.RequestException) as error:
        # The DHT11 often misses a read; just try again
        print(f"Retrying: {error}")
        time.sleep(2)
