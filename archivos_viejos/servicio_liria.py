import time
from motor_autonomo_apk import latido_autonomo

if __name__ == "__main__":
    while True:
        try: latido_autonomo()
        except Exception: pass
        time.sleep(300)
