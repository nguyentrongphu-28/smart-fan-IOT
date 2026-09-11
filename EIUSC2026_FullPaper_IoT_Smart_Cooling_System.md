**IoT Smart Cooling System Powered by Reinforcement Learning**

**Phu Nguyen<sup>1\*</sup>, Cuong Phan<sup>1</sup>**

*<sup>1</sup>School of Computing and Infomation Technology, Eastern
International University*

*{phu.nguyen.cit23, cuong.phan.cit24}@eiu.edu.vn*

## **ABSTRACT :** 

In this paper, a cooling method is provided that relies on the Internet
of Things applied jointly with reinforcement learning. The method is
developed to decrease the time taken to attain suitable indoor
temperature while taking advantage of the outer climate to facilitate
energy effectiveness. Indoor temperature and humidity are gathered
automatically using a special sensing device, and outdoor information is
obtained through a free weather API. A lightweight Q-learning agent
based on small representation of the state-action combination is trained
offline in a simulation environment and fine-tuned in the online
environment using the information received from the system. The method
provides two operational modes: one is the manual mode when the user can
directly change the fan power either using a web application, a switch,
or voice commands, and another is the automatic mode when the fan power
is set by the learning method depending on the real environmental data.
A three-tier architecture consisting of an embedded device, a backend
service, and a web-based dashboard is adopted, and communication between
the components is achieved through lightweight messaging protocol along
with safeguarding access to the system through a secure tunnel.
Experimental results confirm that the system achieves reliable
connectivity, executes control commands in an appropriate manner, and
executes proper automatic control action. Future improvements in regard
to thermal insulation, reward design, and state-action size are
outlined.

## **I. INTRODUCTION**

Cooling systems are widely used to maintain a comfortable indoor
environment, yet a conventional system, once switched on, typically
requires a non-negligible amount of time to reach the desired
temperature. In parallel, taking advantage of outdoor weather conditions
to reduce this warming-up or cooling-down time and to improve energy
efficiency has increasingly been regarded as a promising direction for
the design of cooling devices.

These observations motivate the central question addressed in this
project: how can a cooling system be controlled remotely and in advance,
while also exploiting cool or warm outdoor weather conditions to improve
its performance? Answering this question requires a system that combines
remote, user-driven control with an automated mechanism capable of
reasoning about both indoor and outdoor conditions.

The project targets household cooling as its primary use case, with the
underlying approach designed to be extensible to industrial settings,
where machinery operates continuously and depends on cooling systems for
sustained operation. To support this goal, indoor temperature and
humidity are collected from the locations where the cooling units are
installed using on-site sensors, while outdoor temperature and humidity
are retrieved via the Open-Meteo API to inform the control algorithm.

To address the identified problem, the proposed system first allows
users to connect to and control cooling devices remotely through a
physical button or voice commands. In addition, an AI-based automatic
mode is incorporated, allowing the system to adjust fan speed based on
real-time temperature and humidity data in order to lower the room
temperature without requiring constant manual intervention. The
remainder of this paper is organized as follows: Section II reviews
related work on reinforcement-learning-based HVAC control; Section III
presents the requirement analysis; Section IV describes the system
design; Section V discusses the implementation; Section VI reports the
testing results; Section VII presents the conclusion and future work;
and Section VIII lists the references.

## **II. RELATED WORK:**

### **1. Deep Q-Learning for Control of Heating, Ventilation and Air Conditioning**

The utilization of Reinforcement Learning (RL) as a model-free
substitute for rules-based and PID control in buildings is rapidly
growing, since it is able to adapt to nonlinear and occupant-affected
thermal dynamics without using a physical model of the space involved.
Deep Q-learning has been used many times for different systems and
configurations. As an example, Ahn and Park (2020) applied a Deep
Q-Network to air-handling units, chillers, a cooling tower, and pumps,
resulting in a 15.7% reduction in energy consumption while keeping the
CO₂ concentration below the threshold of 1,000 ppm. The authors pointed
out that DQN eliminates the need for a simulation model, which is
advantageous for lightweight embedded systems. Even on a smaller scale,
e.g., smart classroom control systems, Yu et al. (2021) show that a
system based on deep Q-learning (DQL) employed for combined control of
air-conditioning units and exhaust fans is capable of achieving up to
43% energy savings (about 19% on average) while still keeping the CO₂
concentration at a low level.

### **2. Comfort Among Occupants and the Design of the Rewards**

Another category of study focuses on fine-tuning the design of rewards
and states in consideration of occupant comfort. Personalized Double DQN
approaches based on individual thermal comfort profiles
(cold-intolerant, neutral, or hot-intolerant) lead to a simultaneous
increase in efficiency and comfort (Zhou et al., 2024). A Double DQN
controller applied to temperature, ventilation, and humidity control
allows for a 14.8% reduction in energy consumption, a 6.4% increase in
comfort, and a 54.1-minute reduction in the time needed to reach comfort
(Kim et al., 2021), which addresses the issue of prolonged
warming-up/cooling-down periods that is a concern of the current
project.

### **3. Continuous and Online Reinforcement Learning**

The third strand uses continuous or policy-gradient techniques for
finer-grained or online control. DeepComfort, a DDPG-based technique
that jointly optimizes energy consumption and occupant comfort,
demonstrated a smaller energy saving of 4.31% but a larger comfort
improvement of 13.6% (Gao et al., 2020), representing the trade-off
between the two objectives. Examples of online-capable agents include a
Q actor-critic controller achieving 2–5% energy savings (Naug et al.,
2019) and PPO/A2C agents trained online in TRNSYS, achieving 12% savings
over a seven-year evaluation period (Stippel et al., 2024).

### **Multi-Zone Control and Generalizability**

Ultimately, larger studies assess generalizability across zones and
buildings. Centralized multi-zone RL on supervisory setpoints has been
reported to achieve a 12.8% reduction, although it reportedly suffers
from overfitting (Zhong et al., 2022), while a multi-VAV system achieved
the strongest result in this group of studies — 37% savings with less
than 1% comfort violations — validated across several building models
and weather conditions (Wang et al., 2024).

### **5. Research Gap and Current Project**

The literature surveyed indicates that deep Q-learning, along with its
variants, represents a mature and effective means of achieving an
energy-comfort balance, with energy savings in the range of 5%–40%
depending on system scope and reward structure. However, it is worth
noting that almost every implementation targets commercial-scale HVAC
systems and uses EnergyPlus or TRNSYS simulation with high-dimensional
states. The current project instead develops a simple HVAC system built
on low-cost embedded hardware (ESP32, DHT11, PWM fan). The Q-learning
algorithm used in the present project implements a compact 49-state,
5-action Q-table, with a reward function based on wet-bulb temperature
that incorporates real-time outdoor data collected via the Open-Meteo
API. The model is trained in simulation before being fine-tuned on the
physical hardware, positioning this work toward low-cost household
deployment rather than the commercial-scale systems reviewed above.

## **III. REQUIREMENT ANALYSIS**

###  **1. Functional Requirements**

A number of functional requirements were set out for the system. The
indoor environment is monitored by taking measurements of temperature
and humidity using the DHT11 sensor and collecting corresponding data
using the ESP32. The outdoor environment is monitored by accessing
outdoor temperature and humidity provided by the Open-Meteo API, and the
data are stored in the database for use by the reinforcement learning
algorithm. The 4-pin PWM fan is controlled between 0% and 100%,
receiving the operation commands of the fan through MQTT. In automatic
mode, the fan operation speed is determined by the reinforcement
learning agent based on the existing environmental conditions, while in
manual mode, a user controls the fan operation speeds via Fast API.
Temperature, humidity, fan operation speed, and other information
related to the system is recorded in SQLite, and historical sensor data
is made available via the API. The current temperature, humidity, and
fan speed, as well as historical data, graphs, current modes and states
of the system are presented on the dashboard. Finally, the remote access
through REST API endpoints exposed by FastAPI is enabled for the
external clients to access the system using the Cloudflare Tunnel.

### **2. Non-functional Requirements**

Several non-functional requirements were also Other non-functional
requirements also played a role in the development of the system.
Appropriate response time was expected, meaning that the sensor data and
the status of the fans were updated with low time delay. Reliability was
implemented in the ESP32 coming back online after losing connectivity to
Wi-Fi and MQTT through integrating Mosquitto as the broker. The
architecture of the system ensured its scalability as more devices such
as sensors or actuators (e.g., LEDs and smart bins) can be added to the
project in the future. As for maintainability, the system's architecture
has separated it into ESP32, MQTT, back end/API, database, and user
interface. Lastly, usability was implemented through allowing people to
monitor and control the fans through a web/mobile interface without
interacting with the ESP32 directly.

## **IV. SYSTEM DESIGN**

###  **1. Hardware Design**

The project's hardware is designed based on five main components: a DOIT
DEVKIT ESP32 V1 board, a 5V fan, a 5V power source, a DHT11 sensor, and
a laptop or another power source.

> <img src="./media/image1.png"
> style="width:2.89172in;height:1.16667in" /> **Figure 1.1** Hardware
> design simulation diagram

The diagram above illustrates the basic hardware setup for the project.
Additionally, please note that the GND pins must be common to the
devices powered by the 5V source.

###  **2. Communication Design**

First, the system connects to a Wi-Fi network. The project uses
Mosquitto (MQTT broker on a Linux Mint server) to manage message
exchange. The system acts as a publisher, collecting sensor data and
sending it to the broker, while the backend (developed in Python using
the \`paho_mqtt\` library) acts as the subscriber. This process reverses
when the backend processes the received data and switches to a publisher
role, sending commands back to the system (now acting as a subscriber)
to control the fan. To enable remote control, FastAPI is used to expose
the data stream for public access; however, since the local server is
not directly accessible via the public internet, the project uses a free
Cloudflare tunnel (which could be replaced by a purchased domain for a
production deployment) to allow users to control the system from outside
the local network.

<img src="./media/image2.png"
style="width:2.89172in;height:1.93056in" />**Figure 1.2** Communication
design simulation diagram

###  **3. Software Design**

The architecture of the Smart Cooling System is made up of three parts:
Backend, GUI, and ESP32 firmware. Python and FastAPI are used in the
Backend to offer REST API endpoints for accessing sensors' data,
operating the fan, and controlling its mode of operation which possess
functions such as lifespan(), latest_sensor(), sensor_history(),
control_fan(), control_fan_auto(), and status(). It is important to note
that the Backend can include the MQTT service through the on_connect(),
on_message(), set_fan_speed(), and \_run_rl_step() functions allowing
receiving of sensor signal from the ESP32, issuing commands to manage
the fan used together with the reinforcement learning (RL) controller.
Sensor data is saved in the SQLite database by means of init_database()
and save_sensor_data(). RL operations are possible due to the use of
encode_state_and_reward(), best_action_index(), index_to_speed(), and
update() functions, enabling analyzing the current temperature state,
choosing the fan speed, and making online Q-table updates.

This work is devoted to the development of a GUI application for
monitoring and controlling the system through the use of modern web
technologies like HTML, CSS, and JavaScript. The program allows
following the climate parameters of the space with a high degree of
precision including the temperature indoors and outdoors, humidity and
fan rotation speed, as well as some other operational information of the
system. For easier communication between the JavaScript component and
FastAPI backend the apiFetch() function is being applied, whereas the
most important calls are the ones to fetchLatest(), fetchStatus() and
fetchHistory() functions. The application user control requires the
application of handleAIToggle(), setAutoMode(), activateManual() and
sendFanSpeed() functions, while syncModeUI() function is necessary for
the interface to update depending on the operating mode.

The ESP32 firmware comprises temperature and humidity sensors, Wi-Fi
communication, and a fan-controlled PWM system. The setup()
functionality initializes the modules such as the DHT11 sensor, to
connect to Wi-Fi, implement MQTT, and operate the fan PWM. Then,
setup_wifi() connects the Wi-Fi settings, and reconnect() refers to the
connection between ESP32 and MQTT broker. The process of measurement is
incorporated in the loop(), which periodically sends the data to the
MQTT broker. The callback() function is the one usually used to receive
commands in the MQTT and control the functioning of the fan through the
setFanSpeed() function by changing the duty cycle of the PWM system. In
essence, the firmware gets to make the data analysis, communication, and
cooling processes work together without interruptions thanks to the
logic in the main operating loop.

<img src="./media/image3.png"
style="width:2.89172in;height:1.75in" />**Figure 1.3** Software
architecture of the project diagram

###  **4. Database Design**

A file called \`sensor_data.db\` is used to record information with the
following features:

|                  |               |                                                                    |
|------------------|---------------|--------------------------------------------------------------------|
| **Fields**       | **Data type** | **Description**                                                    |
| id               | INTERGER      | The sequence number of each stored data item                       |
| timestamp        | TEXT          | The time at which data is recorded                                 |
| temperature      | REAL          | Temperature is obtained from the environment via the DHT11 sensor. |
| humidity         | REAL          | Humidity is obtained from the environment via the DHT11 sensor.    |
| fan_speed        | INTERGER      | Fan speed from 0-100%.                                             |
| outdoor_temp     | REAL          | The outside temperature is retrieved from Open-Meteo via the API.  |
| outdoor_humidity | REAL          | The outside humidity is retrieved from Open-Meteo via the API.     |

Thus, the project stores data for the purposes of displaying the user
interface, making comparisons, and generating statistics. The collected
data can also be used for further development after the data collection
period.

###  **5. User Interface Design**

The interface will comprise indoor temperature and humidity; the fan's
rate of operation; the time of the last update; a control unit for
automatic and manual modes; voice-activated control of the fan in manual
mode; a graph showing temperature and humidity over time; and the latest
data extracted from the database.

<img src="./media/image4.png"
style="width:1.7622in;height:1.98958in" /><img src="./media/image5.png"
style="width:1.18762in;height:2.61426in" />

**Figure 1.4** Mobile and browser display

## **V. IMPLEMENTATION**

###  **1. Resources Used**

<table>
<colgroup>
<col style="width: 37%" />
<col style="width: 29%" />
<col style="width: 33%" />
</colgroup>
<tbody>
<tr class="odd">
<td><strong>Software and Technologies</strong></td>
<td><strong>ESP32 Libraries</strong></td>
<td><strong>Python Libraries</strong></td>
</tr>
<tr class="even">
<td><p>Arduino IDE</p>
<p>Python 3</p>
<p>FastAPI</p>
<p>Uvicorn</p>
<p>Paho MQTT</p>
<p>Mosquitto</p>
<p>SQLite</p>
<p>Cloudflare Tunnel (cloudflared)</p>
<p>Open-Meteo API</p>
<p>Linux Mint</p></td>
<td><p>WiFi.h</p>
<p>PubSubClient</p>
<p>DHT.h</p></td>
<td><p>FastAPI</p>
<p>Uvicorn</p>
<p>Paho MQTT</p>
<p>NumPy</p>
<p>Requests</p></td>
</tr>
</tbody>
</table>

### **2. Process Summary**

#### **2.1 Hardware**

A 5V 4-pin fan from a MacBook (late 2006) and a modified 5V phone
charger are incorporated into the hardware.

<img src="./media/image6.png"
style="width:2.65637in;height:1.99228in" />

**Figure 2.1** Image of the project's simulated hardware.

Regarding the ESP32 code, the Arduino IDE (version 2.3.10 for Linux
64-bit) is used for writing and uploading the code. Three primary
libraries are utilized: WiFi.h, PubSubClient.h, and DHT.h.

#### **2.2 Communication**

The communication module of the project visualizes the architecture
described in the "Communication Design" part of this document. The ESP32
retrieves information from the sensor and sends it to the MQTT broker
(Mosquitto, in this case). The broker receives this information and
sends a request to the backend via the \`/sensor/latest\` topic. The
broker acts as the mediator between the hardware and the software.

Then the backend processes the information and sends a request to the
MQTT Broker via the \`/set_fan_speed\` topic. The ESP32 utilizes the
\`PubSubClient.h\` library together with the callback function to
subscribe for and receive the data and adjust the fan’s operation via
PWM pin.

In order to send information to the GUI, FastAPI converts the data into
the JSON format, which allows the GUI to get it by Internet. Moreover,
the project uses a free Cloudflare tunnel to open the remote control for
the system to take advantage of the public service without a custom
domain.

#### **2.3 Backend**

##### **a. Control Logic**

The backend directory is organized as shown in the adjacent image. It is
primarily written in Python. The backend tasks consist of three main
components: the MQTT service, Control Logic, and Reinforcement Learning.

For the MQTT service, Python uses the \`paho\` library to handle the
previously mentioned publish and subscribe functions. The related code
is in the \`mqtt_service.py\` file, which issues commands to the
hardware—controlling fan speed via the \`set_fan_speed\` function for
manual mode and using the \`set_auto\` function for automatic mode.
Additionally, the service includes a \`config.py\` file that stores the
MQTT broker address and topic definitions.

Regarding the Control Logic, the manual control functionality is
integrated directly into the \`mqtt_service\` file; this same file also
invokes the automatic control logic from the underlying Reinforcement
Learning modules to manage the fan, as previously mentioned.

Finally, the Reinforcement Learning component consists of the files
\`fan_env.py\`, \`outdoor.py\`, \`rl_agent.py\`,and
\`train_qlearning.py\`. Details regarding their operation will be
covered in the Reinforcement Learning section., the Reinforcement
Learning component consists of the files \`fan_env.py\`, \`outdoor.py\`,
\`rl_agent.py\`,and \`train_qlearning.py\`. Details regarding their
operation will be covered in the Reinforcement Learning section.

Additionally, the backend processes incoming data via the
\`database.py\` file. Further details will be covered in the Database
section.

<img src="./media/image7.png"
style="width:1.90436in;height:2.28523in" />

##### 

**Figure 3.1** Backend architecture

##### **b. Reinforcement Learning**

This is a single-zone ventilation control problem, applying
temporal-difference (TD) learning. It controls ESP32’s fan speed in
order to adjust the perceived temperature (which is derived from
temperature and humidity are read every 2 seconds) as close as possible
to the comfort temperature set by the user. The model is trained on an
offline simulated environment first then fine-tuned on real life.

The model consists of four main components: the state space, the action
space, the reward function, and the Q-learning update rule. The state
space is defined as a two-dimensional space representing two variables:
the error, defined as the difference between the perceived temperature
and the target perceived temperature, with perceived temperature
calculated using Wet-Bulb Temperature Equations (Chen & Chen, 2022); and
the gap, defined as the difference between the target perceived
temperature and the outdoor temperature obtained from the Open-Meteo
API. Both parameters are clipped to \[−8°C, 8°C\] and discretized into
seven bins, giving 7 × 7 = 49 states, encoded as state = error_bin × 7 +
gap_bin. The action space consists of five fan levels— 0%, 25%, 50%,
75%, and 100%—from which the agent selects. The reward function is based
on the negative absolute error, with a bonus of 0.5 granted whenever the
error falls below the comfort deadband of 0.4. The Q-learning update
follows the temporal-difference rule, in which the Q-value is updated
based on the difference between the value expected from the current
table entry and what is actually observed; the agent is also able to
learn from actions triggered by user fan-level adjustments.

In a simulated environment, the box’s temperature and humidity move
gradually to the equilibrium point of outside temperature and move
faster depending on the fan level. Some randomness is introduced to the
function to make them less predictable which simulated the environment
more realistically.

#### **2.4 Database**

The database structure was previously outlined in the Database Design
section. SQLite was chosen for the project because it is lightweight and
well-suited for storing sensor data; furthermore, Python comes with
built-in support via the \`sqlite3\` module for interacting with this
database.

Additionally, the database provides the data displayed on the GUI and
used to generate charts. The \`save_sensor_data\` function within the
\`database.py\` file saves the sensor data.

#### **2.5 Fontend (GUI)**

The Smart Fan IoT interface is located in the 'frontend' directory and
consists of three main files: 'index.html', 'style.css', and 'app.js'.
'index.html' contains the Dashboard components,'style.css' controls the
interface layout and appearance, and 'app.js' handles most of the
frontend logic. When the Dashboard is opened, the 'startApp()' function
runs to initialize the interface and get the initial data from the
backend.

The frontend exchanges data with the FastAPI backend through HTTP APIs.
The 'BASE_URL' variable stores the backend address. Requests are sent
using the 'apiFetch()' function, which is based on the Fetch API. The
backend returns the data in JSON format, and the received data is then
displayed on the Dashboard.

To get the current system information, the Frontend uses two functions:
'fetchLatest()' sends a GET request to '/sensor/latest' to get the
latest temperature, humidity, and fan speed. 'fetchStatus()' checks the
current system mode , which calls '/status' to determine whether the
system is running in AUTO or MANUAL mode. The received values are then
shown on the Dashboard.

The Dashboard also provides a way to view previous sensor readings. The
'fetchHistory()' function calls '/sensor/history?limit=...' to get past
data samples. These readings are used in the history table and charts,
making it possible to check how the sensor values change over time. The
page does not need to be reloaded whenever new data is available.
Instead, 'setInterval()' runs 'refreshAll()' at a fixed interval. While
the Dashboard is open, the temperature, humidity, fan speed, and system
status are updated automatically.

The Frontend provides two control modes: AUTO and MANUAL. When the user
selects AUTO, 'setAutoMode()' sends a 'POST' request to '/fan/auto'. The
Backend then switches the system to automatic mode.

In MANUAL mode, the user adjusts the fan speed using the control slider
from 0–100%. When sending a command, 'sendFanSpeed()' gets the speed
value and sends a 'POST' request to '/fan/speed' in JSON format with the
'speed' field. The Backend receives the command and controls the fan
device. After receiving the response, the Frontend updates the speed and
status displayed on the Dashboard, in which 'drawGauge()' is used to
update the fan speed gauge.

The voice control function uses the Web Speech API of the browser. When
the user presses the microphone button, 'SpeechRecognition' starts
recognizing the command with the 'vi-VN' language. The recognition
result from 'recognition.onresult 'goes to 'processVoiceCommand()' to
analyze the user's request.

The system can recognize commands such as switching to AUTO or MANUAL
modes, or adjusting the fan speed. For speed-related requests,
'detectVoiceSpeed()' analyzes keywords like "low," "medium," "high," and
"maximum," or percentage values. Once the speed after identifying,
'setVoiceFanSpeed()' updates the interface and sends a 'POST' request to
'/fan/speed' for the backend to process .

## **VI. TESTING**

###  **1. Testing Connection**

To verify, a 4G connection is used, because its addresses assigned by
the service provider do not conflict with the localhost IP address. In
this system, successful connection is indicated by "Online" status and a
"Command Sent" means a successful request.

**Figure 4.1** Using 5G and successful
connection<img src="./media/image8.png"
style="width:1.14388in;height:2.45833in" /><img src="./media/image9.png"
style="width:1.18762in;height:2.55069in" />

The result is a successful connection and control. This is achieved by
using the free Cloudflare tunnel, as previously described in the
Connection Design section.

### **2. Testing Reinforcement Learning**

To verify whether the Reinforcement Learning system is functioning, the
database is queried to observe how the \`fan_speed\` column changes when
there is no external interaction. Operational data—including
\`fan_speed\`—is logged to the database every five seconds. As shown in
the table below, \`sqlite3\` is used to inspect the data stored in the
\`sensor_data.db\` file.

<img src="./media/image10.png"
style="width:2.89172in;height:1.93056in" />

**Figure 4.3** Wind speed data from the database

### **3. Testing Hardware**

In this section, it is verified whether the hardware model operates
smoothly under software control.<img src="./media/image11.png"
style="width:1.27096in;height:1.69461in" />

<img src="./media/image12.png"
style="width:1.27083in;height:1.69444in" />**Figure 4.4** The speed is
0% and The speed is 100%

Thus, after using 5G to transmit data to the hardware, the fan was
immediately controlled. In conclusion, the hardware and logic code are
functioning smoothly.

## **VII. CONCLUSION AND FUTURE WORK**

In this article, a smart cooling system has been proposed that is based
on IoT technology and combines manual control such as remote access,
voice commands, and a web interface with an automatic control that is
powered by reinforcement learning. The cooling system has been created
in order to minimize the time needed to bring the indoor temperature to
a comfortable level while exploiting the outdoor climate to enhance
energy savings. The architecture was designed using an ESP32 device and
Python/Fast API for the backend along with the dashboard of the app,
whereas MQTT allowed for communication between the devices and a
Cloudflare Tunnel enabled remote accessibility from outside the local
network. The results of the tests indicated that the system is capable
of creating stable connections as well as executing control commands
accurately and coming up with reasonable decisions regarding fan speed
thanks to the application of the Q-learning agent, which proves that a
lightweight, inexpensive reinforcement-learning controller can be used
for cooling devices at the household level rather than only at the level
of commercial HVAC systems.

Based on the limitations revealed through testing, future directions
have been planned. First of all, due to the fact that the box prototype
now lacks good weather insulation, cold or hot outdoor air could
infiltrate into the box even after the agent has switched off the fan;
hence, in future revisions, insulation of the housing will be improved
together with the addition of valves or dampers to the agent in case
insulation alone is not enough.

Secondly, due to the fact that the reward function at the current stage
considers only comfort and not energy efficiency or equipment wear,
future work will expand the reward formulation to jointly account for
comfort, energy efficiency, and fan degradation, following the
multi-objective reward designs discussed in the related works presented
in Section II.

Thirdly, since the current 49-state, 5-action Q-table is small and
limits the accuracy of the control policy, future iterations will
explore finer-grained state representations or function-approximation
techniques such as Deep Q-Networks, in conjunction with additional
sensing (such as occupancy-based or humidity-based comfort indices) and
testing across multiple rooms and seasons, in order to improve
reliability while maintaining a low-cost, household-friendly design.

## **VIII. REFERENCES**

Adafruit. (n.d.). *DHT sensor library*.
GitHub.<u>https://github.com/adafruit/DHT-sensor-library</u>

Ahn, K., & Park, C.-S. (2020). Application of deep Q-networks for
model-free optimal control balancing between different HVAC systems.
*Science and Technology for the Built
Environment*.<u>https://doi.org/10.1080/23744731.2019.1680234</u>

Arduino. (n.d.). *Arduino IDE documentation*.
Arduino.<u>https://docs.arduino.cc/software/ide/</u>

Begum, S. A., Kuryshi, M. S. A., Begum, M., Akhter, S., Jahan, I., &
Islam, M. Z. (2026). Air Conditioner Users are More Prone to Respiratory
Problems. *Eastern Medical College Journal* , *10*(2), 132-136.
<u>https://doi.org/10.3329/emcj.v10i2.85711</u>

Chen, H.-Y., & Chen, C.-C. (2022). An empirical equation for wet-bulb
temperature using air temperature and relative humidity. Atmosphere,
13(11), 1765. <u>https://doi.org/10.3390/atmos13111765</u>

Cloudflare, “Cloudflare Tunnel,” Cloudflare Documentation,
2026.<u>Cloudflare Tunnel Documentation</u>

Espressif Systems. (n.d.). *Wi-Fi API*. Arduino-ESP32
Documentation.<u>https://docs.espressif.com/projects/arduino-esp32/en/latest/api/wifi.html</u>

FastAPI. (n.d.). *Return a response directly*. FastAPI
Documentation.<u>https://fastapi.tiangolo.com/advanced/response-directly/</u>

Gao, G., Li, J., & Wen, Y. (2020). DeepComfort: Energy-efficient thermal
comfort control in buildings via reinforcement learning. *IEEE Internet
of Things Journal*.<u>https://doi.org/10.1109/JIOT.2020.2992117</u>

Kim, S. H., Yoon, Y., Kim, J., & Moon, H. (2021). Novel integrated and
optimal control of indoor environmental devices for thermal comfort
using double deep Q-network. *Atmosphere*, *12*(5), Article
629.<u>https://doi.org/10.3390/atmos12050629</u>

Mosquitto. (n.d.). *Mosquitto documentation*. Eclipse
Mosquitto.<u>https://mosquitto.org/documentation/</u>

Mozilla Developer Network. (n.d.-a). Fetch API. MDN Web Docs.
<u>https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API</u>

Mozilla Developer Network. (n.d.-b). SpeechRecognition. MDN Web Docs.
<u>https://developer.mozilla.org/en-US/docs/Web/API/SpeechRecognition</u>

Mozilla Developer Network. (n.d.-c). Web Speech API. MDN Web Docs.
<u>https://developer.mozilla.org/en-US/docs/Web/API/Web_Speech_API</u>

Naug, A., Ahmed, I., & Biswas, G. (2019). Online energy management in
commercial buildings using deep reinforcement learning. In *2019 IEEE
International Conference on Smart Computing (SMARTCOMP)*.
IEEE.<u>https://doi.org/10.1109/SMARTCOMP.2019.00060</u>

O'Leary, N. (n.d.). *PubSubClient: MQTT client library*.
GitHub.<u>https://github.com/knolleary/pubsubclient</u>

Open-Meteo. (n.d.). Weather Forecast API documentation. Retrieved August
13, 2026, from <u>https://open-meteo.com/en/docs</u>

Python Software Foundation. (n.d.). sqlite3 — DB-API 2.0 interface for
SQLite databases. Python 3 documentation. Retrieved August 14, 2026,
from<u>https://docs.python.org/3/library/sqlite3.html</u>

SQLite. (n.d.). SQLite documentation. Retrieved August 14, 2026,
from<u>https://www.sqlite.org/docs.html</u>

Stippel, C., Sterzinger, R., Sengl, D., Bratukhin, A., Kobelrausch, M.
D., Wilker, S., & Sauter, T. (2024). Online HVAC optimization under
comfort constraints via reinforcement learning. In *2024 IEEE
International Conference on Industrial Cyber-Physical Systems (ICPS)*.
IEEE.<u>https://doi.org/10.1109/ICPS59941.2024.10640003</u>

Sutton, R. S., & Barto, A. G. (2018). Reinforcement learning: An
introduction (2nd ed.). The MIT Press.

Wang, H., Chen, X., Vital, N., Duffy, E., & Razi, A. (2024). Energy
optimization for HVAC systems in multi-VAV open offices: A deep
reinforcement learning approach. *Applied
Energy*.<u>https://doi.org/10.1016/j.apenergy.2023.122354</u>

Wei, T., Wang, Y., & Zhu, Q. (2017). Deep reinforcement learning for
building HVAC control. In *Proceedings of the 54th Annual Design
Automation Conference 2017*.
ACM.<u>https://doi.org/10.1145/3061639.3062224</u>

Yu, K., Chen, Y.-A., Jaimes, E., Wu, W.-C., Liao, K.-K., Liao, J.-C.,
Lu, K.-C., Sheu, W., & Wang, C.-C. (2021). Optimization of thermal
comfort, indoor quality, and energy-saving in campus classroom through
deep Q learning. *Case Studies in Thermal Engineering*, *25*, Article
100842.<u>https://doi.org/10.1016/j.csite.2021.100842</u>

Zhong, X., Zhang, Z., Zhang, R., & Zhang, C. (2022). End-to-end deep
reinforcement learning control for HVAC systems in office buildings.
*Designs*, *6*(3), Article
52.<u>https://doi.org/10.3390/designs6030052</u>

Zhou, H., Wang, D., Xu, Z., & Jia, Q.-S. (2024). Double deep Q-learning
based on personalized thermal comfort model for HVAC optimization. In
*2024 IEEE 20th International Conference on Automation Science and
Engineering (CASE)*.
IEEE.<u>https://doi.org/10.1109/CASE59546.2024.10711730</u>
