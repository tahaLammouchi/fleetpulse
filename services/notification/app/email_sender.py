# app/email_sender.py
import logging
from email.message import EmailMessage
from pathlib import Path

import aiosmtplib
from jinja2 import Environment, FileSystemLoader

from app.config import settings
from app.schemas import AlertEvent, ManagerContact, VehicleDetail

logger = logging.getLogger("notification.email_sender")

_template_env = Environment(loader=FileSystemLoader(Path(__file__).parent / "templates"))


def render_alert_email(alert: AlertEvent, vehicle: VehicleDetail, manager: ManagerContact) -> str:
    template = _template_env.get_template("alert_email.html.j2")
    return template.render(
        manager_name=manager.fullName,
        license_plate=vehicle.licensePlate,
        fleet_name=vehicle.fleetName,
        anomaly_score=alert.anomaly_score,
        severity=alert.severity,
        triggered_at=alert.triggered_at.strftime("%d/%m/%Y à %H:%M"),
        dashboard_url=f"{settings.frontend_base_url}/alerts",
    )


async def send_alert_email(alert: AlertEvent, vehicle: VehicleDetail, manager: ManagerContact) -> None:
    html_content = render_alert_email(alert, vehicle, manager)

    message = EmailMessage()
    message["From"] = f"{settings.email_from_name} <{settings.email_from_address}>"
    message["To"] = manager.email
    message["Subject"] = (
        f"[FleetPulse] Alerte {'critique' if alert.severity == 'critical' else ''} "
        f"— Véhicule {vehicle.licensePlate}"
    )
    message.set_content("Ce message nécessite un client email supportant le HTML.")
    message.add_alternative(html_content, subtype="html")

    await aiosmtplib.send(
        message,
        hostname=settings.smtp_host,
        port=settings.smtp_port,
        username=settings.smtp_username,
        password=settings.smtp_password,
        use_tls=settings.smtp_use_tls,
    )

    logger.info("Email envoyé à %s pour alerte %s", manager.email, alert.alert_id)