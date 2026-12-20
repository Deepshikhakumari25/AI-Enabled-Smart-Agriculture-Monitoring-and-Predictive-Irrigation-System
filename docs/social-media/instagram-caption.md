# Instagram caption

What if a farm could tell you when it is thirsty? 🌱

I built an **AI-enabled smart agriculture system** that monitors soil moisture, temperature, humidity and light with an ESP32, and automates irrigation safely.

⚙️ The ESP32 controls a pump, fan and grow light using hysteresis rules - so the pump does not flicker on and off around one threshold - plus hard safety limits like maximum runtime, cooldown and emergency stop.
📡 MQTT sends telemetry to a FastAPI backend and a PostgreSQL database.
📊 Node-RED shows live data and controls; Grafana holds the history.
🔮 A baseline predictor estimates the soil-moisture trend and future irrigation needs.

Everything is demonstrated with **virtual hardware** (Wokwi simulation) - no physical farm deployment, and I am clear about what is verified and what is not. The Node-RED flow runs and receives live MQTT data, though the dashboard UI did not render during my verification. Water usage is an estimate from flow rate × runtime, not a measurement.

Code + docs:
https://github.com/Deepshikhakumari25/AI-Enabled-Smart-Agriculture-Monitoring-and-Predictive-Irrigation-System

Thank you to **Umesh Sir** for the guidance! 🙏

#IoT #SmartAgriculture #ESP32 #Wokwi #MQTT #FastAPI #PostgreSQL #Python #DataScience #AI #Automation #TechStudent #BtechProjects #EmbeddedSystems
