
import network
import time
import json
import dht
import machine
import ubinascii
from machine import Pin
from umqtt.simple import MQTTClient

STUDENT_ID = "D1530821"
WIFI_SSID = "OKlah"
WIFI_PASS = "20070915"
MQTT_BROKER = "broker.emqx.io"
MQTT_PORT = 1883
MQTT_USER = None
MQTT_PASS = None
CLIENT_ID = b"esp32-" + ubinascii.hexlify(machine.unique_id())
TOPIC = ("fcu115iot/" + STUDENT_ID + "/data").encode()
INTERVAL = 5


DHT_PIN = 4
sensor = dht.DHT11(Pin(DHT_PIN))
TRIG_PIN = 5
ECHO_PIN = 18
trig = Pin(TRIG_PIN, Pin.OUT)
echo = Pin(ECHO_PIN, Pin.IN)
trig.value(0)



def wifi_connect():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    if not wlan.isconnected():
        print("Connecting Wi-Fi...")
        wlan.connect(WIFI_SSID, WIFI_PASS)
        for i in range(20):
            if wlan.isconnected():
                break
            time.sleep(1)
    if not wlan.isconnected():
        raise RuntimeError("Wi-Fi connection failed")
    print("Wi-Fi connected!")
    print("IP:", wlan.ifconfig()[0])
    return wlan



def mqtt_connect():
    client = MQTTClient(
        CLIENT_ID,
        MQTT_BROKER,
        port=MQTT_PORT,
        user=MQTT_USER,
        password=MQTT_PASS,
        keepalive=60
    )
    client.connect()
    print("MQTT connected:", MQTT_BROKER)
    print("MQTT Port:", MQTT_PORT)
    print("Topic:", TOPIC.decode())
    return client



def read_dht():
    sensor.measure()
    temp = sensor.temperature()
    hum = sensor.humidity()
    return temp, hum



def read_distance():
    trig.value(0)
    time.sleep_us(2)
    trig.value(1)
    time.sleep_us(10)
    trig.value(0)
    try:
        duration = machine.time_pulse_us(echo,1,30000)
        if duration <= 0:
            return None
        distance = duration * 0.0343 / 2
        if distance < 2 or distance > 400:
            return None
        return round(distance, 2)
    except OSError:
        return None



def main():
    wifi = wifi_connect()
    client = mqtt_connect()
    while True:
        try:
            if not wifi.isconnected():
                print("Wi-Fi disconnected")
                wifi = wifi_connect()
                client = mqtt_connect()
            temp, hum = read_dht()
            distance = read_distance()
            data = {
                "sid": STUDENT_ID,
                "temp": temp,
                "hum": hum,
                "distance": distance
            }
            payload = json.dumps(data)
            client.publish(TOPIC, payload)
            print("----------------------------")
            print("Student ID:", STUDENT_ID)
            print("Temperature:", temp, "C")
            print("Humidity:", hum, "%")
            print("Distance:", distance, "cm")
            print("Published:", payload)
            print("Topic:", TOPIC.decode())
            print("----------------------------")
        except OSError as e:
            print("Connection or sensor error:", e)
            try:
                client.disconnect()
            except:
                pass
            time.sleep(2)
            try:
                if not wifi.isconnected():
                    wifi = wifi_connect()
                client = mqtt_connect()
            except OSError as reconnect_error:
                print("Reconnect failed:", reconnect_error)
                time.sleep(3)
        time.sleep(INTERVAL)


main()