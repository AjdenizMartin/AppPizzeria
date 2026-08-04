from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from sqlalchemy.orm import Session

from app.database import models
from app.routers.print_agent import _get_daily_order_number
from print_agent.agent import (
    PrintReceiptStore,
    _process_print_job,
    _receipt_key,
    _send_to_windows_printer,
    format_ticket,
    run_agent,
    send_to_printer,
)


def _order_payload(product_id: int) -> dict:
    return {
        "items": [{"product_id": product_id, "quantity": 1, "extras": ""}],
        "customer_name": "Angel Client",
        "customer_email": "client@example.com",
        "customer_phone": "0899730419",
        "delivery_address": "Bastion Quay c33",
        "delivery_city": "Athlone",
        "delivery_postal_code": "N37XF78",
        "delivery_notes": "",
        "payment_method": "card",
        "delivery_fee": 2.5,
    }


def _agent_job(*, job_id: int = 7, created_at: str = "2026-06-10T20:35:00") -> dict:
    return {
        "job_id": job_id,
        "attempt_count": 1,
        "max_attempts": 3,
        "order": {
            "id": 42,
            "daily_order_number": 3,
            "status": "printing",
            "customer_name": "Angel Client",
            "customer_email": "client@example.com",
            "customer_phone": "0899730419",
            "delivery_address": "Bastion Quay c33",
            "delivery_city": "Athlone",
            "delivery_postal_code": "N37XF78",
            "delivery_notes": "Ring bell twice",
            "fulfillment_method": "delivery",
            "payment_method": "cash",
            "subtotal": 22.0,
            "delivery_fee": 2.5,
            "total_price": 24.5,
            "created_at": created_at,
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


def _create_order_for_print_flow(client, db_session: Session, admin_auth_headers) -> int:
    product = models.Product(
        name="Family Deal",
        price=22.0,
        category="Family Deals",
        description="Large combo",
    )
    db_session.add(product)
    db_session.commit()
    db_session.refresh(product)

    create_response = client.post(
        "/orders",
        json=_order_payload(product.id),
    )
    order_id = create_response.json()["order_id"]

    client.patch(
        f"/admin/orders/{order_id}/status",
        json={"status": "paid"},
        headers=admin_auth_headers,
    )
    client.patch(
        f"/admin/orders/{order_id}/status",
        json={"status": "accepted"},
        headers=admin_auth_headers,
    )
    return order_id


def test_print_agent_pull_and_complete(
    client, db_session: Session, admin_auth_headers, monkeypatch
):
    monkeypatch.setattr("app.core.dependencies.PRINT_AGENT_KEY", "agent-secret")
    order_id = _create_order_for_print_flow(client, db_session, admin_auth_headers)

    pull_response = client.post(
        "/print-agent/jobs/pull",
        json={"agent_id": "kitchen-tablet-1"},
        headers={"X-Print-Agent-Key": "agent-secret"},
    )
    assert pull_response.status_code == 200

    job = pull_response.json()["job"]
    assert job is not None
    assert job["order"]["id"] == order_id
    assert job["order"]["daily_order_number"] == 1
    assert job["order"]["customer_name"] == "Angel Client"
    assert job["order"]["customer_phone"] == "0899730419"
    assert job["order"]["delivery_address"] == "Bastion Quay c33"
    assert job["order"]["delivery_city"] == "Athlone"
    assert job["order"]["delivery_postal_code"] == "N37XF78"
    assert job["order"]["fulfillment_method"] == "delivery"
    assert job["order"]["payment_method"] == "card"
    assert job["order"]["subtotal"] == 22.0
    assert job["order"]["delivery_fee"] == 2.5
    assert job["attempt_count"] == 1

    complete_response = client.post(
        f"/print-agent/jobs/{job['job_id']}/complete",
        json={"agent_id": "kitchen-tablet-1"},
        headers={"X-Print-Agent-Key": "agent-secret"},
    )
    assert complete_response.status_code == 200
    assert complete_response.json()["status"] == "printed"

    orders_response = client.get("/admin/orders", headers=admin_auth_headers)
    assert orders_response.status_code == 200
    assert orders_response.json()[0]["status"] == "printed"


def test_daily_order_number_uses_restaurant_local_day(db_session: Session):
    def order_at(order_id: int, created_at: datetime) -> models.Order:
        return models.Order(
            id=order_id,
            status="accepted",
            payment_method="cash",
            total_price=10,
            customer_name="Client",
            customer_email="client@example.com",
            customer_phone="123456",
            delivery_address="Collection",
            delivery_city="",
            delivery_postal_code="",
            delivery_fee=0,
            created_at=created_at,
            updated_at=created_at,
        )

    previous_local_day = order_at(1, datetime(2026, 5, 3, 22, 30, tzinfo=timezone.utc))
    first_local_order = order_at(2, datetime(2026, 5, 3, 23, 15, tzinfo=timezone.utc))
    second_local_order = order_at(3, datetime(2026, 5, 4, 12, 0, tzinfo=timezone.utc))
    db_session.add_all([previous_local_day, first_local_order, second_local_order])
    db_session.commit()

    assert _get_daily_order_number(db_session, first_local_order) == 1
    assert _get_daily_order_number(db_session, second_local_order) == 2


def test_print_agent_ticket_contains_kitchen_details():
    ticket = format_ticket(_agent_job())

    assert "Pizzeria Il Basilico" in ticket
    assert "5 CENTRAL TERRACE" not in ticket
    assert "===DELIVERY ORDER===" in ticket
    assert "D0003" in ticket
    assert "Ref:42" in ticket
    assert "CASH" in ticket
    assert "CUSTOMER" in ticket
    assert "Angel Client" in ticket
    assert "DELIVERY ADDRESS" in ticket
    assert "BASTION QUAY C33" in ticket
    assert "ATHLONE" in ticket
    assert "N37XF78" in ticket
    assert "NOTES" in ticket
    assert "Ring bell twice" in ticket
    assert "1 x FAMILY DEAL" in ticket
    assert "extra cheese" in ticket
    assert "Subtotal:" in ticket
    assert "€22.00" in ticket
    assert "Delivery Charge:" in ticket
    assert "TOTAL:" in ticket
    assert "€24.50" in ticket
    assert "In:" in ticket
    assert "Out:" in ticket
    assert "UNPAID" in ticket
    assert "System: Pizzeria App" in ticket


def test_ticket_converts_utc_timestamp_to_dublin_summer_time(monkeypatch):
    monkeypatch.setenv("PRINT_AGENT_TIMEZONE", "Europe/Dublin")

    ticket = format_ticket(_agent_job(created_at="2026-08-04T18:00:00+00:00"))

    assert "04/08/2026 19:00" in ticket
    assert "04/08/2026 18:00" not in ticket


def test_ticket_removes_control_characters_from_customer_content():
    ticket = format_ticket(
        {
            "job_id": 8,
            "attempt_count": 1,
            "max_attempts": 3,
            "order": {
                "id": 43,
                "daily_order_number": 4,
                "status": "printing",
                "customer_name": "Client\nInjected\x1b@",
                "customer_email": "client@example.com\x00",
                "customer_phone": "123456",
                "delivery_address": "Main\x1dV",
                "delivery_city": "Dublin",
                "delivery_postal_code": "D01",
                "delivery_notes": "No onions\x1bCUT",
                "fulfillment_method": "delivery",
                "payment_method": "cash",
                "subtotal": 10,
                "delivery_fee": 2,
                "total_price": 12,
                "created_at": "2026-06-10T20:35:00Z",
                "items": [
                    {
                        "product_id": 1,
                        "product_name": "Pizza\x1b@",
                        "quantity": 1,
                        "price": 10,
                        "extras": "Extra cheese\x00",
                    }
                ],
            },
        }
    )

    assert "\x1b" not in ticket
    assert "\x00" not in ticket
    assert "\x1d" not in ticket


def test_print_agent_ticket_supports_collection():
    ticket = format_ticket(
        {
            "job_id": 8,
            "attempt_count": 1,
            "max_attempts": 3,
            "order": {
                "id": 43,
                "daily_order_number": 4,
                "status": "printing",
                "customer_name": "Collection Client",
                "customer_email": "client@example.com",
                "customer_phone": "0899730419",
                "delivery_address": "Collection",
                "delivery_city": "",
                "delivery_postal_code": "",
                "delivery_notes": "Ready at 7",
                "fulfillment_method": "collection",
                "payment_method": "cash",
                "subtotal": 22.0,
                "delivery_fee": 0,
                "total_price": 22.0,
                "created_at": "2026-06-10T20:35:00",
                "items": [
                    {
                        "product_id": 1,
                        "product_name": "Family Deal",
                        "quantity": 1,
                        "price": 22.0,
                        "extras": "",
                    }
                ],
            },
        }
    )

    assert "===COLLECTION ORDER===" in ticket
    assert "C0004" in ticket
    assert "CUSTOMER WILL COLLECT" in ticket
    assert "DELIVERY ADDRESS" not in ticket
    assert "Collection:" in ticket
    assert "FREE" in ticket


def test_send_to_printer_uses_system_queue(monkeypatch):
    captured = {}

    def fake_run(command, **kwargs):
        captured["command"] = command
        captured["kwargs"] = kwargs

    monkeypatch.setattr("print_agent.agent.subprocess.run", fake_run)

    send_to_printer(
        "KITCHEN TICKET",
        output_file=None,
        printer_name="Kitchen_Printer",
    )

    assert captured["command"][:3] == ["lp", "-d", "Kitchen_Printer"]
    assert captured["kwargs"]["input"] == "KITCHEN TICKET\n"
    assert captured["kwargs"]["check"] is True


def test_send_to_printer_writes_dry_run_file(tmp_path):
    output_file = tmp_path / "tickets.txt"

    send_to_printer(
        "DRY RUN TICKET",
        output_file=str(output_file),
        printer_name=None,
    )

    assert output_file.read_text(encoding="utf-8") == "DRY RUN TICKET\n\n"


def test_windows_printing_uses_named_powershell_queue(monkeypatch):
    captured = {}

    def fake_run(command, **kwargs):
        captured["command"] = command
        captured["kwargs"] = kwargs
        captured["ticket_bytes"] = Path(command[-2]).read_bytes()

    monkeypatch.setattr("print_agent.agent.subprocess.run", fake_run)

    _send_to_windows_printer("TÍCKET €", "Pizzeria Online")

    assert captured["command"][:3] == [
        "powershell.exe",
        "-NoProfile",
        "-NonInteractive",
    ]
    assert "Out-Printer -Name" in captured["command"][4]
    assert captured["command"][-1] == "Pizzeria Online"
    assert captured["ticket_bytes"].startswith(b"\xef\xbb\xbf")
    assert captured["kwargs"]["check"] is True


def test_send_to_printer_rejects_missing_destination():
    try:
        send_to_printer(
            "UNROUTED TICKET",
            output_file=None,
            printer_name=None,
        )
    except RuntimeError as exc:
        assert "No print destination" in str(exc)
    else:
        raise AssertionError("Expected missing print destination to fail")


def test_ack_retry_does_not_print_same_job_twice(tmp_path, monkeypatch):
    state_path = tmp_path / "print-agent-state.json"
    receipt_store = PrintReceiptStore(state_path)
    job = _agent_job(job_id=99)
    printed_tickets = []
    api_paths = []
    complete_attempt = 0

    def fake_send_to_printer(ticket, **_kwargs):
        printed_tickets.append(ticket)

    def fake_api_post(_base_url, path, _payload, *, key):
        nonlocal complete_attempt
        assert key == "agent-secret"
        api_paths.append(path)
        if path.endswith("/complete"):
            complete_attempt += 1
            if complete_attempt == 1:
                return 0, {"detail": "connection lost after queue accepted the ticket"}
            return 200, {"status": "printed"}
        raise AssertionError(f"Unexpected API call: {path}")

    monkeypatch.setattr("print_agent.agent.send_to_printer", fake_send_to_printer)
    monkeypatch.setattr("print_agent.agent.api_post", fake_api_post)

    first_attempt_finished = _process_print_job(
        job=job,
        base_url="https://app.example.com",
        key="agent-secret",
        agent_id="kitchen-main-1",
        output_file=None,
        printer_name="Pizzeria Online",
        allow_stdout=False,
        receipt_store=receipt_store,
    )

    receipt_key = _receipt_key("https://app.example.com", 99)
    assert receipt_store.contains(receipt_key)
    assert first_attempt_finished is False
    assert len(printed_tickets) == 1
    assert not any(path.endswith("/fail") for path in api_paths)

    restarted_store = PrintReceiptStore(state_path)
    second_attempt_finished = _process_print_job(
        job=job,
        base_url="https://app.example.com",
        key="agent-secret",
        agent_id="kitchen-main-1",
        output_file=None,
        printer_name="Pizzeria Online",
        allow_stdout=False,
        receipt_store=restarted_store,
    )

    assert len(printed_tickets) == 1
    assert second_attempt_finished is True
    assert complete_attempt == 2
    assert not restarted_store.contains(receipt_key)
    assert not any(path.endswith("/fail") for path in api_paths)


def test_agent_retries_pending_confirmation_before_pulling_another_job(tmp_path, monkeypatch):
    job = _agent_job(job_id=100)
    api_paths = []
    printed_tickets = []
    complete_attempt = 0
    sleep_count = 0

    class StopAgent(Exception):
        pass

    def fake_api_post(_base_url, path, _payload, *, key):
        nonlocal complete_attempt
        assert key == "agent-secret"
        api_paths.append(path)
        if path.endswith("/pull"):
            return 200, {"job": job}
        if path.endswith("/complete"):
            complete_attempt += 1
            if complete_attempt == 1:
                return 0, {"detail": "temporary network failure"}
            return 200, {"status": "printed"}
        raise AssertionError(f"Unexpected API call: {path}")

    def fake_send_to_printer(ticket, **_kwargs):
        printed_tickets.append(ticket)

    def fake_sleep(_seconds):
        nonlocal sleep_count
        sleep_count += 1
        if sleep_count == 2:
            raise StopAgent

    monkeypatch.setattr("print_agent.agent.api_post", fake_api_post)
    monkeypatch.setattr("print_agent.agent.send_to_printer", fake_send_to_printer)
    monkeypatch.setattr("print_agent.agent.time.sleep", fake_sleep)

    with pytest.raises(StopAgent):
        run_agent(
            base_url="https://app.example.com",
            key="agent-secret",
            agent_id="kitchen-main-1",
            interval_seconds=1,
            output_file=None,
            printer_name="Pizzeria Online",
            allow_stdout=False,
            state_file=tmp_path / "state.json",
        )

    assert sum(path.endswith("/pull") for path in api_paths) == 1
    assert sum(path.endswith("/complete") for path in api_paths) == 2
    assert not any(path.endswith("/fail") for path in api_paths)
    assert len(printed_tickets) == 1


def test_print_agent_fail_marks_order_failed_after_last_attempt(
    client,
    db_session: Session,
    admin_auth_headers,
    monkeypatch,
):
    monkeypatch.setattr("app.core.dependencies.PRINT_AGENT_KEY", "agent-secret")
    monkeypatch.setattr("app.services.printing_service.PRINT_JOB_MAX_ATTEMPTS", 1)

    _create_order_for_print_flow(client, db_session, admin_auth_headers)

    pull_response = client.post(
        "/print-agent/jobs/pull",
        json={"agent_id": "kitchen-tablet-1"},
        headers={"X-Print-Agent-Key": "agent-secret"},
    )
    job_id = pull_response.json()["job"]["job_id"]

    fail_response = client.post(
        f"/print-agent/jobs/{job_id}/fail",
        json={
            "agent_id": "kitchen-tablet-1",
            "error": "No paper in printer",
        },
        headers={"X-Print-Agent-Key": "agent-secret"},
    )
    assert fail_response.status_code == 200
    assert fail_response.json()["status"] == "failed"

    orders_response = client.get("/admin/orders", headers=admin_auth_headers)
    assert orders_response.status_code == 200
    assert orders_response.json()[0]["status"] == "failed"


def test_admin_can_reprint_after_successful_print(
    client,
    db_session: Session,
    admin_auth_headers,
    monkeypatch,
):
    monkeypatch.setattr("app.core.dependencies.PRINT_AGENT_KEY", "agent-secret")
    order_id = _create_order_for_print_flow(client, db_session, admin_auth_headers)

    pull_response = client.post(
        "/print-agent/jobs/pull",
        json={"agent_id": "kitchen-tablet-1"},
        headers={"X-Print-Agent-Key": "agent-secret"},
    )
    job_id = pull_response.json()["job"]["job_id"]
    client.post(
        f"/print-agent/jobs/{job_id}/complete",
        json={"agent_id": "kitchen-tablet-1"},
        headers={"X-Print-Agent-Key": "agent-secret"},
    )

    reprint_response = client.post(
        f"/admin/orders/{order_id}/reprint",
        headers=admin_auth_headers,
    )
    assert reprint_response.status_code == 200
    assert reprint_response.json()["print_job"]["status"] == "pending"

    orders_response = client.get("/admin/orders", headers=admin_auth_headers)
    assert orders_response.status_code == 200
    assert orders_response.json()[0]["status"] == "accepted"


def test_print_agent_recovers_stale_printing_job(
    client,
    db_session: Session,
    admin_auth_headers,
    monkeypatch,
):
    monkeypatch.setattr("app.core.dependencies.PRINT_AGENT_KEY", "agent-secret")
    order_id = _create_order_for_print_flow(client, db_session, admin_auth_headers)
    job = db_session.query(models.PrintJob).filter_by(order_id=order_id).one()
    job.status = "printing"
    job.locked_by = "offline-agent"
    job.attempt_count = 1
    job.updated_at = datetime.now(timezone.utc) - timedelta(minutes=10)
    job.order.status = "printing"
    db_session.commit()

    response = client.post(
        "/print-agent/jobs/pull",
        json={"agent_id": "replacement-agent"},
        headers={"X-Print-Agent-Key": "agent-secret"},
    )

    assert response.status_code == 200
    recovered = response.json()["job"]
    assert recovered["job_id"] == job.id
    assert recovered["attempt_count"] == 2
    db_session.expire_all()
    refreshed = db_session.get(models.PrintJob, job.id)
    assert refreshed is not None
    assert refreshed.status == "printing"
    assert refreshed.locked_by == "replacement-agent"


def test_stale_print_job_is_persisted_as_failed_after_final_attempt(
    client,
    db_session: Session,
    admin_auth_headers,
    monkeypatch,
):
    monkeypatch.setattr("app.core.dependencies.PRINT_AGENT_KEY", "agent-secret")
    order_id = _create_order_for_print_flow(client, db_session, admin_auth_headers)
    job = db_session.query(models.PrintJob).filter_by(order_id=order_id).one()
    job.status = "printing"
    job.locked_by = "offline-agent"
    job.attempt_count = job.max_attempts
    job.updated_at = datetime.now(timezone.utc) - timedelta(minutes=10)
    job.order.status = "printing"
    db_session.commit()

    response = client.post(
        "/print-agent/jobs/pull",
        json={"agent_id": "replacement-agent"},
        headers={"X-Print-Agent-Key": "agent-secret"},
    )

    assert response.status_code == 200
    assert response.json()["job"] is None
    db_session.expire_all()
    refreshed = db_session.get(models.PrintJob, job.id)
    assert refreshed is not None
    assert refreshed.status == "failed"
    assert refreshed.order.status == "failed"
