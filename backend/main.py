
from fastapi import FastAPI
from pydantic import BaseModel, Field
from database import create_tables, get_connection
from datetime import datetime, timezone

# FastAPI-Anwendung erstellen
app = FastAPI(title="SafeLink API")

# Datenbanktabelle erstellen
create_tables()

# Aufbau eines eingehenden Notrufs
class Notruf(BaseModel):
    geraet_id: str
    breitengrad: float = Field(ge=-90, le=90)
    laengengrad: float = Field(ge=-180, le=180)

# Startseite
@app.get("/")
def startseite():
    return {"message": "SafeLink Backend läuft!"}

# Notruf empfangen und speichern
@app.post("/notrufe", status_code=201)
def notruf_erstellen(notruf: Notruf):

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
