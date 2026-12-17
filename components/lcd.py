import threading
import time

class LCD_Simulator:
    def __init__(self, name):
        self.name = name
        self.message = ""
        self.lock = threading.Lock()
    
    def set_message(self, message):
        with self.lock:
            self.message = message
    
    def display_loop(self, stop_event):
        last_message = ""
        while not stop_event.is_set():
            with self.lock:
                current_message = self.message
            
            if current_message != last_message:
                #print(f"[{self.name}] LCD Display:\n{current_message}")
                last_message = current_message
            
            time.sleep(1)
        print(f"LCD simulator {self.name} display loop terminated.")

    def display_message(self):
        print("------ Garage LCD ------")
        print(self.message)
        print("------------------------")
        input()
        return

def run_lcd(settings, threads, stop_event):
    lcd_code = settings.get('code', settings.get('name', 'UNKNOWN_LCD'))
    lcd_instance = LCD_Simulator(lcd_code)

    display_thread = threading.Thread(target=lcd_instance.display_loop, args=(stop_event,), daemon=True)
    display_thread.start()
    threads.append(display_thread)

    return lcd_instance