# LinkedIn caption

I recently finished a project I am genuinely proud of: an **AI-Enabled IoT Smart Agriculture Monitoring & Predictive Irrigation System**.

The problem I started from is simple. Small farms often irrigate on fixed schedules, which wastes water and ignores what the soil is actually doing. Most commercial monitoring systems are also expensive and stop being useful when the internet connection drops.

My solution is an edge-first IoT platform:

🌱 An **ESP32 node** reads soil moisture, temperature, humidity and light, and controls a pump, fan and grow light.
📡 **MQTT** carries telemetry and commands between the device, the backend and the dashboards.
🧠 The device runs irrigation rules locally with **hysteresis** (pump ON below 30% soil moisture, OFF above 65%) plus safety interlocks: maximum pump runtime, cooldown, invalid-reading failsafe and emergency stop.
⚙️ A **FastAPI** backend validates and stores data in **PostgreSQL**, raises alerts and exposes a documented REST API.
📊 **Node-RED** provides live monitoring and manual controls, and **Grafana** provides historical analytics.
🔮 A baseline predictor estimates the soil-moisture decline rate and a possible irrigation requirement.

The most important thing I learned is that "it works on my laptop" is not enough. A system that controls water must keep working when the network fails, must fail closed when a sensor breaks, and must never let a pump run forever. That is why the ESP32 is the real-time controller and the cloud side is supervision, not a single point of failure.

**Testing:** 47 backend tests, 5 MQTT integration tests (including broker-restart reconnection), 3 performance tests, and a successful ESP32 firmware build. These are recorded results from my development environment, not production benchmarks.

**Honest limitations:** the project uses virtual hardware (Wokwi); no physical field deployment exists. The Wokwi simulation was not executed on my machine, the Node-RED dashboard UI did not render during verification (the flow itself deploys and connects to MQTT), Grafana runtime was not available, MQTT tests used the Aedes development broker rather than Mosquitto, PostgreSQL runtime was not available, and the irrigation prediction is a transparent baseline, not a validated agronomic model. Water use is estimated from an assumed flow rate - I have no measured water savings to claim.

The code and full documentation are here:
https://github.com/Deepshikhakumari25/AI-Enabled-Smart-Agriculture-Monitoring-and-Predictive-Irrigation-System

Thank you to **Umesh Sir** for the guidance and encouragement throughout this project.

#IoT #SmartAgriculture #ESP32 #MQTT #FastAPI #PostgreSQL #DataScience #EmbeddedSystems #PortfolioProject
