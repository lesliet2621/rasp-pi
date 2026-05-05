import time
import requests
import RPi.GPIO as GPIO

# ----------------------------
# SETTINGS (CHANGE THESE)
# ----------------------------
API_KEY = "600ea7bc-0017-4765-8d81-3b37fa55388e"
STOP_ID = "101547"

# BusTime API URL (easy JSON)
API_URL = f"https://bustime.mta.info/api/siri/stop-monitoring.json?key={API_KEY}&MonitoringRef={STOP_ID}"

# ----------------------------
# LED PINS
# ----------------------------
GREEN = 17   # Bus arriving < 5 min
YELLOW = 27  # Bus coming later
RED = 22     # No buses
BUTTON = 5   # Press to refresh arrivals

# ----------------------------
# GPIO SETUP
# ----------------------------
GPIO.setmode(GPIO.BCM)

GPIO.setup(GREEN, GPIO.OUT)
GPIO.setup(YELLOW, GPIO.OUT)
GPIO.setup(RED, GPIO.OUT)

GPIO.setup(BUTTON, GPIO.IN, pull_up_down=GPIO.PUD_UP)  # Button uses pull-up resistor


def show_led(pin):
    """Turn on only the LED for this condition."""
    GPIO.output(GREEN, False)
    GPIO.output(YELLOW, False)
    GPIO.output(RED, False)
    GPIO.output(pin, True)


# ----------------------------
# FETCH NEXT BUS ARRIVAL
# ----------------------------
def get_next_bus_minutes():
    """Return minutes until next bus or None if no buses."""
    try:
        data = requests.get(API_URL).json()

        visits = data["Siri"]["ServiceDelivery"]["StopMonitoringDelivery"][0]["MonitoredStopVisit"]

        if len(visits) == 0:
            return None

        # First upcoming bus
        bus = visits[0]["MonitoredVehicleJourney"]["MonitoredCall"]

        expected_time = bus.get("ExpectedArrivalTime")

        if expected_time is None:
            return None

        # Convert arrival time
        arrival = time.strptime(expected_time, "%Y-%m-%dT%H:%M:%S.%fZ")
        arrival_unix = time.mktime(arrival)

        now = time.time()
        minutes = (arrival_unix - now) / 60

        return minutes

    except:
        return None


# ----------------------------
# MAIN LOOP
# ----------------------------
print("MTA Bus Tracker Ready! Press the button to check arrivals.")

try:
    while True:

        # Button pressed (goes LOW)
        if GPIO.input(BUTTON) == GPIO.LOW:
            print("Button pressed → Checking bus arrivals...")
            
            minutes = get_next_bus_minutes()

            if minutes is None:
                print("No buses found → Red LED")
                show_led(RED)

            else:
                print(f"Next bus in {minutes:.1f} minutes")

                if minutes < 5:
                    show_led(GREEN)
                else:
                    show_led(YELLOW)

            time.sleep(1)  # Debounce delay

        time.sleep(0.1)  # Idle loop

except KeyboardInterrupt:
    print("Stopping program...")
    GPIO.cleanup()