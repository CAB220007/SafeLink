
import sqlite3
from pathlib import Path

# Pfad zur Datenbankdatei
DB_NAME = Path(__file__).resolve().parent / "safelink.db"


# Verbindung zur Datenbank herstellen
def get_connection():
    connection = sqlite3.connect(DB_NAME)
    connection.row_factory = sqlite3.Row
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

        # Bestehende Notruftabelle aktualisieren
        migrate_notrufe(connection)

        # Änderungen speichern
        connection.commit()

    except Exception:
        # Änderungen bei einem Fehler rückgängig machen
        connection.rollback()
        raise

    finally:
        connection.close()