import cv2
import numpy as np
import paho.mqtt.client as mqtt


CONFIG = {
    "mqtt_host": "localhost",
    "mqtt_port": 1883,
    "mqtt_topic": "sky/state",

    "brightness_percentile": 99,
    "min_area": 200,
    "max_area": 50000,

    "history_size": 5,
    "stable_std_threshold": 8,

    "decision_window": 25,
    "confidence_threshold": 10
}


def init_mqtt(cfg):
    client = mqtt.Client()
    client.connect(cfg["mqtt_host"], cfg["mqtt_port"], 60)
    client.loop_start()
    return client


def publish_state(client, topic, state, last_sent):
    if state != last_sent:
        client.publish(topic, state)
        print(f"[MQTT] {topic} -> {state}")
        return state
    return last_sent


def get_adaptive_mask(gray, percentile):
    threshold = np.percentile(gray, percentile)
    _, mask = cv2.threshold(gray, threshold, 255, cv2.THRESH_BINARY)

    kernel = np.ones((5, 5), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)

    return mask


def extract_sun_candidates(mask, min_area, max_area):
    contours, _ = cv2.findContours(
        mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
    )

    candidates = []

    for c in contours:
        area = cv2.contourArea(c)

        if min_area < area < max_area:
            (x, y), r = cv2.minEnclosingCircle(c)
            candidates.append((int(x), int(y), int(r)))

    return candidates


def is_stable(history, threshold):
    if len(history) < 3:
        return False

    xs = [p[0] for p in history]
    ys = [p[1] for p in history]

    return np.std(xs) < threshold and np.std(ys) < threshold


def update_confidence(found, stable, confidence):
    if found and stable:
        confidence += 1.2
    else:
        confidence -= 1

    return max(0, confidence)


def decide_state(confidence, threshold):
    return "clear" if confidence >= threshold else "cloudy"


def process_video(path, cfg):
    cap = cv2.VideoCapture(path)

    mqtt_client = init_mqtt(cfg)

    last_centers = []
    confidence = 0
    last_sent = None

    frame_counter = 0

    while True:
        ok, frame = cap.read()
        if not ok:
            break

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        mask = get_adaptive_mask(gray, cfg["brightness_percentile"])
        candidates = extract_sun_candidates(mask, cfg["min_area"], cfg["max_area"])

        found = False

        if candidates:
            x, y, r = candidates[0] 
            found = True

            last_centers.append((x, y))
            if len(last_centers) > cfg["history_size"]:
                last_centers.pop(0)

            cv2.circle(frame, (x, y), r, (0, 255, 0), 3)

        stable = is_stable(last_centers, cfg["stable_std_threshold"])
        confidence = update_confidence(found, stable, confidence)

        cv2.imshow("Sun Detector (modular)", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

        frame_counter += 1

        if frame_counter % cfg["decision_window"] == 0:
            state = decide_state(confidence, cfg["confidence_threshold"])

            print(f"[STATE] {state} (confidence={confidence:.2f})")

            last_sent = publish_state(
                mqtt_client,
                cfg["mqtt_topic"],
                state,
                last_sent
            )

    cap.release()
    cv2.destroyAllWindows()

    mqtt_client.loop_stop()
    mqtt_client.disconnect()


if __name__ == "__main__":
    process_video("video//test1.mp4", CONFIG)