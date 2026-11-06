
import sqlite3

# Name unserer Datenbankdatei
DB_NAME = "safelink.db"

# Verbindung zur Datenbank herstellen
def get_connection():
    connection = sqlite3.connect(DB_NAME)
    connection.row_factory = sqlite3.Row
    return connection


# Tabelle für Notrufe erstellen
def create_tables():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS notrufe (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            geraet_id TEXT NOT NULL,
            breitengrad REAL NOT NULL,
            laengengrad REAL NOT NULL,
            zeitpunkt TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'offen'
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


    connection.commit()
    connection.close()
