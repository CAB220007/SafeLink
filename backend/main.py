
import secrets
import hashlib
import sqlite3
import time

from fastapi import FastAPI, Header, HTTPException, Depends, BackgroundTasks
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field, model_validator, EmailStr, SecretStr
from pwdlib import PasswordHash
from database import create_tables, get_connection
from datetime import datetime, timezone, timedelta
from email_service import email_senden
from threading import Thread

# FastAPI-Anwendung erstellen
app = FastAPI(title="SafeLink API")

# Bearer-Authentifizierung für Benutzer
bearer_auth = HTTPBearer(auto_error=False)

# Sensible Eingabedaten aus Validierungsfehlern entfernen
@app.exception_handler(RequestValidationError)
async def validierungsfehler(request, exc):
    fehler = []

    for error in exc.errors():
        fehler.append({
            "type": error["type"],
            "loc": error["loc"],
            "msg": error["msg"]
        })

    return JSONResponse(
        status_code=422,
        content={"detail": fehler}
    )


# Datenbanktabelle erstellen
create_tables()

# Passwort-Hashing mit Argon2id vorbereiten
password_hash = PasswordHash.recommended()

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


# E-Mail-Alarmierung innerhalb einer Transaktion speichern
def alarmierung_speichern(
    connection,
    notruf_id: int,
    empfaenger: str,
    betreff: str,
    nachricht: str
):
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO alarmierungen (
            notruf_id,
            empfaenger,
            betreff,
            nachricht,
            status,
            erstellt_am
        )
        VALUES (?, ?, ?, ?, 'ausstehend', ?)
        ON CONFLICT (notruf_id, empfaenger) DO NOTHING
    """, (
        notruf_id,
        empfaenger,
        betreff,
        nachricht,
        datetime.now(timezone.utc).isoformat()
    ))

    cursor.execute("""
        SELECT id FROM alarmierungen
        WHERE notruf_id = ? AND empfaenger = ?
    """, (notruf_id, empfaenger))

    return cursor.fetchone()["id"]









        # Versandstatus einer Alarmierung aktualisieren
def alarmierung_aktualisieren(
    alarmierung_id: int,
    status: str,
    fehler: str | None = None
):
    connection = get_connection()

    try:
        cursor = connection.cursor()

        versendet_am = (
            datetime.now(timezone.utc).isoformat()
            if status == "versendet"
            else None
        )

        cursor.execute("""
            UPDATE alarmierungen
            SET status = ?,
                versuche = versuche + 1,
                versendet_am = ?,
                letzter_fehler = ?
            WHERE id = ?
        """, (
            status,
            versendet_am,
            fehler,
            alarmierung_id
        ))

        connection.commit()

    finally:
        connection.close()


# Alarmierungen innerhalb der Notruftransaktion vorbereiten
def alarmierungen_vorbereiten(
    connection,
    notruf_id: int,
    notruf: Notruf,
    zeitpunkt: str
):
    cursor = connection.cursor()

    # Zugehörige Notfallkontakte ermitteln
    cursor.execute("""
        SELECT notfallkontakte.email,
               benutzer.vorname,
               benutzer.nachname
        FROM geraete
        JOIN benutzer
            ON geraete.benutzer_id = benutzer.id
        JOIN notfallkontakte
            ON benutzer.id = notfallkontakte.benutzer_id
        WHERE geraete.geraet_id = ?
    """, (notruf.geraet_id,))

    kontakte = cursor.fetchall()

    # Standortinformationen vorbereiten
    if notruf.breitengrad is not None:
        standort = (
            f"https://www.google.com/maps?q="
            f"{notruf.breitengrad},{notruf.laengengrad}"
        )
    else:
        standort = "Keine GPS-Daten verfügbar"

    # Alarmierung für jeden Notfallkontakt speichern
    for kontakt in kontakte:

        betreff = "SafeLink – Notruf ausgelöst"

        nachricht = (
            f"Ein SafeLink-Notruf wurde ausgelöst.\n\n"
            f"Person: {kontakt['vorname']} "
            f"{kontakt['nachname']}\n"
            f"Notruf-ID: {notruf_id}\n"
            f"Gerät: {notruf.geraet_id}\n"
            f"Zeitpunkt (UTC): {zeitpunkt}\n"
            f"Standort: {standort}\n\n"
            f"Bitte versuchen Sie, die Person zu erreichen. "
            f"Verständigen Sie bei Bedarf den Notruf.\n\n"
            f"Ihr SafeLink-Team"
        )

        alarmierung_speichern(
            connection,
            notruf_id,
            kontakt["email"],
            betreff,
            nachricht
        )

# Gespeicherte Alarmierungen mit Wiederholungsversuchen versenden
def notfallkontakte_alarmieren(notruf_id: int):

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT id, empfaenger, betreff, nachricht, versuche
            FROM alarmierungen
            WHERE notruf_id = ?
            AND status IN ('ausstehend', 'fehlgeschlagen')
            AND versuche < 3
        """, (notruf_id,))

        alarmierungen = cursor.fetchall()

    finally:
        connection.close()

    # Alle ausstehenden Alarmierungen bearbeiten
    for alarmierung in alarmierungen:

        # Maximal drei Versandversuche
        for versuch in range(alarmierung["versuche"], 3):

            try:
                status = email_senden(
                    alarmierung["empfaenger"],
                    alarmierung["betreff"],
                    alarmierung["nachricht"]
                )

            except Exception as fehler:

                # Fehlgeschlagenen Versuch speichern
                alarmierung_aktualisieren(
                    alarmierung["id"],
                    "fehlgeschlagen",
                    type(fehler).__name__
                )

                # Vor dem nächsten Versuch warten
                if versuch < 2:
                    time.sleep(5)

            else:

                # Erfolgreichen Versand speichern
                alarmierung_aktualisieren(
                    alarmierung["id"],
                    status
                )

                # Keine weiteren Versuche notwendig
                break


# Offene Alarmierungen nach einem Serverneustart wieder aufnehmen
def offene_alarmierungen_wiederaufnehmen():

    connection = get_connection()

    try:
        cursor = connection.cursor()

        # Notrufe mit offenen Alarmierungen ermitteln
        cursor.execute("""
            SELECT DISTINCT notruf_id
            FROM alarmierungen
            WHERE status IN ('ausstehend', 'fehlgeschlagen')
            AND versuche < 3
        """)

        notrufe = cursor.fetchall()

    finally:
        connection.close()

    # Ausstehende Alarmierungen erneut verarbeiten
    for notruf in notrufe:
        notfallkontakte_alarmieren(notruf["notruf_id"])




# Notruf empfangen und speichern
@app.post("/notrufe", status_code=201)
def notruf_erstellen(
    notruf: Notruf,
    background_tasks: BackgroundTasks,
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

        notruf_id = cursor.lastrowid

        # Zugehörige Alarmierungen vorbereiten
        alarmierungen_vorbereiten(
            connection,
            notruf_id,
            notruf,
            zeitpunkt
        )

        # Notruf und Alarmierungen gemeinsam speichern
        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()

    # Gespeicherte Alarmierungen im Hintergrund versenden
    background_tasks.add_task(
        notfallkontakte_alarmieren,
        notruf_id
    )

    # Bestätigung zurückgeben
    return {
        "id": notruf_id,
        "message": "Notruf gespeichert",
        "status": "offen",
        "zeitpunkt": zeitpunkt
    }



    

# Daten für die Registrierung eines Geräts
class Geraet(BaseModel):
    geraet_id: str = Field(min_length=1)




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

# Daten für die Registrierung eines Benutzers
class BenutzerRegistrierung(BaseModel):
    vorname: str = Field(min_length=1, max_length=100)
    nachname: str = Field(min_length=1, max_length=100)
    email: EmailStr
    passwort: SecretStr = Field(min_length=15, max_length=128)

    # Vorname und Nachname überprüfen
    @model_validator(mode="after")
    def namen_pruefen(self):
        self.vorname = self.vorname.strip()
        self.nachname = self.nachname.strip()

        if not self.vorname or not self.nachname:
            raise ValueError(
                "Vorname und Nachname dürfen nicht leer sein"
            )

        return self


# Neuen Benutzer registrieren
@app.post("/benutzer", status_code=201)
def benutzer_registrieren(benutzer: BenutzerRegistrierung):

    # E-Mail-Adresse vereinheitlichen
    email = benutzer.email.lower()

    # Passwort sicher hashen
    passwort_hash = password_hash.hash(
        benutzer.passwort.get_secret_value()
    )

    # Registrierungszeitpunkt bestimmen
    erstellt_am = datetime.now(timezone.utc).isoformat()

    # Datenbankverbindung öffnen
    connection = get_connection()

    try:
        cursor = connection.cursor()

        # Benutzer in der Datenbank speichern
        cursor.execute("""
            INSERT INTO benutzer
            (vorname, nachname, email, passwort_hash, erstellt_am)
            VALUES (?, ?, ?, ?, ?)
        """, (
            benutzer.vorname,
            benutzer.nachname,
            email,
            passwort_hash,
            erstellt_am
        ))

        connection.commit()
        benutzer_id = cursor.lastrowid

    except sqlite3.IntegrityError:
        connection.rollback()

        raise HTTPException(
            status_code=409,
            detail="E-Mail-Adresse ist bereits registriert"
        )

    finally:
        connection.close()

    # Erfolgreiche Registrierung bestätigen
    return {
        "id": benutzer_id,
        "message": "Benutzer erfolgreich registriert",
        "vorname": benutzer.vorname,
        "nachname": benutzer.nachname,
        "email": email,
        "erstellt_am": erstellt_am
    }



# Session-Token für einen Benutzer erstellen
def sitzung_erstellen(benutzer_id: int):

    # Sicheren zufälligen Token erzeugen
    token = secrets.token_urlsafe(32)

    # Token als SHA-256-Hash speichern
    token_hash = hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()

    # Gültigkeitsdauer der Sitzung festlegen
    jetzt = datetime.now(timezone.utc)
    erstellt_am = jetzt.isoformat()
    gueltig_bis = (jetzt + timedelta(hours=8)).isoformat()

    connection = get_connection()

    try:
        cursor = connection.cursor()

        # Sitzung in der Datenbank speichern
        cursor.execute("""
            INSERT INTO sitzungen
            (benutzer_id, token_hash, erstellt_am, gueltig_bis)
            VALUES (?, ?, ?, ?)
        """, (
            benutzer_id,
            token_hash,
            erstellt_am,
            gueltig_bis
        ))

        connection.commit()

    finally:
        connection.close()

    return token

# Daten eines Notfallkontakts
class Notfallkontakt(BaseModel):
    email: EmailStr

# Daten für die Anmeldung eines Benutzers
class BenutzerLogin(BaseModel):
    email: EmailStr
    passwort: SecretStr = Field(min_length=1, max_length=128)


# Benutzer anmelden
@app.post("/login")
def benutzer_anmelden(login: BenutzerLogin):

    # E-Mail-Adresse vereinheitlichen
    email = login.email.lower()

    # Datenbankverbindung öffnen
    connection = get_connection()

    try:
        cursor = connection.cursor()

        # Benutzer anhand der E-Mail-Adresse suchen
        cursor.execute("""
            SELECT id, vorname, nachname, email, passwort_hash
            FROM benutzer
            WHERE email = ?
        """, (email,))

        benutzer = cursor.fetchone()

    finally:
        connection.close()

    # Passwort überprüfen
    if benutzer is None:
        password_hash.hash(login.passwort.get_secret_value())
        raise HTTPException(
            status_code=401,
            detail="E-Mail-Adresse oder Passwort ungültig"
        )

    if not password_hash.verify(
        login.passwort.get_secret_value(),
        benutzer["passwort_hash"]
    ):
        raise HTTPException(
            status_code=401,
            detail="E-Mail-Adresse oder Passwort ungültig"
        )
    # Session-Token erstellen
    token = sitzung_erstellen(benutzer["id"])

    # Erfolgreiche Anmeldung bestätigen
    return {
        "message": "Anmeldung erfolgreich",
        "id": benutzer["id"],
        "vorname": benutzer["vorname"],
        "nachname": benutzer["nachname"],
        "email": benutzer["email"],
        "access_token": token,
        "token_type": "bearer",
        "expires_in": 28800
    }

# Angemeldeten Benutzer anhand des Session-Tokens ermitteln
def benutzer_pruefen(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_auth)
):

    # Prüfen, ob ein Token übermittelt wurde
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Anmeldung erforderlich",
            headers={"WWW-Authenticate": "Bearer"}
        )

    # Hash des übermittelten Tokens berechnen
    token_hash = hashlib.sha256(
        credentials.credentials.encode("utf-8")
    ).hexdigest()

    connection = get_connection()

    try:
        cursor = connection.cursor()

        # Sitzung und zugehörigen Benutzer suchen
        cursor.execute("""
            SELECT benutzer.id,
                   benutzer.vorname,
                   benutzer.nachname,
                   benutzer.email,
                   sitzungen.gueltig_bis
            FROM sitzungen
            JOIN benutzer
                ON sitzungen.benutzer_id = benutzer.id
            WHERE sitzungen.token_hash = ?
        """, (token_hash,))

        benutzer = cursor.fetchone()

    finally:
        connection.close()

    # Prüfen, ob die Sitzung existiert und noch gültig ist
    if (
        benutzer is None
        or datetime.fromisoformat(benutzer["gueltig_bis"])
        <= datetime.now(timezone.utc)
    ):
        raise HTTPException(
            status_code=401,
            detail="Sitzung ungültig oder abgelaufen",
            headers={"WWW-Authenticate": "Bearer"}
        )

    # Benutzerdaten zurückgeben
    return {
        "id": benutzer["id"],
        "vorname": benutzer["vorname"],
        "nachname": benutzer["nachname"],
        "email": benutzer["email"]
    }

# Daten des angemeldeten Benutzers abrufen
@app.get("/benutzer/me")
def eigenes_profil(
    benutzer: dict = Depends(benutzer_pruefen)
):
    return benutzer

# Angemeldeten Benutzer abmelden
@app.post("/logout")
def benutzer_abmelden(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_auth),
    benutzer: dict = Depends(benutzer_pruefen)
):

    # Hash des aktuellen Session-Tokens berechnen
    token_hash = hashlib.sha256(
        credentials.credentials.encode("utf-8")
    ).hexdigest()

    # Datenbankverbindung öffnen
    connection = get_connection()

    try:
        cursor = connection.cursor()

        # Aktuelle Sitzung aus der Datenbank löschen
        cursor.execute("""
            DELETE FROM sitzungen
            WHERE token_hash = ?
            AND benutzer_id = ?
        """, (token_hash, benutzer["id"]))

        # Änderungen speichern
        connection.commit()

    finally:
        connection.close()

    # Erfolgreiche Abmeldung bestätigen
    return {
        "message": "Abmeldung erfolgreich"
    }


# Neues Gerät für angemeldeten Benutzer registrieren
@app.post("/geraete", status_code=201)
def geraet_registrieren(
    geraet: Geraet,
    benutzer: dict = Depends(benutzer_pruefen)
):

    # Sicheren zufälligen Device-Token erzeugen
    token = secrets.token_urlsafe(32)

    # Token als SHA-256-Hash speichern
    token_hash = hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()

    # Datenbankverbindung öffnen
    connection = get_connection()

    try:
        cursor = connection.cursor()

        # Gerät dem angemeldeten Benutzer zuordnen
        cursor.execute("""
            INSERT INTO geraete
            (geraet_id, token_hash, benutzer_id)
            VALUES (?, ?, ?)
        """, (
            geraet.geraet_id,
            token_hash,
            benutzer["id"]
        ))

        # Änderungen speichern
        connection.commit()

    except sqlite3.IntegrityError:
        connection.rollback()

        raise HTTPException(
            status_code=409,
            detail="Gerät ist bereits registriert"
        )

    finally:
        connection.close()

    # Erfolgreiche Registrierung bestätigen
    return {
        "message": "Gerät erfolgreich registriert",
        "geraet_id": geraet.geraet_id,
        "benutzer_id": benutzer["id"],
        "device_token": token
    }

# Geräte des angemeldeten Benutzers abrufen
@app.get("/geraete")
def geraete_abrufen(
    benutzer: dict = Depends(benutzer_pruefen)
):

    # Datenbankverbindung öffnen
    connection = get_connection()

    try:
        cursor = connection.cursor()

        # Nur Geräte des angemeldeten Benutzers abrufen
        cursor.execute("""
            SELECT id, geraet_id, status
            FROM geraete
            WHERE benutzer_id = ?
            ORDER BY id DESC
        """, (benutzer["id"],))

        geraete = cursor.fetchall()

        # Geräte als JSON zurückgeben
        return [dict(geraet) for geraet in geraete]

    finally:
        connection.close()


        # Notrufe des angemeldeten Benutzers abrufen
@app.get("/notrufe")
def notrufe_abrufen(
    benutzer: dict = Depends(benutzer_pruefen)
):

    # Datenbankverbindung öffnen
    connection = get_connection()

    try:
        cursor = connection.cursor()

        # Nur Notrufe der eigenen Geräte abrufen
        cursor.execute("""
            SELECT notrufe.*
            FROM notrufe
            JOIN geraete
                ON notrufe.geraet_id = geraete.geraet_id
            WHERE geraete.benutzer_id = ?
            ORDER BY notrufe.id DESC
        """, (benutzer["id"],))

        notrufe = cursor.fetchall()

        # Notrufe als JSON zurückgeben
        return [dict(notruf) for notruf in notrufe]

    finally:
        connection.close()


        # Neuen Notfallkontakt hinzufügen
@app.post("/notfallkontakte", status_code=201)
def notfallkontakt_hinzufuegen(
    kontakt: Notfallkontakt,
    benutzer: dict = Depends(benutzer_pruefen)
):
    email = str(kontakt.email).lower()
    erstellt_am = datetime.now(timezone.utc).isoformat()

    connection = get_connection()

    try:
        cursor = connection.cursor()

        # Gleichzeitige Schreibzugriffe absichern
        cursor.execute("BEGIN IMMEDIATE")

        # Anzahl der vorhandenen Kontakte überprüfen
        cursor.execute("""
            SELECT COUNT(*)
            FROM notfallkontakte
            WHERE benutzer_id = ?
        """, (benutzer["id"],))

        anzahl = cursor.fetchone()[0]

        # Maximal zehn Notfallkontakte erlauben
        if anzahl >= 10:
            raise HTTPException(
                status_code=409,
                detail="Maximal 10 Notfallkontakte erlaubt"
            )

        # Notfallkontakt speichern
        cursor.execute("""
            INSERT INTO notfallkontakte
            (benutzer_id, email, erstellt_am)
            VALUES (?, ?, ?)
        """, (benutzer["id"], email, erstellt_am))

        kontakt_id = cursor.lastrowid
        connection.commit()

        return {
            "id": kontakt_id,
            "message": "Notfallkontakt erfolgreich hinzugefügt",
            "email": email,
            "erstellt_am": erstellt_am
        }

    except sqlite3.IntegrityError:
        connection.rollback()
        raise HTTPException(
            status_code=409,
            detail="E-Mail-Adresse bereits hinterlegt"
        )

    finally:
        connection.close()



        # Eigene Notfallkontakte abrufen
@app.get("/notfallkontakte")
def notfallkontakte_abrufen(
    benutzer: dict = Depends(benutzer_pruefen)
):
    connection = get_connection()

    try:
        cursor = connection.cursor()

        # Nur Kontakte des angemeldeten Benutzers abrufen
        cursor.execute("""
            SELECT id, email, erstellt_am
            FROM notfallkontakte
            WHERE benutzer_id = ?
            ORDER BY id
        """, (benutzer["id"],))

        kontakte = cursor.fetchall()

        return [dict(kontakt) for kontakt in kontakte]

    finally:
        connection.close()


        # Eigenen Notfallkontakt bearbeiten
@app.put("/notfallkontakte/{kontakt_id}")
def notfallkontakt_bearbeiten(
    kontakt_id: int,
    kontakt: Notfallkontakt,
    benutzer: dict = Depends(benutzer_pruefen)
):
    email = str(kontakt.email).lower()
    connection = get_connection()

    try:
        cursor = connection.cursor()

        # E-Mail-Adresse des eigenen Kontakts aktualisieren
        cursor.execute("""
            UPDATE notfallkontakte
            SET email = ?
            WHERE id = ? AND benutzer_id = ?
        """, (email, kontakt_id, benutzer["id"]))

        # Prüfen, ob der Kontakt vorhanden ist
        if cursor.rowcount == 0:
            raise HTTPException(
                status_code=404,
                detail="Notfallkontakt nicht gefunden"
            )

        connection.commit()

        return {
            "id": kontakt_id,
            "message": "Notfallkontakt erfolgreich bearbeitet",
            "email": email
        }

    except sqlite3.IntegrityError:
        connection.rollback()
        raise HTTPException(
            status_code=409,
            detail="E-Mail-Adresse bereits hinterlegt"
        )

    finally:
        connection.close()




        # Eigenen Notfallkontakt löschen
@app.delete("/notfallkontakte/{kontakt_id}")
def notfallkontakt_loeschen(
    kontakt_id: int,
    benutzer: dict = Depends(benutzer_pruefen)
):
    connection = get_connection()

    try:
        cursor = connection.cursor()

        # Nur eigenen Notfallkontakt löschen
        cursor.execute("""
            DELETE FROM notfallkontakte
            WHERE id = ? AND benutzer_id = ?
        """, (kontakt_id, benutzer["id"]))

        # Prüfen, ob der Kontakt vorhanden ist
        if cursor.rowcount == 0:
            raise HTTPException(
                status_code=404,
                detail="Notfallkontakt nicht gefunden"
            )

        connection.commit()

        return {
            "message": "Notfallkontakt erfolgreich gelöscht"
        }

    finally:
        connection.close()




        # Offene Alarmierungen beim Backend-Start wieder aufnehmen
@app.on_event("startup")
def alarmierungen_starten():

    Thread(
        target=offene_alarmierungen_wiederaufnehmen,
        daemon=True
    ).start()
