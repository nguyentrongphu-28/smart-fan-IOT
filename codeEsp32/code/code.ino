#include <WiFi.h>
#include <PubSubClient.h>
#include <DHT.h>

// =========================
// WIFI
// =========================
const char* ssid = "The Noisy Zoo";
const char* password = "0612012823";

// =========================
// MQTT
// =========================
const char* mqtt_server = "192.168.1.25";
const int mqtt_port = 1883;

// =========================
// MQTT TOPICS
// =========================
#define TOPIC_SENSOR      "smartcooling/sensor"
#define TOPIC_FAN_CMD     "smartcooling/fan/cmd"
#define TOPIC_FAN_STATUS  "smartcooling/fan/status"

// =========================
// DHT
// =========================
#define DHT_PIN 18
#define DHT_TYPE DHT11

DHT dht(DHT_PIN, DHT_TYPE);

// =========================
// FAN 4-PIN PWM
// =========================
#define FAN_PWM_PIN 25

// 4-pin PC fans typically use a PWM frequency around 25 kHz
#define PWM_FREQUENCY 25000
#define PWM_RESOLUTION 8

// Current fan speed
int fanSpeed = 0;

// =========================
// WIFI + MQTT
// =========================
WiFiClient espClient;
PubSubClient client(espClient);


// ==================================================
// SET FAN SPEED
// speed: 0 - 100
// ==================================================
void setFanSpeed(int speed) {

  // Constrain speed between 0-100
  speed = constrain(speed, 0, 100);

  fanSpeed = speed;

  // Convert 0-100% to 0-255 duty cycle
  int duty = map(speed, 0, 100, 0, 255);

  // Output PWM signal
  ledcWrite(FAN_PWM_PIN, duty);

  Serial.println();
  Serial.println("========== FAN ==========");
  Serial.print("Fan speed: ");
  Serial.print(speed);
  Serial.println("%");

  Serial.print("PWM duty: ");
  Serial.print(duty);
  Serial.println("/255");

  // Publish status to MQTT
  char status[10];
  snprintf(status, sizeof(status), "%d", speed);

  client.publish(TOPIC_FAN_STATUS, status);
}


// ==================================================
// WIFI
// ==================================================
void setup_wifi() {

  Serial.print("Connecting to WiFi");

  WiFi.begin(ssid, password);

  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }

  Serial.println();
  Serial.println("WiFi connected");

  Serial.print("ESP32 IP: ");
  Serial.println(WiFi.localIP());
}


// ==================================================
// MQTT CALLBACK
// Receive commands from Backend/Laptop
// ==================================================
void callback(char* topic, byte* payload, unsigned int length) {

  String message = "";

  for (unsigned int i = 0; i < length; i++) {
    message += (char)payload[i];
  }

  Serial.println();
  Serial.println("========== MQTT COMMAND ==========");

  Serial.print("Topic: ");
  Serial.println(topic);

  Serial.print("Message: ");
  Serial.println(message);


  // =========================
  // FAN COMMAND
  // =========================
  if (String(topic) == TOPIC_FAN_CMD) {

    // -------------------------
    // Support legacy "ON" command
    // -------------------------
    if (message == "ON") {

      setFanSpeed(100);

      Serial.println("FAN ON - 100%");
    }

    // -------------------------
    // Support legacy "OFF" command
    // -------------------------
    else if (message == "OFF") {

      setFanSpeed(0);

      Serial.println("FAN OFF - 0%");
    }

    // -------------------------
    // New command: 0-100
    // -------------------------
    else {

      int speed = message.toInt();

      // Check if the command is valid
      if (speed >= 0 && speed <= 100) {

        setFanSpeed(speed);

      } else {

        Serial.println("Invalid fan speed!");
        Serial.println("Allowed range: 0-100");
      }
    }
  }
}


// ==================================================
// MQTT RECONNECT
// ==================================================
void reconnect() {

  while (!client.connected()) {

    Serial.print("Connecting to MQTT...");

    if (client.connect("ESP32_SmartCooling")) {

      Serial.println("connected");

      // Subscribe to fan control command
      client.subscribe(TOPIC_FAN_CMD);

      Serial.print("Subscribed: ");
      Serial.println(TOPIC_FAN_CMD);

      // Publish current status
      char status[10];
      snprintf(status, sizeof(status), "%d", fanSpeed);

      client.publish(TOPIC_FAN_STATUS, status);

    } else {

      Serial.print("failed, rc=");
      Serial.println(client.state());

      delay(2000);
    }
  }
}


// ==================================================
// SETUP
// ==================================================
void setup() {

  Serial.begin(115200);

  // =========================
  // FAN PWM
  // =========================

  // Configure PWM:
  // Pin 25
  // Frequency = 25 kHz
  // Resolution = 8 bit
  ledcAttach(
    FAN_PWM_PIN,
    PWM_FREQUENCY,
    PWM_RESOLUTION
  );

  // Fan is initially off
  setFanSpeed(0);


  // =========================
  // DHT
  // =========================

  dht.begin();


  // =========================
  // WIFI
  // =========================

  setup_wifi();


  // =========================
  // MQTT
  // =========================

  client.setServer(mqtt_server, mqtt_port);

  client.setCallback(callback);

  Serial.println();
  Serial.println("================================");
  Serial.println("Smart Cooling System Ready");
  Serial.println("Fan control: 0-100%");
  Serial.println("================================");
}


// ==================================================
// LOOP
// ==================================================
void loop() {

  // =========================
  // MQTT
  // =========================

  if (!client.connected()) {
    reconnect();
  }

  client.loop();


  // =========================
  // DHT
  // =========================

  static unsigned long lastSensorRead = 0;

  // Read every 2 seconds
  if (millis() - lastSensorRead >= 5000) {

    lastSensorRead = millis();

    float temperature = dht.readTemperature();
    float humidity = dht.readHumidity();


    // =========================
    // SENSOR CHECK
    // =========================

    if (isnan(temperature) || isnan(humidity)) {

      Serial.println("Failed to read DHT sensor!");

      return;
    }


    // =========================
    // GENERATE JSON
    // =========================

    String jsonData = "{";

    jsonData += "\"temperature\":";
    jsonData += String(temperature, 1);

    jsonData += ",";

    jsonData += "\"humidity\":";
    jsonData += String(humidity, 1);

    jsonData += "}";


    // =========================
    // SERIAL
    // =========================

    Serial.println();
    Serial.println("========== SENSOR ==========");

    Serial.print("Temperature: ");
    Serial.print(temperature);
    Serial.println(" °C");

    Serial.print("Humidity: ");
    Serial.print(humidity);
    Serial.println(" %");

    Serial.print("Fan speed: ");
    Serial.print(fanSpeed);
    Serial.println("%");

    Serial.print("JSON: ");
    Serial.println(jsonData);


    // =========================
    // MQTT SENSOR
    // =========================

    client.publish(
      TOPIC_SENSOR,
      jsonData.c_str()
    );

    Serial.print("Published to: ");
    Serial.println(TOPIC_SENSOR);
  }
}
