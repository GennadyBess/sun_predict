import paho.mqtt.client as mqtt
import RPi.GPIO as GPIO
import sys


MQTT_HOST = "192.168.1.8"
MQTT_PORT = 1883
MQTT_TOPIC = "sky/state"

# Пины мотора
MOTOR_PIN_A = 12
MOTOR_PIN_B = 13
MOTOR_ENABLE = 6


def gpio_init():
    GPIO.setmode(GPIO.BCM)
    GPIO.setwarnings(False)

    pins = [MOTOR_PIN_A, MOTOR_PIN_B, MOTOR_ENABLE]

    for pin in pins:
        GPIO.setup(pin, GPIO.OUT)

    GPIO.output(MOTOR_ENABLE, GPIO.HIGH)

    motor_stop()


def motor_start():
    """Запуск вращения двигателя."""
    GPIO.output(MOTOR_PIN_A, GPIO.HIGH)
    GPIO.output(MOTOR_PIN_B, GPIO.LOW)


def motor_stop():
    """Полная остановка двигателя."""
    GPIO.output(MOTOR_PIN_A, GPIO.LOW)
    GPIO.output(MOTOR_PIN_B, GPIO.LOW)


def handle_connect(client, userdata, flags, reason_code):
    if reason_code == 0:
        print(f"[SYSTEM] Connected to MQTT broker ({MQTT_HOST}:{MQTT_PORT})")

        client.subscribe(MQTT_TOPIC)

        print(f"[SYSTEM] Listening topic: {MQTT_TOPIC}")
    else:
        print(f"[ERROR] MQTT connection error: {reason_code}")


def handle_message(client, userdata, message):
    data = message.payload.decode().strip().lower()

    print(f"[MQTT] {message.topic} -> {data}")

    actions = {
        "cloudy": motor_start,
        "clear": motor_stop
    }

    action = actions.get(data)

    if action:
        action()

        if data == "cloudy":
            print("[MOTOR] Rotation enabled")
        else:
            print("[MOTOR] Rotation disabled")

    else:
        print(f"[WARNING] Unsupported command: {data}")



def create_client():
    mqtt_client = mqtt.Client(client_id="alphabot_motor_node")

    mqtt_client.on_connect = handle_connect
    mqtt_client.on_message = handle_message

    return mqtt_client


def main():
    gpio_init()

    client = create_client()

    try:
        print("[SYSTEM] Connecting to broker...")
        client.connect(MQTT_HOST, MQTT_PORT, keepalive=60)

    except Exception as error:
        print(f"[FATAL] Cannot connect to broker: {error}")

        GPIO.cleanup()
        sys.exit(1)

    try:
        client.loop_forever()

    except KeyboardInterrupt:
        print("\n[SYSTEM] Interrupted by user")

    finally:
        motor_stop()
        GPIO.cleanup()

        try:
            client.disconnect()
        except:
            pass

        print("[SYSTEM] Shutdown complete")


if __name__ == "__main__":
    main()