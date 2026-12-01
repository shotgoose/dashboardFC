# format, send, and log sensor data
import os, csv
from datetime import datetime
import time

# file name for log
date_time = datetime.now().strftime("%Y-%m-%d_%I-%M-%S-%p")
filename = "log_" + date_time + ".csv"

# file path to log
current_dir = os.path.dirname(os.path.abspath(__file__))
log_dir = os.path.join(current_dir, "logs")
os.makedirs(log_dir, exist_ok=True)
full_path = os.path.join(log_dir, filename)

# buffer
buffer = []
BUFFER_LIMIT = 50

# log timer
fetch_count = 0
LOG_EVERY = 6

# stable column order for CSV
COLUMNS = [
    "time", "rpm", "mph", "coolant_temp", "oil_pressure", "voltage",
    "fuel_level", "mpg", "odometer", "trip", "range", "runtime",
    "illumination", "left_turn_signal", "right_turn_signal", "hazards",
    "high_beam", "roof_down",
]

def need_header(path: str) -> bool:
    """Write header if file is missing or empty."""
    return (not os.path.exists(path)) or (os.path.getsize(path) == 0)

# export car data
def collect():
    global fetch_count
    fetch_count += 1
    step()
    car = {
        "rpm": rpm(), "mph": mph(), "coolant_temp": coolant_temp(), "oil_pressure": oil_pressure(),
        "voltage": voltage(), "fuel_level": fuel_level(), "mpg": mpg(),
        "odometer": odometer(), "trip": trip(), "range": fuel_range(), "runtime": runtime(),
        "illumination": illumination(), "left_turn_signal": left_turn_signal(),
        "right_turn_signal": right_turn_signal(), "hazards": hazards(), "high_beam": high_beam(),
        "roof_down": roof_down(),
    }

    if fetch_count % LOG_EVERY == 0:
        log(car)
        
    return {"type": "car_update", "car": car}

# log loop
def log(data):
    row = {
        "time": datetime.now().strftime("%I:%M:%S.%f %p"),
        "rpm": data["rpm"],
        "mph": data["mph"],
        "coolant_temp": data["coolant_temp"],
        "oil_pressure": data["oil_pressure"],
        "voltage": data["voltage"],
        "fuel_level": data["fuel_level"],
        "mpg": data["mpg"],
        "odometer": data["odometer"],
        "trip": data["trip"],
        "range": data["range"],
        "runtime": data["runtime"],
        "illumination": data["illumination"],
        "left_turn_signal": data["left_turn_signal"],
        "right_turn_signal": data["right_turn_signal"],
        "hazards": data["hazards"],
        "high_beam": data["high_beam"],
        "roof_down": data["roof_down"],
    }
    buffer.append(row)

    # write every 50 lines
    if len(buffer) >= BUFFER_LIMIT:
        write()

# write current buffer log to csv file
def write():
    if not buffer:
        return
    try:
        newfile = need_header(full_path)
        with open(full_path, "a", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=COLUMNS)
            if newfile:
                writer.writeheader()
            writer.writerows(buffer)
            f.flush()
            os.fsync(f.fileno())
        buffer.clear()
    except Exception as e:
        print(f"[log write error] {e}")

# sensor data fetch functions

TRANS_REVOLUTIONS_PER_MILE = 1025
MINUTES_PER_HOUR = 60
TRANS_RPM_TO_MPH = MINUTES_PER_HOUR / TRANS_REVOLUTIONS_PER_MILE

# drive simulation for ui test
IDLE_RPM = 900
REDLINE = 7000
SHIFT_RPM = 6500
SHIFT_TIME = 0.6
START_IDLE_TIME = 0.5
GEAR_RATIOS = [14.76, 8.54, 5.89, 4.24, 3.415]
GEAR_ACCEL = [8.5, 7.4, 6.7, 5.6, 3.8]

sim = {
    "last": None,
    "gear": 0,
    "mph": 0.0,
    "rpm": IDLE_RPM,
    "shift_left": 0.0,
    "idle_left": START_IDLE_TIME,
    "odometer": 147994.8,
    "trip": 54.0,
    "shift_start_rpm": IDLE_RPM,
}

def engine_rpm():
    trans_rpm = sim["mph"] / TRANS_RPM_TO_MPH
    return max(IDLE_RPM, min(REDLINE, trans_rpm * GEAR_RATIOS[sim["gear"]]))

def step():
    """Advance the drive simulation by the real time since the last call."""
    now = time.monotonic()
    if sim["last"] is None:
        sim["last"] = now
    dt = min(now - sim["last"], 0.25)
    sim["last"] = now

    g = sim["gear"]
    top_gear = len(GEAR_RATIOS) - 1

    if sim["idle_left"] > 0:                  # sitting at idle
        sim["idle_left"] -= dt
        sim["rpm"] = engine_rpm()
    elif sim["shift_left"] > 0:               # clutch in: rpm eases to the new gear's rpm
        sim["shift_left"] = max(0.0, sim["shift_left"] - dt)
        sim["mph"] = max(0.0, sim["mph"] - 1.5 * dt)
        p = 1 - sim["shift_left"] / SHIFT_TIME
        ease = 1 - (1 - p) ** 2               # fast at first, settling at the end
        target = engine_rpm()
        start = sim["shift_start_rpm"]
        sim["rpm"] = start + (target - start) * ease
    else:                                     # full throttle
        sim["mph"] += GEAR_ACCEL[g] * dt
        sim["rpm"] = engine_rpm()

    # shift (or restart the run after the top of 5th)
    limit = SHIFT_RPM if g < top_gear else REDLINE
    if sim["rpm"] >= limit and sim["shift_left"] <= 0 and sim["idle_left"] <= 0:
        if g < top_gear:
            sim["gear"] += 1
            sim["shift_left"] = SHIFT_TIME
            sim["shift_start_rpm"] = sim["rpm"]
        else:
            sim["gear"] = 0
            sim["mph"] = 0.0
            sim["idle_left"] = 1.0
            sim["rpm"] = engine_rpm()

    # distance covered this step
    miles = sim["mph"] * dt / 3600
    sim["odometer"] += miles
    sim["trip"] += miles
    
def rpm():
    return int(sim["rpm"])

def mph():
    return round(sim["mph"], 1)

def mpg():
    return round(22 - 1.6 * (sim["rpm"] / 1000), 1)

def odometer():
    return round(sim["odometer"], 2)

def trip():
    return round(sim["trip"], 2)

def coolant_temp():
    return 86

def oil_pressure():
    return 32

def voltage():
    return 13.8

def fuel_level():
    return 45

def fuel_range():
    return 102

def runtime():
    return 200

def illumination():
    return True

def left_turn_signal():
    return True

def right_turn_signal():
    return False

def hazards():
    return False

def high_beam():
    return True

def roof_down():
    return False