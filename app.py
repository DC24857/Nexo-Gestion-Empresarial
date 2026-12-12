"""Flask landing page for Nexo Gestión Empresarial."""

from __future__ import annotations

import hmac
import logging
import os
import re
import secrets
import smtplib
from email.message import EmailMessage
from typing import Any

from flask import (
    Flask,
    Response,
    abort,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

SERVICE_TYPES = {
    "constitucion": "Constitución y apertura de empresas",
    "contabilidad": "Contabilidad y declaraciones fiscales",
    "nomina": "Nómina y trámites laborales",
    "auditoria": "Auditoría y cumplimiento normativo",
    "licencias": "Licencias y trámites gubernamentales",
    "otro": "Otro trámite o consulta",
}

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MAX_FIELD_LENGTHS = {
    "name": 100,
    "company": 120,
    "email": 254,
    "phone": 30,
    "service": 30,
    "message": 3000,
}
FIELD_LABELS = {
    "name": "nombre",
    "company": "empresa",
    "email": "correo",
    "phone": "teléfono",
    "service": "trámite",
    "message": "mensaje",
}


def validate_contact_form(form_data: dict[str, str], has_privacy_consent: bool) -> list[str]:
    """Return user-facing validation errors for a contact form submission."""
    errors = [
        f"El campo {FIELD_LABELS[field]} supera el máximo de {max_length} caracteres."
        for field, max_length in MAX_FIELD_LENGTHS.items()
        if len(form_data[field]) > max_length
    ]
    if not form_data["name"]:
        errors.append("Escribe tu nombre.")
    if not form_data["company"]:
        errors.append("Escribe el nombre de tu empresa.")
    if not EMAIL_PATTERN.fullmatch(form_data["email"]):
        errors.append("Ingresa un correo electrónico válido.")
    if not re.fullmatch(r"[+\d\s().-]{7,30}", form_data["phone"]):
        errors.append("Ingresa un teléfono válido (mínimo 7 caracteres).")
    if form_data["service"] not in SERVICE_TYPES:
        errors.append("Selecciona un tipo de trámite válido.")
    if not form_data["message"]:
        errors.append("Cuéntanos brevemente cómo podemos ayudarte.")
    if not has_privacy_consent:
        errors.append("Acepta el aviso de privacidad para poder contactarte.")
    return errors


def create_app(test_config: dict[str, Any] | None = None) -> Flask:
    """Create the web application and configure contact delivery."""
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(32),
        MAIL_SERVER=os.environ.get("MAIL_SERVER"),
        MAIL_PORT=int(os.environ.get("MAIL_PORT", "587")),
        MAIL_USERNAME=os.environ.get("MAIL_USERNAME"),
        MAIL_PASSWORD=os.environ.get("MAIL_PASSWORD"),
        MAIL_RECIPIENT=os.environ.get("MAIL_RECIPIENT"),
        MAIL_SENDER=os.environ.get("MAIL_SENDER", "no-reply@nexogestion.mx"),
    )
    if test_config:
        app.config.update(test_config)

    @app.get("/")
    def index() -> str:
        csrf_token = session.setdefault("csrf_token", secrets.token_urlsafe(32))
        return render_template("index.html", csrf_token=csrf_token, form_data={})

    @app.get("/privacidad")
    def privacy() -> str:
        return render_template("privacy.html")

    @app.post("/contacto")
    def contact() -> Response | tuple[str, int]:
        submitted_token = request.form.get("csrf_token", "")
        session_token = session.get("csrf_token", "")
        if not session_token or not hmac.compare_digest(submitted_token, session_token):
            abort(400, description="La sesión del formulario expiró. Inténtalo de nuevo.")

        form_data = {
            field: request.form.get(field, "").strip()
            for field in MAX_FIELD_LENGTHS
        }
        errors = validate_contact_form(form_data, request.form.get("privacy") == "on")
        if errors:
            for error in errors:
                flash(error, "error")
            return (
                render_template(
                    "index.html",
                    csrf_token=session_token,
                    form_data=form_data,
                ),
                422,
            )

        try:
            send_contact_email(app, form_data)
        except (OSError, smtplib.SMTPException):
            app.logger.exception("No se pudo enviar la solicitud de contacto")
            flash(
                "No pudimos enviar tu solicitud en este momento. Inténtalo más tarde o llámanos.",
                "error",
            )
            return (
                render_template(
                    "index.html",
                    csrf_token=session_token,
                    form_data=form_data,
                ),
                503,
            )

        flash(
            "¡Gracias! Recibimos tu mensaje y nos pondremos en contacto contigo pronto.",
            "success",
        )
        session.pop("csrf_token", None)
        return redirect(url_for("index") + "#contacto")

    return app


def send_contact_email(app: Flask, details: dict[str, str]) -> None:
    """Send via configured SMTP or log the message when running in demo mode."""
    mail_server = app.config["MAIL_SERVER"]
    recipient = app.config["MAIL_RECIPIENT"]
    if not mail_server or not recipient:
        app.logger.info(
            "Solicitud de contacto recibida en modo simulación; no se envió correo (trámite=%s)",
            SERVICE_TYPES[details["service"]],
        )
        return

    message = EmailMessage()
    message["Subject"] = f"Nueva solicitud: {SERVICE_TYPES[details['service']]}"
    message["From"] = app.config["MAIL_SENDER"]
    message["To"] = recipient
    message["Reply-To"] = details["email"]
    message.set_content(
        "\n".join(
            (
                f"Nombre: {details['name']}",
                f"Empresa: {details['company']}",
                f"Correo: {details['email']}",
                f"Teléfono: {details['phone']}",
                f"Trámite: {SERVICE_TYPES[details['service']]}",
                "",
                "Mensaje:",
                details["message"],
            )
        )
    )

    with smtplib.SMTP(
        mail_server,
        app.config["MAIL_PORT"],
        timeout=10,
    ) as smtp:
        smtp.starttls()
        username = app.config["MAIL_USERNAME"]
        password = app.config["MAIL_PASSWORD"]
        if username and password:
            smtp.login(username, password)
        smtp.send_message(message)


app = create_app()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    app.run(
        host=os.environ.get("HOST", "127.0.0.1"),
        port=int(os.environ.get("PORT", "5000")),
        debug=os.environ.get("FLASK_DEBUG") == "1",
    )
