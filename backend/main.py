
import secrets
import hashlib
import sqlite3

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field, model_validator
from database import create_tables, get_connection
from datetime import datetime, timezone

# FastAPI-Anwendung erstellen
app = FastAPI(title="SafeLink API")

# Datenbanktabelle erstellen
create_tables()


# Prüfen, ob ein Gerät einen gültigen Token besitzt
def geraet_pruefen(geraet_id: str, device_token: str):

    # Hash des übermittelten Tokens berechnen
    token_hash = hashlib.sha256(
        device_token.encode("utf-8")
    ).hexdigest()

    # Datenbankverbindung öffnen
    connection = get_connection()

    try:
        cursor = connection.cursor()

        # Registriertes und aktives Gerät suchen
        cursor.execute("""
            SELECT token_hash FROM geraete
            WHERE geraet_id = ? AND status = 'aktiv'
        """, (geraet_id,))

        geraet = cursor.fetchone()

    finally:
        connection.close()

    # Gerät unbekannt oder Token ungültig
    if geraet is None or not secrets.compare_digest(
        geraet["token_hash"], token_hash
    ):
        raise HTTPException(
            status_code=401,
            detail="Ungültiger Device-Token oder Gerät nicht aktiv"
        )


# Aufbau eines eingehenden Notrufs
class Notruf(BaseModel):
    geraet_id: str = Field(min_length=1)

    # GPS-Koordinaten sind optional
    breitengrad: float | None = Field(
        default=None, ge=-90, le=90
    )
    laengengrad: float | None = Field(
        default=None, ge=-180, le=180
    )

    # GPS-Koordinaten müssen gemeinsam angegeben werden
    @model_validator(mode="after")
    def gps_pruefen(self):
        if (self.breitengrad is None) != (self.laengengrad is None):
            raise ValueError(
                "Beide GPS-Koordinaten oder keine angeben"
            )

        return self

# Startseite
@app.get("/")
def startseite():
    return {"message": "SafeLink Backend läuft!"}

# Notruf empfangen und speichern
@app.post("/notrufe", status_code=201)
def notruf_erstellen(
    notruf: Notruf,
    x_device_token: str = Header()
):

    # Gerät vor dem Speichern überprüfen
    geraet_pruefen(notruf.geraet_id, x_device_token)

    # Aktuellen Zeitpunkt bestimmen
    zeitpunkt = datetime.now(timezone.utc).isoformat()

    # Verbindung zur Datenbank öffnen
    connection = get_connection()
    try:
        cursor = connection.cursor()

        # Notruf in SQLite speichern
        cursor.execute("""
            INSERT INTO notrufe
            (geraet_id, breitengrad, laengengrad, zeitpunkt)
            VALUES (?, ?, ?, ?)
        """, (
            notruf.geraet_id,
            notruf.breitengrad,
            notruf.laengengrad,
            zeitpunkt
        ))

        # Änderungen speichern
        connection.commit()
        notruf_id = cursor.lastrowid
    finally:
        connection.close()

    # Bestätigung zurückgeben
    return {
        "id": notruf_id,
        "message": "Notruf gespeichert",
        "status": "offen",
        "zeitpunkt": zeitpunkt
    }



# Alle gespeicherten Notrufe abrufen
@app.get("/notrufe")
def notrufe_abrufen():

    # Datenbankverbindung öffnen
    connection = get_connection()

    try:
        cursor = connection.cursor()

        # Alle Notrufe aus der Datenbank lesen
        cursor.execute("""
            SELECT * FROM notrufe
            ORDER BY id DESC
        """)

        # Ergebnisse abrufen
        notrufe = cursor.fetchall()

        # Datensätze in JSON-kompatible Daten umwandeln
        return [dict(notruf) for notruf in notrufe]

    finally:
        # Datenbankverbindung schließen
        connection.close()

# Daten für die Registrierung eines Geräts
class Geraet(BaseModel):
    geraet_id: str = Field(min_length=1)


# Neues Gerät registrieren
@app.post("/geraete", status_code=201)
def geraet_registrieren(geraet: Geraet):

    # Sicheren zufälligen Token erzeugen
    token = secrets.token_urlsafe(32)

    # Token als SHA-256-Hash speichern
    token_hash = hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()

    connection = get_connection()

    try:
        cursor = connection.cursor()

        # Gerät in Datenbank speichern
        cursor.execute("""
            INSERT INTO geraete
            (geraet_id, token_hash)
            VALUES (?, ?)
        """, (geraet.geraet_id, token_hash))

        connection.commit()

    except sqlite3.IntegrityError:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=409,
            detail="Gerät ist bereits registriert"
        )

    finally:
        connection.close()

    # Token wird nur bei Registrierung zurückgegeben
    return {
        "message": "Gerät erfolgreich registriert",
        "geraet_id": geraet.geraet_id,
        "device_token": token
    }

# Daten für den Abbruch eines Notrufs
class NotrufAbbruch(BaseModel):
    geraet_id: str = Field(min_length=1)


# Bestehenden Notruf abbrechen
@app.patch("/notrufe/{notruf_id}/abbruch")
def notruf_abbrechen(
    notruf_id: int,
    abbruch: NotrufAbbruch,
    x_device_token: str = Header()
):

    # Gerät und Device-Token überprüfen
    geraet_pruefen(abbruch.geraet_id, x_device_token)

    # Aktuellen Abbruchzeitpunkt bestimmen
    abbruchzeitpunkt = datetime.now(timezone.utc).isoformat()

    connection = get_connection()

    try:
        cursor = connection.cursor()

        # Offenen Notruf des jeweiligen Geräts abbrechen
        cursor.execute("""
            UPDATE notrufe
            SET status = 'abgebrochen',
                abbruchzeitpunkt = ?
            WHERE id = ?
            AND geraet_id = ?
            AND status = 'offen'
        """, (
            abbruchzeitpunkt,
            notruf_id,
            abbruch.geraet_id
        ))

        # Prüfen, ob ein Notruf aktualisiert wurde
        if cursor.rowcount == 0:
            raise HTTPException(
                status_code=404,
                detail="Kein passender offener Notruf gefunden"
            )

        # Änderungen speichern
        connection.commit()

    finally:
        connection.close()

    # Bestätigung zurückgeben
    return {
        "id": notruf_id,
        "message": "Notruf erfolgreich abgebrochen",
        "status": "abgebrochen",
        "abbruchzeitpunkt": abbruchzeitpunkt
    }
