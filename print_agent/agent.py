from __future__ import annotations

import argparse
import json
import os
import platform
import re
import subprocess
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib import error, request
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

DEFAULT_TICKET_WIDTH = 42
DEFAULT_TICKET_TIMEZONE = "Europe/Dublin"
DEFAULT_STATE_FILENAME = "print-agent-state.json"
CONTROL_CHARACTER_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


class PrintReceiptStore:
    """Durable record of jobs already accepted by the operating-system print queue."""

    def __init__(self, path: Path):
        self.path = path
        self._receipts = self._load()
        if not self.path.exists():
            self._persist()

    def contains(self, receipt_key: str) -> bool:
        return receipt_key in self._receipts

    def add(self, receipt_key: str) -> None:
        self._receipts[receipt_key] = _ticket_now().isoformat()
        self._persist()

    def discard(self, receipt_key: str) -> None:
        if self._receipts.pop(receipt_key, None) is not None:
            self._persist()

    def _load(self) -> dict[str, str]:
        if not self.path.exists():
            return {}
        try:
            payload = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"Could not read print receipt state: {self.path}") from exc
        if not isinstance(payload, dict) or not all(
            isinstance(key, str) and isinstance(value, str) for key, value in payload.items()
        ):
            raise RuntimeError(f"Invalid print receipt state: {self.path}")
        return payload

    def _persist(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary_path = self.path.with_suffix(f"{self.path.suffix}.tmp")
        temporary_path.write_text(
            json.dumps(self._receipts, indent=2, sort_keys=True),
            encoding="utf-8",
        )
        temporary_path.replace(self.path)


def api_post(base_url: str, path: str, payload: dict, *, key: str) -> tuple[int, dict]:
    req = request.Request(
        url=f"{base_url.rstrip('/')}{path}",
        method="POST",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "X-Print-Agent-Key": key,
        },
    )
    try:
        with request.urlopen(req, timeout=15) as response:
            body = response.read().decode("utf-8")
            data = json.loads(body) if body else {}
            return response.status, data
    except error.HTTPError as exc:
        body = exc.read().decode("utf-8")
        payload = json.loads(body) if body else {}
        return exc.code, payload
    except error.URLError as exc:
        return 0, {"detail": str(exc.reason)}
    except TimeoutError as exc:
        return 0, {"detail": str(exc)}


def format_ticket(job: dict) -> str:
    order = job["order"]
    width = _ticket_width()
    created_dt = _parse_datetime(order.get("created_at"))
    created_at = _format_datetime(created_dt)
    created_time = created_dt.strftime("%H:%M")
    created_date = created_dt.strftime("%d/%m/%Y")
    payment_method = _safe_text(order.get("payment_method")).upper() or "PAYMENT"
    title = _safe_text(os.getenv("PRINT_AGENT_TICKET_TITLE", "Pizzeria Il Basilico"))
    display_order_number = order.get("daily_order_number", order["id"])
    order_code = _order_code(order, display_order_number)
    fulfillment_method = _fulfillment_method(order)
    order_type = "COLLECTION" if fulfillment_method == "collection" else "DELIVERY"
    payment_status = "UNPAID" if payment_method == "CASH" else "PAID ONLINE"
    item_count = sum(int(item.get("quantity", 0)) for item in order.get("items", []))
    subtotal = float(order.get("subtotal", 0) or 0)
    display_total = subtotal if fulfillment_method == "collection" else order["total_price"]

    lines = [
        "",
        title[:width].center(width),
        _restaurant_phone(width),
        "-" * width,
        f"==={order_type} ORDER===".center(width),
        _two_column(order_code, payment_method, width),
        created_at,
        "",
        *(
            ["DELIVERY ADDRESS".center(width), *_delivery_address_lines(order, width), ""]
            if fulfillment_method == "delivery"
            else ["COLLECTION".center(width), "CUSTOMER WILL COLLECT".center(width), ""]
        ),
        "-" * width,
        "CUSTOMER".center(width),
        _safe_text(order.get("customer_name")),
        _safe_text(order.get("customer_phone")),
    ]

    customer_email = _safe_text(order.get("customer_email"))
    if customer_email:
        lines.append(customer_email)

    delivery_notes = _safe_text(order.get("delivery_notes"))
    if delivery_notes:
        lines.extend(["", "NOTES".center(width), *_wrap_lines(delivery_notes, width)])

    lines.extend(["", "-" * width, "ITEMS".center(width)])

    for item in order["items"]:
        product_name = _safe_text(item.get("product_name")) or f"Product #{item['product_id']}"
        lines.extend(_item_lines(item, product_name, width))

    lines.extend(
        [
            f"Item {item_count}",
            "-" * width,
            _money_line("Subtotal", order.get("subtotal", 0), width),
            _two_column("Collection:", "FREE", width)
            if fulfillment_method == "collection"
            else _money_line("Delivery Charge", order.get("delivery_fee", 0), width),
            _total_line(display_total, width),
            "-" * width,
            _two_column("In:", "Out:", width),
            _two_column(created_time, "ASAP", width),
            "",
            order_code,
            created_date,
            f"Ref:{order['id']}",
            f"System: {_safe_text(os.getenv('PRINT_AGENT_SYSTEM_NAME', 'Pizzeria App'))}",
            payment_status,
            _money_line("Due", display_total if payment_status == "UNPAID" else 0, width),
            "-" * width,
            f"Attempt: {job['attempt_count']}/{job['max_attempts']}",
            f"Printed: {_ticket_now().strftime('%d/%m/%Y %H:%M')}",
            "",
        ]
    )
    return "\n".join(line for line in lines if line is not None)


def _parse_datetime(value: str | None) -> datetime:
    if not value:
        return _ticket_now()
    try:
        normalized = value.replace("Z", "+00:00")
        parsed = datetime.fromisoformat(normalized)
        if parsed.tzinfo is None:
            return parsed
        return _as_ticket_timezone(parsed)
    except ValueError:
        return _ticket_now()


def _ticket_timezone() -> ZoneInfo | None:
    timezone_name = os.getenv("PRINT_AGENT_TIMEZONE", DEFAULT_TICKET_TIMEZONE).strip()
    try:
        return ZoneInfo(timezone_name)
    except (ValueError, ZoneInfoNotFoundError):
        # Windows does not always include the IANA timezone database. Falling back to the
        # operating-system timezone remains correct when the restaurant PC is set to Ireland.
        return None


def _as_ticket_timezone(value: datetime) -> datetime:
    configured_timezone = _ticket_timezone()
    if configured_timezone is None:
        return value.astimezone()
    return value.astimezone(configured_timezone)


def _ticket_now() -> datetime:
    return _as_ticket_timezone(datetime.now(timezone.utc))


def _format_datetime(value: datetime) -> str:
    return value.strftime("%d/%m/%Y %H:%M")


def _safe_text(value: object) -> str:
    cleaned = CONTROL_CHARACTER_RE.sub(" ", str(value or "").strip())
    return " ".join(cleaned.split())


def _restaurant_phone(width: int) -> str | None:
    phone = _safe_text(os.getenv("PRINT_AGENT_TICKET_PHONE", "014832993"))
    if not phone:
        return None
    return f"(T): {phone}"[:width].center(width)


def _order_code(order: dict, daily_order_number: int) -> str:
    fulfillment_method = _fulfillment_method(order)
    prefix = "C" if fulfillment_method == "collection" else "D"
    return f"{prefix}{int(daily_order_number):04d}"


def _fulfillment_method(order: dict) -> str:
    method = _safe_text(order.get("fulfillment_method")).lower()
    if method == "collection":
        return "collection"
    address = _safe_text(order.get("delivery_address")).lower()
    city = _safe_text(order.get("delivery_city")).lower()
    postal_code = _safe_text(order.get("delivery_postal_code")).lower()
    if address == "collection" and city == "store" and postal_code in {"n/a", "na"}:
        return "collection"
    return "delivery"


def _delivery_address_lines(order: dict, width: int) -> list[str]:
    address = [
        _safe_text(order.get("delivery_address")),
        _safe_text(order.get("delivery_city")),
        _safe_text(order.get("delivery_postal_code")),
    ]
    lines: list[str] = []
    for part in address:
        if part:
            lines.extend(line.upper().center(width) for line in _wrap_lines(part, width))
    return lines or ["NO DELIVERY ADDRESS".center(width)]


def _ticket_width() -> int:
    try:
        return max(32, int(os.getenv("PRINT_AGENT_TICKET_WIDTH", str(DEFAULT_TICKET_WIDTH))))
    except ValueError:
        return DEFAULT_TICKET_WIDTH


def _two_column(left: str, right: str, width: int) -> str:
    if len(left) + len(right) >= width:
        return f"{left[: max(0, width - len(right) - 1)]} {right}"[:width]
    return f"{left}{right.rjust(width - len(left))}"


def _money_line(label: str, amount: float | int | str, width: int) -> str:
    try:
        value = f"€{float(amount):.2f}"
    except (TypeError, ValueError):
        value = _safe_text(amount)
    return _two_column(f"{label}:", value, width)


def _total_line(amount: float | int | str, width: int) -> str:
    try:
        value = f"€{float(amount):.2f}"
    except (TypeError, ValueError):
        value = _safe_text(amount)
    return _two_column("TOTAL:", value, width)


def _item_lines(item: dict, product_name: str, width: int) -> list[str]:
    quantity = int(item.get("quantity", 1))
    line_total = float(item.get("price", 0)) * quantity
    item_title = f"{quantity} x {product_name.upper()}"
    lines = [_two_column(item_title, f"{line_total:.2f}", width)]
    extras = _safe_text(item.get("extras"))
    if extras:
        lines.extend(f"  {line}" for line in _wrap_lines(extras, width - 2))
    return lines


def _wrap_lines(text: str, width: int) -> list[str]:
    words = _safe_text(text).split()
    if not words:
        return [""]

    lines: list[str] = []
    current = words[0]
    for word in words[1:]:
        if len(current) + 1 + len(word) <= width:
            current = f"{current} {word}"
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines


def send_to_printer(
    ticket: str,
    *,
    output_file: str | None,
    printer_name: str | None,
    allow_stdout: bool = False,
) -> None:
    if output_file:
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with output_path.open("a", encoding="utf-8") as handle:
            handle.write(ticket)
            handle.write("\n\n")
        return

    if not printer_name:
        if allow_stdout:
            print(ticket)
            print()
            return
        raise RuntimeError("No print destination configured")

    if platform.system().lower() == "windows":
        _send_to_windows_printer(ticket, printer_name)
        return

    subprocess.run(
        ["lp", "-d", printer_name],
        input=f"{ticket}\n",
        text=True,
        encoding="utf-8",
        check=True,
    )


def _send_to_windows_printer(ticket: str, printer_name: str) -> None:
    with tempfile.TemporaryDirectory(prefix="pizzeria-print-") as directory:
        ticket_path = Path(directory) / "ticket.txt"
        ticket_path.write_text(f"{ticket}\n", encoding="utf-8-sig")
        command = (
            "param([string]$TicketPath,[string]$PrinterName) "
            "Get-Content -LiteralPath $TicketPath -Raw -Encoding UTF8 "
            "| Out-Printer -Name $PrinterName"
        )
        subprocess.run(
            [
                "powershell.exe",
                "-NoProfile",
                "-NonInteractive",
                "-Command",
                command,
                str(ticket_path),
                printer_name,
            ],
            check=True,
        )


def _default_state_file() -> Path:
    configured_path = (os.getenv("PRINT_AGENT_STATE_FILE") or "").strip()
    if configured_path:
        return Path(configured_path).expanduser()

    local_app_data = (os.getenv("LOCALAPPDATA") or "").strip()
    if local_app_data:
        return Path(local_app_data) / "PizzeriaPrintAgent" / DEFAULT_STATE_FILENAME
    return Path(__file__).resolve().with_name(DEFAULT_STATE_FILENAME)


def _receipt_key(base_url: str, job_id: int) -> str:
    return f"{base_url.rstrip('/')}|{job_id}"


def _report_print_failure(
    *,
    base_url: str,
    key: str,
    agent_id: str,
    job_id: int,
    error_message: str,
) -> None:
    fail_status, fail_data = api_post(
        base_url,
        f"/print-agent/jobs/{job_id}/fail",
        {
            "agent_id": agent_id,
            "error": error_message,
        },
        key=key,
    )
    detail = fail_data.get("detail", "no additional details")
    print(f"[fail] job #{job_id} ({fail_status}): {detail}")


def _process_print_job(
    *,
    job: dict,
    base_url: str,
    key: str,
    agent_id: str,
    output_file: str | None,
    printer_name: str | None,
    allow_stdout: bool,
    receipt_store: PrintReceiptStore,
) -> bool:
    job_id = int(job["job_id"])
    receipt_key = _receipt_key(base_url, job_id)

    if not receipt_store.contains(receipt_key):
        try:
            ticket = format_ticket(job)
            send_to_printer(
                ticket,
                output_file=output_file,
                printer_name=printer_name,
                allow_stdout=allow_stdout,
            )
            receipt_store.add(receipt_key)
        except Exception as exc:  # noqa: BLE001
            if receipt_store.contains(receipt_key):
                print(
                    f"[state] job #{job_id} was queued but its receipt "
                    f"could not be persisted: {exc}"
                )
            else:
                _report_print_failure(
                    base_url=base_url,
                    key=key,
                    agent_id=agent_id,
                    job_id=job_id,
                    error_message=str(exc),
                )
                return True
    else:
        print(f"[resume] job #{job_id} was already queued; retrying confirmation only")

    try:
        complete_status, complete_data = api_post(
            base_url,
            f"/print-agent/jobs/{job_id}/complete",
            {"agent_id": agent_id},
            key=key,
        )
    except Exception as exc:  # noqa: BLE001
        print(f"[ack] job #{job_id} remains locally recorded: {exc}")
        return False
    if complete_status != 200:
        detail = complete_data.get("detail", "could not mark print as complete")
        print(f"[ack] job #{job_id} remains locally recorded ({complete_status}): {detail}")
        return False

    try:
        receipt_store.discard(receipt_key)
    except OSError as exc:
        # A stale local receipt is safe: it can only suppress a duplicate of this exact job.
        print(f"[state] could not clear confirmed receipt for job #{job_id}: {exc}")
    print(f"[ok] printed order #{job['order']['id']} with job #{job_id}")
    return True


def run_agent(
    *,
    base_url: str,
    key: str,
    agent_id: str,
    interval_seconds: float,
    output_file: str | None,
    printer_name: str | None,
    allow_stdout: bool,
    state_file: Path | None = None,
) -> None:
    receipt_store = PrintReceiptStore(state_file or _default_state_file())
    pending_confirmation: dict | None = None
    while True:
        if pending_confirmation is not None:
            confirmation_finished = _process_print_job(
                job=pending_confirmation,
                base_url=base_url,
                key=key,
                agent_id=agent_id,
                output_file=output_file,
                printer_name=printer_name,
                allow_stdout=allow_stdout,
                receipt_store=receipt_store,
            )
            if confirmation_finished:
                pending_confirmation = None
            time.sleep(interval_seconds)
            continue

        status, data = api_post(
            base_url,
            "/print-agent/jobs/pull",
            {"agent_id": agent_id},
            key=key,
        )

        if status != 200:
            detail = data.get("detail", "unknown error")
            print(f"[pull] error {status}: {detail}")
            time.sleep(interval_seconds)
            continue

        job = data.get("job")
        if not job:
            time.sleep(interval_seconds)
            continue

        confirmation_finished = _process_print_job(
            job=job,
            base_url=base_url,
            key=key,
            agent_id=agent_id,
            output_file=output_file,
            printer_name=printer_name,
            allow_stdout=allow_stdout,
            receipt_store=receipt_store,
        )
        if not confirmation_finished:
            pending_confirmation = job

        time.sleep(interval_seconds)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Local print agent for pizzeria orders.")
    parser.add_argument(
        "--api-url",
        default=os.getenv("PRINT_AGENT_API_URL", "http://127.0.0.1:8000"),
        help="Backend API URL",
    )
    parser.add_argument(
        "--agent-id",
        default=os.getenv("PRINT_AGENT_ID", "kitchen-agent-1"),
        help="Unique identifier of this print agent",
    )
    parser.add_argument(
        "--interval",
        type=float,
        default=float(os.getenv("PRINT_AGENT_INTERVAL_SECONDS", "2")),
        help="Polling interval in seconds",
    )
    parser.add_argument(
        "--printer-name",
        default=os.getenv("PRINT_AGENT_PRINTER_NAME", ""),
        help="Operating-system printer queue name",
    )
    parser.add_argument(
        "--output-file",
        default=os.getenv("PRINT_AGENT_OUTPUT_FILE", ""),
        help="Optional local file path used as print sink",
    )
    parser.add_argument(
        "--state-file",
        default=os.getenv("PRINT_AGENT_STATE_FILE", ""),
        help="Optional path for durable queued-job receipts",
    )
    return parser.parse_args()


def _env_bool(name: str, *, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


def main() -> None:
    args = parse_args()
    key = (os.getenv("PRINT_AGENT_KEY") or "").strip()

    if not key:
        raise SystemExit("PRINT_AGENT_KEY is required")

    output_file = args.output_file.strip() or None
    printer_name = args.printer_name.strip() or None
    state_file = Path(args.state_file).expanduser() if args.state_file.strip() else None
    run_agent(
        base_url=args.api_url,
        key=key,
        agent_id=args.agent_id,
        interval_seconds=max(0.5, args.interval),
        output_file=output_file,
        printer_name=printer_name,
        allow_stdout=_env_bool("PRINT_AGENT_ALLOW_STDOUT"),
        state_file=state_file,
    )


if __name__ == "__main__":
    main()
