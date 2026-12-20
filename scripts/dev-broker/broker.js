// Lightweight MQTT broker for local development/testing only.
// The deployment broker is Eclipse Mosquitto (see docker-compose.yml).
// Usage: npm install && node broker.js
const aedes = require("aedes")();
const net = require("net");

const PORT = Number(process.env.MQTT_PORT || 1883);
const HOST = process.env.MQTT_HOST || "127.0.0.1";

const server = net.createServer(aedes.handle);
server.listen(PORT, HOST, () => {
  console.log(`[dev-broker] Aedes MQTT broker listening on ${HOST}:${PORT}`);
  console.log("[dev-broker] development/test only - Mosquitto is the deployment broker");
});

aedes.on("client", (client) => console.log(`[dev-broker] client connected: ${client.id}`));
aedes.on("clientDisconnect", (client) =>
  console.log(`[dev-broker] client disconnected: ${client.id}`)
);
aedes.on("publish", (packet, client) => {
  if (client) console.log(`[dev-broker] ${client.id} -> ${packet.topic}`);
});

process.on("SIGINT", () => {
  server.close(() => aedes.close(() => process.exit(0)));
});
