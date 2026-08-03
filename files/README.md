# Site-Structure – Ordner für Content-(KI)-Seiten

Diese Ordnerstruktur bündelt die Arbeitsdateien (Screenshots, Text-Inventare, Copy)
für alle Seiten des Sitemap-Entwurfs (`HNPM_Sitemap_v2_01072026.html`), die mit
**„Content (KI)"** gekennzeichnet sind (`type: 'content'`). Facts-Seiten
(„Nicht KI Generiert") sind bewusst **nicht** enthalten.

**Gruppierungslogik** (wie im Beispiel `Anwendungen/` vorgegeben):
- **Template-Ordner**, wenn mehrere Seiten dasselbe Layout teilen → Inhalt wird einmal je Template erfasst.
- **Einzel-Ordner**, wenn eine Seite ein eigenständiges Layout hat (Tools, Formulare, Spezialseiten).

## Ordner → Sitemap-Seiten

### Startseite/  *(einzelne Seite)*
- Startseite `/`

### Anwendungen/  *(bereits angelegt)*
- `Übersichtsseite/` → Anwendungen (Übersicht) + Cluster: Analytik & Diagnostik, Chemie/Pharma/Biotech, Maschinen- & Anlagenbau, Weitere Anwendungen
- `Detailseite/` → die Detailseiten der Cluster

### Produkte_Technologien/
- `Familien-Übersicht/` *(Template)* → Produkte & Technologien, Dosierpumpen, Komponenten, Komplette Dosiersysteme
- `Produktdetailseite/` *(Template)* → alle Dosierpumpen-Baureihen (Niederdruck, Modular, Hochleistung, Magnetisch-hermetisch, Hermetisch-inert) + Komponenten (Filter & Sensoren, Manifolds, Mischer, Steuerungen, Ergänzungsmodule)
- `Grundlagen-Seite/` *(Template)* → Technische Grundlagen, Mikrozahnring-Prinzip, Medien- & Materialhinweise
- `Pumpenfinder/` *(einzelne Seite – Tool)*
- `Auswahlhilfe/` *(einzelne Seite – Auswahlhilfe & Berechnungen)*
- `Produktanfrage/` *(einzelne Seite – Formular)*

> Hinweis: Die Produkt-Detailseiten (`.../detail/`) und der Pumpenvergleich sind
> Facts-Seiten und daher hier nicht enthalten.

### OEM_Engineering/  *(jede Unterseite als eigener Ordner)*
- `Übersichtsseite/` → OEM & Engineering (Landing)
- `Warum-HNPM/` → Warum HNPM als OEM-Partner
- `Design-In-Prozess/` → Design-In-Prozess
- `Customizing/` → Customizing
- `Smarte-Baugruppen/` → Smarte Baugruppen & Komponenten
- `Machbarkeit-Prototyping/` → Machbarkeitsstudien (Feasibility) & Prototyping
- `Dokumentation-Qualitaet/` → Dokumentation, Qualität & regulatorisch relevante Nachweise
- `Serie-Lifecycle/` → Serienbegleitung & Lifecycle Support

### Unternehmen/
- `Übersichtsseite/` → Unternehmen (Landing)
- `Detailseite/` *(Template – Textseiten)* → Unternehmensprofil & Geschichte, Mission Statement, Qualitätsmanagement & CSR
- `Standorte/` *(einzelne Seite – Karte)*
- `Aktuelles-Presse/` *(einzelne Seite – News-Feed)*
- `Karriere/` *(einzelne Seite)*
