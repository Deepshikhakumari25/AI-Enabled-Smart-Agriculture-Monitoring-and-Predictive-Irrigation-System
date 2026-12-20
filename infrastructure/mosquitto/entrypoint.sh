#!/bin/sh
# Generates the runtime Mosquitto config from the template.
# Credentials come from the environment (.env), never from source files.
set -e

CONFIG=/mosquitto/config/mosquitto.conf

if [ -n "$MQTT_USERNAME" ] && [ -n "$MQTT_PASSWORD" ]; then
  mosquitto_passwd -b -c /mosquitto/config/pwfile "$MQTT_USERNAME" "$MQTT_PASSWORD"
  sed 's/^allow_anonymous .*/allow_anonymous false/; s|^password_file .*|password_file /mosquitto/config/pwfile|' \
    /mosquitto/config/mosquitto.conf.template > "$CONFIG"
  echo "[mosquitto] authentication enabled for user $MQTT_USERNAME"
else
  sed 's/^allow_anonymous .*/allow_anonymous true/; /^password_file /d' \
    /mosquitto/config/mosquitto.conf.template > "$CONFIG"
  echo "[mosquitto] anonymous access enabled (development only)"
fi

exec mosquitto -c "$CONFIG"
