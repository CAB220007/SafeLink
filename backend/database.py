
import sqlite3
from pathlib import Path

# Pfad zur Datenbankdatei
DB_NAME = Path(__file__).resolve().parent / "safelink.db"


# Verbindung zur Datenbank herstellen
def get_connection():
    connection = sqlite3.connect(DB_NAME)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection

# Bestehende Notruftabelle aktualisieren
def migrate_notrufe(connection):
    cursor = connection.cursor()

    # Bestehende Tabellenstruktur überprüfen
    cursor.execute("PRAGMA table_info(notrufe)")
    spalten = {
        spalte["name"]: spalte
        for spalte in cursor.fetchall()
    }

    # Prüfen, ob eine Migration notwendig ist
    if (
        spalten["breitengrad"]["notnull"]
        or spalten["laengengrad"]["notnull"]
        or "abbruchzeitpunkt" not in spalten
    ):
        # Neue Tabelle mit aktualisierter Struktur erstellen
        cursor.execute("""
            CREATE TABLE notrufe_neu (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                geraet_id TEXT NOT NULL,
                breitengrad REAL,
                laengengrad REAL,
                zeitpunkt TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'offen',
                abbruchzeitpunkt TEXT
            )
        """)

        # Prüfen, ob der Abbruchzeitpunkt bereits existiert
        abbruch_spalte = (
            "abbruchzeitpunkt"
            if "abbruchzeitpunkt" in spalten
            else "NULL"
        )

        # Vorhandene Notrufdaten übernehmen
        cursor.execute(f"""
            INSERT INTO notrufe_neu
            (id, geraet_id, breitengrad, laengengrad,
             zeitpunkt, status, abbruchzeitpunkt)
            SELECT id, geraet_id, breitengrad, laengengrad,
                   zeitpunkt, status, {abbruch_spalte}
            FROM notrufe
        """)

        # Alte Tabelle durch neue Tabelle ersetzen
        cursor.execute("DROP TABLE notrufe")
        cursor.execute("""
            ALTER TABLE notrufe_neu RENAME TO notrufe
        """)


# Bestehende Gerätetabelle erweitern
def migrate_geraete(connection):
    cursor = connection.cursor()

    # Bestehende Spalten überprüfen
    cursor.execute("PRAGMA table_info(geraete)")

    spalten = {
        spalte["name"]
        for spalte in cursor.fetchall()
    }

    # Benutzer-ID ergänzen, falls sie noch nicht existiert
    if "benutzer_id" not in spalten:
        cursor.execute("""
            ALTER TABLE geraete
            ADD COLUMN benutzer_id INTEGER
            REFERENCES benutzer(id)
        """)


# Datenbanktabellen erstellen
def create_tables():
    connection = get_connection()

    try:
        cursor = connection.cursor()

        # Transaktion starten
        cursor.execute("BEGIN")

        # Tabelle für Notrufe
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS notrufe (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                geraet_id TEXT NOT NULL,
                breitengrad REAL,
                laengengrad REAL,
                zeitpunkt TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'offen',
                abbruchzeitpunkt TEXT
            )
        """)

        # Tabelle für registrierte SafeLink-Geräte
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS geraete (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                geraet_id TEXT NOT NULL UNIQUE,
                token_hash TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'aktiv'
            )
        """)

        # Tabelle für registrierte Benutzer
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS benutzer (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                vorname TEXT NOT NULL,
                nachname TEXT NOT NULL,
                email TEXT NOT NULL COLLATE NOCASE UNIQUE,
                passwort_hash TEXT NOT NULL,
                erstellt_am TEXT NOT NULL
            )
        """)
       
       
               # Tabelle für Benutzersitzungen
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sitzungen (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                benutzer_id INTEGER NOT NULL,
                token_hash TEXT NOT NULL UNIQUE,
                erstellt_am TEXT NOT NULL,
                gueltig_bis TEXT NOT NULL,
                FOREIGN KEY (benutzer_id)
                    REFERENCES benutzer(id)
                    ON DELETE CASCADE
            )
        """)


        # Tabelle für Notfallkontakte
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS notfallkontakte (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                benutzer_id INTEGER NOT NULL,
                email TEXT NOT NULL COLLATE NOCASE,
                erstellt_am TEXT NOT NULL,
                UNIQUE (benutzer_id, email),
                FOREIGN KEY (benutzer_id)
                    REFERENCES benutzer(id)
                    ON DELETE CASCADE
            )
        """)





            # Tabelle für E-Mail-Alarmierungen
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS alarmierungen (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            notruf_id INTEGER NOT NULL,
            empfaenger TEXT NOT NULL,
            betreff TEXT NOT NULL,
            nachricht TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'ausstehend',
            versuche INTEGER NOT NULL DEFAULT 0,
            erstellt_am TEXT NOT NULL,
            versendet_am TEXT,
            letzter_fehler TEXT,
            FOREIGN KEY (notruf_id) REFERENCES notrufe(id),
            UNIQUE (notruf_id, empfaenger)
        )
            """)


       
        # Bestehende Notruftabelle aktualisieren
        migrate_notrufe(connection)

        # Bestehende Gerätetabelle aktualisieren
        migrate_geraete(connection)

        # Änderungen speichern
        connection.commit()

    except Exception:
        # Änderungen bei einem Fehler rückgängig machen
        connection.rollback()
        raise

    finally:
        connection.close()