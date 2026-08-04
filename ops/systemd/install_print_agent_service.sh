#!/usr/bin/env bash

set -euo pipefail

SERVICE_NAME="pizzeria-print-agent.service"
APP_DIR="${1:-/opt/pizzeria-app}"
RUN_USER="${2:-$USER}"
PYTHON_BIN="${3:-$APP_DIR/.venv/bin/python}"
ENV_FILE="/etc/pizzeria-print-agent.env"
SERVICE_FILE="/etc/systemd/system/${SERVICE_NAME}"

if [[ ! -f "${APP_DIR}/print_agent/agent.py" ]]; then
  echo "Error: no se encontró ${APP_DIR}/print_agent/agent.py"
  echo "Uso: $0 [APP_DIR] [RUN_USER] [PYTHON_BIN]"
  exit 1
fi

if [[ ! -x "${PYTHON_BIN}" ]]; then
  echo "Error: no se encontró ejecutable Python en ${PYTHON_BIN}"
  echo "Uso: $0 [APP_DIR] [RUN_USER] [PYTHON_BIN]"
  exit 1
fi

echo "Instalando ${SERVICE_NAME}..."
sudo tee "${SERVICE_FILE}" >/dev/null <<EOF
[Unit]
Description=Pizzeria Print Agent
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
WorkingDirectory=${APP_DIR}
EnvironmentFile=${ENV_FILE}
ExecStart=${PYTHON_BIN} ${APP_DIR}/print_agent/agent.py
Restart=always
RestartSec=2
User=${RUN_USER}
Group=${RUN_USER}
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF

if [[ ! -f "${ENV_FILE}" ]]; then
  echo "Creando ${ENV_FILE}..."
  sudo tee "${ENV_FILE}" >/dev/null <<EOF
PRINT_AGENT_KEY=change-me
PRINT_AGENT_API_URL=http://127.0.0.1:8000
PRINT_AGENT_ID=kitchen-agent-1
PRINT_AGENT_INTERVAL_SECONDS=2
PRINT_AGENT_PRINTER_NAME=
PRINT_AGENT_OUTPUT_FILE=
PRINT_AGENT_ALLOW_STDOUT=false
EOF
  sudo chmod 600 "${ENV_FILE}"
fi

env_value() {
  sudo sed -n "s/^${1}=//p" "${ENV_FILE}" | tail -n 1
}

CONFIGURED_KEY="$(env_value PRINT_AGENT_KEY)"
PRINTER_NAME="$(env_value PRINT_AGENT_PRINTER_NAME)"
OUTPUT_FILE="$(env_value PRINT_AGENT_OUTPUT_FILE)"
ALLOW_STDOUT="$(env_value PRINT_AGENT_ALLOW_STDOUT)"

if [[ -z "${CONFIGURED_KEY}" || "${CONFIGURED_KEY}" == "change-me" ]]; then
  echo "Error: configura una PRINT_AGENT_KEY real en ${ENV_FILE} antes de arrancar."
  exit 1
fi

if [[ -z "${PRINTER_NAME}" && -z "${OUTPUT_FILE}" && "${ALLOW_STDOUT}" != "true" ]]; then
  echo "Error: configura PRINT_AGENT_PRINTER_NAME en ${ENV_FILE}."
  echo "Para una prueba sin papel puedes usar PRINT_AGENT_OUTPUT_FILE=/tmp/tickets.txt."
  exit 1
fi

echo "Recargando systemd y arrancando servicio..."
sudo systemctl daemon-reload
sudo systemctl enable --now "${SERVICE_NAME}"

echo
echo "Servicio activo:"
sudo systemctl status "${SERVICE_NAME}" --no-pager
echo
echo "Siguiente paso:"
echo "1) Edita ${ENV_FILE} y pon tu PRINT_AGENT_KEY real."
echo "2) Reinicia: sudo systemctl restart ${SERVICE_NAME}"
echo "3) Ver logs: sudo journalctl -u ${SERVICE_NAME} -f"
