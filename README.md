# Comelit LOGOS 0.1.0 – inoffizieller Kompatibilitätstest

**Nur eine einmalige Abfrage der Gerätefähigkeiten. Keine Steuerung, kein Livebild, keine Klingelüberwachung.**
Ziel: herausfinden, ob die von der Community entdeckte Comelit-Cloud-API das eigene LS8741-System sieht.

## Installation im Marketplace (Home Assistant ab 2026.11)
Dieses Repository-Paket ist für einen eigenen, öffentlichen GitHub-Quellcode-Ordner vorbereitet.
Es ist für das Repository `comelit-logos` vorbereitet und noch nicht im offiziellen Katalog gelistet. In Home Assistant
unter Einstellungen > Marketplace > Über Link hinzufügen die URL des eigenen öffentlichen
GitHub-Repositories eintragen und die GitHub-Verbindung bestätigen. Das Projekt öffnen und
Installieren wählen. Nur selbst geprüfte Versionen freigeben, automatische Updates deaktivieren.
Bei einem Update ggf. den in Reparaturen angebotenen Neustart durchführen.

Die Zielversion ist Core 2026.12.3. Das Mindestversionsfeld im hacs.json ist konservativ gesetzt;
es ist kein Nachweis eines erfolgreichen Tests unter dieser Version. GitHub-Releases müssen
mit der Version in manifest.json übereinstimmen (erstes Release: 0.1.0).

**Wichtig:** Das Repository ist eine inoffizielle, experimentelle Integration, nicht von
Comelit freigegeben. Die ursprüngliche Software nutzt eine Community-API mit App-Client-ID.
Vor einer öffentlichen Veröffentlichung Nutzungsbedingungen und Herstellerantwort beachten.
Keine Kontodaten, Diagnoseexporte, Backups oder private Referenzarchive hochladen.

## Manuelle Installation (ohne Marketplace)
1. Vollständiges Home-Assistant-Backup anlegen.
2. Den Ordner `custom_components/comelit_logos` aus dieser ZIP in das
   Home-Assistant-Konfigurationsverzeichnis kopieren, in dem `configuration.yaml` liegt.
   Existiert `custom_components` bereits, nur den neuen Unterordner hineinkopieren.
   Keine vorhandenen Integrationen überschreiben.
3. Home Assistant neu starten.
4. In der Home-Assistant-App: Einstellungen > Geräte & Dienste > Integration hinzufügen
   > Comelit LOGOS. Dort einmal die Daten des eigenen Comelit-Kontos eingeben.
5. Nach erfolgreicher Abfrage: Integration öffnen > Drei-Punkte-Menü des Eintrags >
   Diagnosedaten herunterladen. Alternativ Entwicklerwerkzeuge > Zustände >
   nach `comelit_logos_testergebnis` suchen. Sensorwert = Zahl der gefundenen Endpunkte.
6. Die heruntergeladene Diagnosedatei vor dem Weitergeben selbst prüfen.
   Nur die drei Anzahlen und gegebenenfalls die anonymisierten Endpunkte teilen.

## Ergebnis
- `endpoint_count`: Anzahl der von der Cloud gemeldeten Endpunkte (nicht zwingend physische Geräte).
- `camera_count`: Endpunkte mit RTCSessionController (Video-Signalisierung).
- `power_count`: Endpunkte mit PowerController (Türöffner oder Relais).
- `doorbell_count`: Endpunkte mit DoorbellEventSource (gemeldete Klingelfähigkeit).
- `endpoints`: nummerierte Endpunkte, bekannte Fähigkeits- und Kategorienamen, Anzahl weiterer.
- `checked_at_utc`: Zeitpunkt der einmaligen Abfrage.

Die Fähigkeiten sind Angaben des Servers. Sie beweisen nicht, dass die tatsächliche
Videoübertragung, Türöffnung oder Ereigniszustellung funktioniert. Die Werte werden
nicht automatisch aktualisiert. Für einen neuen Test den Eintrag entfernen und neu hinzufügen.

## Sicherheitsgrenzen
- Ausschließlich drei fest erlaubte HTTPS-Anfragen an `api.comelitgroup.com`:
  Anmeldung (POST), Token-Austausch (POST), Geräteerkennung (GET).
- TLS-Zertifikatsprüfung aktiv; keine Weiterleitung, keine Umgebungsproxies, kein STUN.
- Das Anmeldeverfahren stammt aus dem MIT-lizenzierten Community-Projekt.
  Es nutzt dessen App-Client-ID und den Scope `all`; der Token ist daher nicht auf Lesezugriffe
  beschränkt. Nur der hier enthaltene Code ist auf Anmeldung und Abfrage beschränkt.
  Keine Herstellerfreigabe. Ein Token kann beim Hersteller bis zu seinem Ablauf gültig bleiben.
- Die Integration schreibt keine E-Mail-Adresse, kein Passwort und keinen Token in den
  ConfigEntry, keine Dateien mit Zugangsdaten, keine Cloud-Rohantworten und keine Gerätenamen/IDs.
  Die normale Home-Assistant-Oberfläche und die Laufzeitumgebung verarbeiten die Zugangsdaten
  beim Login trotzdem. Drittcode, Debug-Instrumentierung oder ein kompromittiertes HA
  können sie möglicherweise einsehen. Keine Garantie über das Logging anderer Komponenten.
- Kein Code für Video, Türöffner, Klingelempfang, Tracking, Hintergrundabfragen oder Updates.
- Keine zusätzlichen Paketinstallationen (aiohttp und Schema-Bibliothek von Home Assistant).
- Eigener Integrationsname und Domain: `comelit_logos`.
- Keine automatische Aktualisierung. Es bleibt dennoch eine Custom Integration mit den
  Rechten des HA-Prozesses, nicht ein isolierter Prozess. Keine unabhängige Sicherheitsprüfung.

## Teststand
Ziel: aktuelle Home-Assistant-Versionen, insbesondere 2026.10 und neuer.
Probatio wird verwendet, mit einem Fallback auf voluptuous für ältere Versionen.
Eine konkrete Mindestversion wurde nicht auf einer laufenden HA-Instanz überprüft.
Offline getestet: API-Anfragen mit simulierten Antworten, Ergebnisfilter,
Fehlerfälle und Ablehnung von Steuerbefehlen.
Nicht getestet: echter Comelit-Account, LS8741, Start/Integration in einer realen HA-Instanz.

## Deinstallation
In Geräte & Dienste den Eintrag Comelit LOGOS entfernen. Dann nur
`custom_components/comelit_logos` löschen und HA neu starten.
Der alte anonymisierte Sensorwert kann entsprechend der Recorder-Aufbewahrung
in der HA-Historie verbleiben.

## Herkunft und Lizenz
Das Anmeldeverfahren wurde aus Comelit Intercom 0.3.5 angepasst.
Upstream: https://github.com/Dujonkev/home_assistant_comelit_intercom
Original: https://github.com/jorgefspereira/home_assistant_comelit_intercom
Copyright (c) 2026 Jorge Pereira. MIT-Lizenz in `custom_components/comelit_logos/LICENSE`.
Diese Testversion ist unabhängig und wird weder vom Hersteller noch von den
ursprünglichen Projektbetreuern unterstützt. Vor dem ersten Release wurden Anzeigename und interne Domain dauerhaft auf Comelit LOGOS /
`comelit_logos` vereinheitlicht. Die Version bleibt 0.1.0; die API-Testlogik ist unverändert.
Dieses Paket setzt voraus, dass die alte Test-Domain noch nicht installiert wurde.
