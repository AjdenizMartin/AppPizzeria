from __future__ import annotations

import argparse
import os
import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WINDOWS_KIT_DIR = ROOT / "ops" / "print_agent_windows"
DEFAULT_OUTPUT = ROOT / "delivery" / "PizzeriaPrintAgent-Windows.zip"

sys.path.insert(0, str(ROOT))

from print_agent.agent import format_ticket  # noqa: E402


def sample_job() -> dict:
    return {
        "job_id": 1,
        "attempt_count": 1,
        "max_attempts": 3,
        "order": {
            "id": 42,
            "daily_order_number": 3,
            "status": "printing",
            "customer_name": "Cliente de prueba",
            "customer_email": "cliente@example.com",
            "customer_phone": "0899730419",
            "delivery_address": "Bastion Quay C33",
            "delivery_city": "Athlone",
            "delivery_postal_code": "N37 XF78",
            "delivery_notes": "Tocar el timbre dos veces",
            "fulfillment_method": "delivery",
            "payment_method": "cash",
            "subtotal": 22.0,
            "delivery_fee": 2.5,
            "total_price": 24.5,
            "created_at": "2026-06-10T20:35:00",
            "items": [
                {
                    "product_id": 1,
                    "product_name": "Family Deal",
                    "quantity": 1,
                    "price": 22.0,
                    "extras": "extra cheese",
                }
            ],
        },
    }


def add_file(zip_handle: zipfile.ZipFile, source: Path, archive_name: str) -> None:
    zip_handle.write(source, archive_name)


def build_zip(output: Path, python_installer: Path | None) -> Path:
    output.parent.mkdir(parents=True, exist_ok=True)
    staging_dir = output.parent / "_print_agent_windows_staging"
    if staging_dir.exists():
        shutil.rmtree(staging_dir)
    staging_dir.mkdir(parents=True)

    shutil.copy2(ROOT / "print_agent" / "agent.py", staging_dir / "agent.py")
    for name in [
        "install.ps1",
        "install_task.ps1",
        "run_agent.bat",
        "config.example.env",
        "LEEME_INSTALACION.txt",
    ]:
        shutil.copy2(WINDOWS_KIT_DIR / name, staging_dir / name)

    original_title = os.environ.get("PRINT_AGENT_TICKET_TITLE")
    original_phone = os.environ.get("PRINT_AGENT_TICKET_PHONE")
    os.environ["PRINT_AGENT_TICKET_TITLE"] = "Pizzeria Il Basilico"
    os.environ["PRINT_AGENT_TICKET_PHONE"] = "014832993"
    try:
        (staging_dir / "test_ticket.txt").write_text(format_ticket(sample_job()), encoding="utf-8")
    finally:
        if original_title is None:
            os.environ.pop("PRINT_AGENT_TICKET_TITLE", None)
        else:
            os.environ["PRINT_AGENT_TICKET_TITLE"] = original_title
        if original_phone is None:
            os.environ.pop("PRINT_AGENT_TICKET_PHONE", None)
        else:
            os.environ["PRINT_AGENT_TICKET_PHONE"] = original_phone

    if output.exists():
        output.unlink()

    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as zip_handle:
        for source in sorted(staging_dir.iterdir()):
            add_file(zip_handle, source, source.name)
        if python_installer is not None:
            add_file(zip_handle, python_installer, python_installer.name)

    shutil.rmtree(staging_dir)
    return output


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build the Windows print agent installation ZIP.")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument(
        "--python-installer",
        type=Path,
        default=None,
        help="Optional offline Windows Python amd64 installer to include in the ZIP.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    python_installer = args.python_installer
    if python_installer is not None and not python_installer.exists():
        raise SystemExit(f"Python installer not found: {python_installer}")

    output = build_zip(args.output, python_installer)
    print(output)


if __name__ == "__main__":
    main()
