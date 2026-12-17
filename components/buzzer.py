import threading
import time
from simulators.buzzer import run_buzzer_simulator
from playsound import playsound

class Buzzer:
    def __init__(self, code, simulated_callback=None):
        self.code = code
        self._is_on = False
        self._simulated_callback = simulated_callback
        self.alarm = False

    def _play_sound(self):
        try:
            while self._is_on:
                playsound("components/assets/alarm.mp3")
        except Exception as e:
            print(f"[{self.code}] Error playing sound: {e}")

    def turn_on(self):
        if not self._is_on:
            self._is_on = True
            if self.alarm:
                sound_thread = threading.Thread(target=self._play_sound, daemon=True)
                sound_thread.start()
            if self._simulated_callback:
                self._simulated_callback(True)
            self._report_state()

    def turn_off(self):
        if self._is_on:
            self._is_on = False
            if self._simulated_callback:
                self._simulated_callback(False)
            self._report_state()

    def buzz(self, duration_s):
        self.turn_on()
        time.sleep(duration_s)
        self.turn_off()

    def _report_state(self):
        t = time.localtime()

def _buzzer_simulator_action(state, buzzer_code):
    if state:
        print(f"Buzzer Simulator ({buzzer_code}): ON")
    else:
        print(f"Buzzer Simulator ({buzzer_code}): OFF")

def run_buzzer(settings, threads, stop_event):
    buzzer_code = settings.get('code', settings.get('name', 'UNKNOWN_BUZZER'))

    sim_callback = None
    if settings['simulated']:
        print(f"Starting Buzzer simulator placeholder for {buzzer_code}")
        sim_callback = lambda state: _buzzer_simulator_action(state, buzzer_code)

        buzzer_simulator_thread = threading.Thread(target=run_buzzer_simulator, args=(sim_callback, stop_event))
        buzzer_simulator_thread.start()
        threads.append(buzzer_simulator_thread)

    buzzer_component = Buzzer(code=buzzer_code, simulated_callback=sim_callback)

    # else:

    return buzzer_component