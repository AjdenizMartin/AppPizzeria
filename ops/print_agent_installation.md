# Kitchen print agent installation

The print agent runs on the restaurant computer, polls the hosted API over HTTPS, sends each
ticket to an operating-system printer queue, and only then confirms the job as printed.

## Recommended setup

- Ubuntu 22.04/24.04 or another systemd-based Linux installation
- Python 3.11 or newer
- CUPS with the thermal printer installed
- A stable wired network connection
- Outbound HTTPS access to the application domain; no inbound port is required
- 80 mm paper: `PRINT_AGENT_TICKET_WIDTH=42`
- 58 mm paper: `PRINT_AGENT_TICKET_WIDTH=32`

Use a dedicated, non-administrator operating-system account such as `restaurant`.

## 1. Install and test the printer first

```bash
sudo apt update
sudo apt install -y python3 cups cups-client
sudo usermod -aG lp,lpadmin restaurant
lpstat -p -d
printf 'PIZZERIA PRINTER TEST\n' | lp -d Kitchen_Printer
```

Replace `Kitchen_Printer` with the exact queue name returned by `lpstat`. Configure paper size,
cutting and cash-drawer behaviour in the printer's CUPS driver; those options are model-specific.

## 2. Copy the release to the restaurant computer

Copy the approved application release to `/opt/pizzeria-app`. The agent itself only needs Python's
standard library, but these paths must exist:

```text
/opt/pizzeria-app/print_agent/agent.py
/opt/pizzeria-app/ops/systemd/install_print_agent_service.sh
```

## 3. Configure the agent

```bash
sudo cp /opt/pizzeria-app/ops/systemd/pizzeria-print-agent.env.example \
  /etc/pizzeria-print-agent.env
sudo chmod 600 /etc/pizzeria-print-agent.env
sudo nano /etc/pizzeria-print-agent.env
```

Required values:

```env
PRINT_AGENT_KEY=<same-32+-character-secret-as-the-backend>
PRINT_AGENT_API_URL=https://app.your-domain.com
PRINT_AGENT_ID=kitchen-main-1
PRINT_AGENT_INTERVAL_SECONDS=2
PRINT_AGENT_PRINTER_NAME=Kitchen_Printer
PRINT_AGENT_TICKET_WIDTH=42
PRINT_AGENT_TICKET_TITLE=PIZZERIA
PRINT_AGENT_TICKET_PHONE=0901234567
PRINT_AGENT_TIMEZONE=Europe/Dublin
PRINT_AGENT_OUTPUT_FILE=
PRINT_AGENT_ALLOW_STDOUT=false
```

The backend and restaurant computer must use exactly the same `PRINT_AGENT_KEY`. Never send this
key by email or commit it to Git.

## 4. Dry-run without paper

Temporarily leave `PRINT_AGENT_PRINTER_NAME` empty and set:

```env
PRINT_AGENT_OUTPUT_FILE=/tmp/pizzeria-tickets.txt
```

Run the agent in the foreground, place a test order, and inspect the result:

```bash
set -a
source /etc/pizzeria-print-agent.env
set +a
python3 /opt/pizzeria-app/print_agent/agent.py
tail -f /tmp/pizzeria-tickets.txt
```

Stop it with `Ctrl+C`, restore the printer name, and clear `PRINT_AGENT_OUTPUT_FILE`.

## 5. Install automatic startup

```bash
cd /opt/pizzeria-app
./ops/systemd/install_print_agent_service.sh /opt/pizzeria-app restaurant /usr/bin/python3
sudo systemctl status pizzeria-print-agent.service
sudo journalctl -u pizzeria-print-agent.service -f
```

Place one test order and verify that it prints once and moves from `accepted` to `printed` in the
admin panel. Then disconnect the printer and confirm that the job becomes `failed` rather than
being reported as printed. Reconnect it and use the admin reprint action.

## Windows alternative

The agent also supports Windows through PowerShell's printer queue. Install Python 3.11+, install the thermal printer
for the restaurant Windows user, and get its exact name with:

```powershell
Get-Printer | Select-Object Name
```

Set the same environment variables above, with `PRINT_AGENT_PRINTER_NAME` equal to that Windows
printer name, then run:

```powershell
python C:\Pizzeria\print_agent\agent.py
```

If the restaurant already has local POS software, leave its printer configuration untouched.
Windows' spooler serializes jobs from both applications. Prefer creating a second logical queue,
for example `Pizzeria Online`, that uses the same physical printer and driver; configure only that
queue in `PRINT_AGENT_PRINTER_NAME`. This keeps ticket preferences separate without requiring a
second printer.

Before go-live, print one local POS order and one online order while both programs are open. Verify
the queue order, accents, paper width and automatic cut. If the existing POS opens a USB/COM port
directly instead of using a Windows printer queue, it may hold the device exclusively; in that
case configure the vendor driver for shared spooling or use a separate online-order printer.

For unattended Windows operation, create a Task Scheduler task for the restaurant user that starts
this command at logon and restarts it after failure. The agent only needs outbound HTTPS access to
the hosted API; do not open an inbound port on the restaurant computer.

## Operational checks

- `401 Invalid print agent credentials`: backend and agent keys differ.
- `System print command 'lp' is not installed`: install `cups-client`.
- `Printer rejected the ticket`: verify the queue with `lpstat` and a direct `lp` test.
- A computer crash during printing: stale jobs are released automatically after
  `PRINT_JOB_LOCK_TIMEOUT_SECONDS` (120 seconds by default).
- No paper or offline printer: the attempt is recorded; after the configured maximum attempts the
  order is marked `failed` and remains visible to staff.
