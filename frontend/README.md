# SafeLink Control Center — Frontend-Prototyp

## Starten unter Windows

**Einfach:** `index.html` doppelklicken. Das funktioniert ohne ESP32 und ohne Backend.

Alternativ: `SafeLink_Standalone.html` verwenden. Diese Datei hat CSS und JavaScript direkt eingebettet und lässt sich ohne weitere lokale Projektdateien öffnen. Die interaktive OpenStreetMap-Karte benötigt weiterhin eine Internetverbindung (Leaflet + Kartenkacheln). Ohne Netzwerk gibt es eine schematische Koordinatenansicht.

Wenn du einen lokalen Entwicklungsserver möchtest, in VS Code PowerShell **im entpackten Ordner** ausführen:

```powershell
py -m http.server 8000
```

Dann `http://localhost:8000` im Browser öffnen. Mit `Strg + C` den Server stoppen. Alternativ das mitgelieferte Skript `start_server.ps1` verwenden.

## Demo-Anmeldung

- E-Mail: `demo@safelink.at`
- Passwort: `demo1234`

> WICHTIG: Login, Registrierung und Passwort-Zurücksetzen sind **ausschließlich Demo-Formulare**. Es gibt hier keine echte Authentifizierung, keinen E-Mail-Versand und keine sicheren Benutzerkonten. Bei einer Demo-Registrierung wird das Profil für die aktuelle Sitzung freigeschaltet; das Passwort wird weder gespeichert noch überprüft. Nach dem Abmelden einfach wieder mit dem Demo-Zugang anmelden. Bitte **keine echten Passwörter** verwenden.

## Funktionen

- **Anmeldung:** Demo-Login mit Testzugang, Registrierungsansicht, Passwort-zurücksetzen-Ansicht
- **Übersicht:** Gerätezahl, online/offline, Akkudaten, ESP32-Gerät im Fokus, Test-SOS, Ereignisprotokoll
- **Meine Geräte:** Geräte suchen, nach Status filtern, Details öffnen, Demo-Geräte hinzufügen oder entfernen
- **Standorte:** Interaktive OpenStreetMap-Karte mit Markern und Gerätestandorten; schematische Offline-Alternative, Koordinaten und externe Kartenlinks
- **Notfälle:** Testalarme auslösen, Testalarme schließen, Alarmhistorie anzeigen
- **Einstellungen:** Deutsch/Englisch, Hell/Dunkel, Demo-Profil, Benachrichtigungen, Demo-Daten zurücksetzen, API-Einstellungen
- **Responsive:** Desktop, Tablet und Smartphone

Die Sprache, das Design, die Beispieldaten und Profileinstellungen werden im Browser lokal gespeichert. Die Demo-Anmeldung gilt pro Browser-Tab.

## Dateien

- `index.html` — Einstiegspunkt
- `styles.css` — Layout, Responsive Design, Hell/Dunkel
- `app.js` — Interaktionen, Übersetzungen, Testdaten, Kartenlogik, optionaler API-Aufruf
- `start_server.ps1` — optionaler lokaler Webserver
- `api_example.json` — Beispielantwort für die optionale Geräteschnittstelle

## Später mit echtem SafeLink-Backend verbinden

Unter **Einstellungen → Backend-Verbindung** kannst du von **DEMO MODE** auf **API MODE** wechseln und deine Basisadresse setzen, beispielsweise `http://localhost:5000`.

Das Frontend fragt dann alle 20 Sekunden ab:

- `GET /api/devices` (erforderlich): eine Liste oder `{ "devices": [...] }`
- `GET /api/alerts` (optional): eine Liste oder `{ "alerts": [...] }`

Beispielantwort für `GET /api/devices`:

```json
{
  "devices": [
    {
      "id": "SL-ESP32-001",
      "name": "ESP32 Hauptgerät",
      "model": "ESP32 DevKit V1",
      "status": "online",
      "battery": 82,
      "rssi": -55,
      "latitude": 48.2082,
      "longitude": 16.3738,
      "location": "Wien",
      "firmware": "1.0.0",
      "lastSeen": "2026-11-26T12:00:00+01:00"
    }
  ]
}
```

Beispielantwort für `GET /api/alerts`:

```json
{
  "alerts": [
    {
      "id": "A-1001",
      "deviceId": "SL-ESP32-001",
      "status": "active",
      "time": "2026-11-26T12:01:00+01:00"
    }
  ]
}
```

**Hinweise:**

1. Dein Python-Backend muss diese Endpunkte erst anbieten. Die bereits vorhandene API kann andere Routen oder Felder besitzen; das Frontend ist noch nicht automatisch an sie angeschlossen.
2. Wenn Frontend und Backend auf unterschiedlichen Ports laufen, muss das Backend passende **CORS**-Freigaben setzen.
3. `localhost` funktioniert nur, wenn der Browser und das Backend auf derselben Maschine laufen. Der ESP32 braucht für HTTP-Aufrufe die Netzwerk-IP des Backend-Rechners, nicht dessen `localhost`.
4. Im API-Modus werden bei Verbindungsfehlern **keine Demo-Geräte als Live-Daten ausgegeben**. Test-SOS bleibt deaktiviert.
5. Für produktive Nutzung brauchst du sichere Nutzerregistrierung/Login, Zugriffsschutz, TLS/HTTPS, Sitzungsverwaltung, belastbare Geräteauthentifizierung, Alarmquittierung, Wiederholungslogik und verlässliche Benachrichtigungskanäle.
6. Dieses Projekt ist ein **Schul-/Entwicklungsprototyp** und kein verlässliches Notrufsystem. Testalarme lösen keine echten Notrufe aus.

## Integration in SafeLink Git

Du kannst den entpackten Ordner z. B. als `SafeLink/frontend/` in deinem Projekt ablegen. Bestehende Python-Dateien und das ESP32-PlatformIO-Projekt werden dadurch nicht verändert.

