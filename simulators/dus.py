import time
import random
from threading import Event

def generate_distance_values():
    while True:
        distance = random.uniform(200, 300)
        if random.random() < 0.4:
            for _ in range(random.randint(3, 7)):
                distance = random.uniform(10, 150)
                yield round(distance, 2)
                time.sleep(0.1)

        yield round(distance, 2)

def run_dus_simulator(delay, callback, stop_event):
    for distance in generate_distance_values():
        if stop_event.is_set():
            break
        callback(distance)
        time.sleep(delay)

def dus_callback(distance):
    """
    Callback function to print the simulated distance from the DUS.
    """