import RPi.GPIO as GPIO
import time
import Adafruit_DHT
import random
import json
import threading
import os

with open("config.json", "r") as f:
    config = json.load(f)

# GPIO pinovi
PINS = {
    "DS1": 17,  # Door Sensor (Button)
    "DUS1_TRIG": 5,  # Door Ultrasonic Sensor (TRIG)
    "DUS1_ECHO": 6,  # Door Ultrasonic Sensor (ECHO)
    "DPIR1": 23,  # Door Motion Sensor
    "DMS": 24,  # Door Membrane Switch
    "RPIR1": 25,  # Room PIR 1
    "RPIR2": 26,  # Room PIR 2
    "DHT11_1": 27,  # DHT11 Sensor 1 (Temperature and Humidity)
    "DHT11_2": 22,  # DHT11 Sensor 2 (Temperature and Humidity)
    "DL": 21,  # Door Light
    "DB": 18  # Door Buzzer
}

# Setup
GPIO.setmode(GPIO.BCM)
GPIO.setup(PINS["DS1"], GPIO.IN, pull_up_down=GPIO.PUD_UP)
GPIO.setup(PINS["DPIR1"], GPIO.IN)
GPIO.setup(PINS["RPIR1"], GPIO.IN)
GPIO.setup(PINS["RPIR2"], GPIO.IN)
GPIO.setup(PINS["DMS"], GPIO.IN, pull_up_down=GPIO.PUD_UP)
GPIO.setup(PINS["DL"], GPIO.OUT)
GPIO.setup(PINS["DB"], GPIO.OUT)

# Simulirane vrednosti za senzore
simulated_states = {
    "DS1": False,
    "DPIR1": False,
    "DMS": False,
    "RPIR1": False,
    "RPIR2": False,
    "DHT11_1": {"temp": 22.0, "humidity": 50.0},
    "DHT11_2": {"temp": 22.0, "humidity": 50.0},
    "DUS1": {"distance": 50.0},
    "DL": False,
    "DB": False
}

def simulate_sensor_values():
    while True:
        if config["simulate_devices"]["DS1"]:
            simulated_states["DS1"] = random.choice([False, True])  # Door sensor state
            print("[DS1] Vrata su otvorena: ",simulated_states["DS1"])
        if config["simulate_devices"]["DPIR1"]:
            simulated_states["DPIR1"] = random.choice([False, True])  # Motion sensor state
            print("[DPIR1] Pokret je detektovan: ",simulated_states["DPIR1"])
        if config["simulate_devices"]["RPIR1"]:
            simulated_states["RPIR1"] = random.choice([False, True])  # PIR sensor 1 state
            print("[RPIR1] Pokret je detektovan: ",simulated_states["RPIR1"])
        if config["simulate_devices"]["RPIR2"]:
            simulated_states["RPIR2"] = random.choice([False, True])  # PIR sensor 2 state
            print("[RPIR2] Pokret je detektovan: ",simulated_states["RPIR2"])
        if config["simulate_devices"]["DHT11_1"]:
            simulated_states["DHT11_1"]["temp"] = round(random.uniform(18.0, 30.0), 1)
            simulated_states["DHT11_1"]["humidity"] = round(random.uniform(40.0, 60.0), 1)
        if config["simulate_devices"]["DHT11_2"]:
            simulated_states["DHT11_2"]["temp"] = round(random.uniform(18.0, 30.0), 1)
            simulated_states["DHT11_2"]["humidity"] = round(random.uniform(40.0, 60.0), 1)
        if config["simulate_devices"]["DUS1"]:
            simulated_states["DUS1"]["distance"] = round(random.uniform(10.0, 100.0), 1)

        time.sleep(2)

# Funkcija za stvarne uređaje (GPIO)
def read_dht11(sensor_pin):
    humidity, temperature = Adafruit_DHT.read(Adafruit_DHT.DHT11, sensor_pin)
    if humidity is not None and temperature is not None:
        print(f"Temperatura: {temperature:.1f}°C, Vlažnost: {humidity:.1f}%")
    else:
        print("Ne mogu da pročitam podatke sa DHT11 senzora")

def get_distance():
    GPIO.output(PINS["DUS1_TRIG"], False)
    time.sleep(0.2)
    GPIO.output(PINS["DUS1_TRIG"], True)
    time.sleep(0.00001)
    GPIO.output(PINS["DUS1_TRIG"], False)
    pulse_start_time = time.time()
    pulse_end_time = time.time()

    max_iter = 100

    iter = 0
    while GPIO.input(PINS["DUS1_ECHO"]) == 0:
        if iter > max_iter:
            return None
        pulse_start_time = time.time()
        iter += 1

    iter = 0
    while GPIO.input(PINS["DUS1_ECHO"]) == 1:
        if iter > max_iter:
            return None
        pulse_end_time = time.time()
        iter += 1

    pulse_duration = pulse_end_time - pulse_start_time
    distance = (pulse_duration * 34300)/2
    print(distance)

def toggle_led():
    current_state = GPIO.input(PINS["DL"])
    if current_state == GPIO.HIGH:
        GPIO.output(PINS["DL"], GPIO.LOW)
        print("LED je isključena.")
    else:
        GPIO.output(PINS["DL"], GPIO.HIGH)
        print("LED je uključena.")

def toggle_buzzer():
    current_state = GPIO.input(PINS["DB"])
    if current_state == GPIO.HIGH:
        GPIO.output(PINS["DB"], GPIO.LOW)
        print("Buzzer je isključen.")
    else:
        GPIO.output(PINS["DB"], GPIO.HIGH)
        print("Buzzer je uključen.")

# Event detektori za stvarne uređaje
def setup_event_detection():
    GPIO.add_event_detect(PINS["DS1"], GPIO.BOTH, callback=ds1_callback, bouncetime=300)
    GPIO.add_event_detect(PINS["DPIR1"], GPIO.RISING, callback=motion_detected, bouncetime=300)
    GPIO.add_event_detect(PINS["RPIR1"], GPIO.RISING, callback=motion_detected, bouncetime=300)
    GPIO.add_event_detect(PINS["RPIR2"], GPIO.RISING, callback=motion_detected, bouncetime=300)
    GPIO.add_event_detect(PINS["DMS"], GPIO.BOTH, callback=dms_callback, bouncetime=300)
    #print("Event detection setup simulated")

# Callback funkcije
def ds1_callback(channel):
    state = GPIO.input(channel)
    if state == GPIO.LOW:
        print("DS1: Vrata su otvorena")
    else:
        print("DS1: Vrata su zatvorena")

def motion_detected(channel):
    if channel == PINS["DPIR1"]:
        print("DPIR1: Pokret detektovan")
    elif channel == PINS["RPIR1"]:
        print("RPIR1: Pokret detektovan")
    elif channel == PINS["RPIR2"]:
        print("RPIR2: Pokret detektovan")

def dms_callback(channel):
    state = GPIO.input(channel)
    if state == GPIO.LOW:
        print("DMS: Taster pritisnut")
    else:
        print("DMS: Taster nije pritisnut")

sensor_lock = threading.Lock()
def menu():
    try:
        while True:
            print("\033c", end="")

            print("\n=== Kontrolna aplikacija ===")
            print("1. Ispis svih DHT senzora")
            print("2. Door Ultrasonic Sensor")
            print("3. Uključi/Isključi Door Light")
            print("4. Uključi/Isključi Door Buzzer")
            choice = input("Izaberite opciju: ")

            if choice == "1":
                print("=== Status svih DHT senzora ===")
                with sensor_lock:
                    if config["simulate_devices"]["DHT11_1"]:
                        print(f"DHT11 Sensor 1: Temperatura: {simulated_states['DHT11_1']['temp']}°C, Vlažnost: {simulated_states['DHT11_1']['humidity']}%")
                    if config["simulate_devices"]["DHT11_2"]:
                        print(f"DHT11 Sensor 2: Temperatura: {simulated_states['DHT11_2']['temp']}°C, Vlažnost: {simulated_states['DHT11_2']['humidity']}%")
            elif choice == "2":
                print("Distanca od senzora:")
                with sensor_lock:
                    if config["simulate_devices"]["DUS1"]:
                        print(f"Distanca: {simulated_states['DUS1']['distance']} cm")
            elif choice == "3":
                with sensor_lock:
                    if config["simulate_devices"]["DL"]:
                        simulated_states["DL"] = not simulated_states["DL"]
                    print(f"LED {'ON' if simulated_states['DL'] else 'OFF'}")
            elif choice == "4":
                with sensor_lock:
                    if config["simulate_devices"]["DB"]:
                        simulated_states["DB"] = not simulated_states["DB"]
                    print(f"Buzzer {'ON' if simulated_states['DB'] else 'OFF'}")
            else:
                print("Nepoznata opcija. Pokušajte ponovo.")
            time.sleep(2)

    except KeyboardInterrupt:
        print("\nProgram prekinut od strane korisnika.")

def main():
    simulate_thread = threading.Thread(target=simulate_sensor_values)
    menu_thread = threading.Thread(target=menu)

    simulate_thread.daemon = True
    simulate_thread.start()
    menu_thread.start()

    menu_thread.join()

if __name__ == "__main__":
    main()
