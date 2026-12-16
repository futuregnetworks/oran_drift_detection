// Copy to config.js (git-ignored) and fill in your deployment values.
window.APP_CONFIG = {
  INFLUXDB_URL: "http://<aimlfw-host>:30086",   // InfluxDB NodePort on the AIMLFW cluster
  INFLUXDB_TOKEN: "<influxdb-token>",
  INFLUXDB_ORG: "primary",
  AIMLFW_IP: "<aimlfw-host>",                   // training manager (32002) + model service (30969)
  SCRIPT_RUNNER_URL: "http://<testbed-host>:3000" // script-runner Node server
};
