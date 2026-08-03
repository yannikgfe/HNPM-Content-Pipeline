# infos_from_content — Entwicklungsplan

Arbeitsdokument. Es legt fest, **was der Agent können muss**, bevor Code entsteht.
Wird nach der Umsetzung durch `doc.md` ersetzt (englisch, wie der Rest des Repos).

---

## 1. Auftrag

> Aus einem Verzeichnis mit Quelldokumenten die **enthaltenen Informationen** als
> Bulletpoints extrahieren, semantisch doppelte Informationen erkennen und
> verlustfrei zusammenführen, und das Ergebnis als **eine Markdown-Datei** ausgeben.

Es geht ausschließlich um **Informationen** — nicht um Ton, nicht um Struktur,
nicht um Formulierung. Der Agent ist die Wissensbasis für die Copywriting-Stufe:
er beantwortet „was wissen wir über dieses Thema, aus allem Material, ohne
Dopplungen und ohne Verlust".

### Nicht-Ziele

| Nicht | Warum |
|-------|-------|
| Keine Bewertung, Priorisierung oder Gewichtung der Infos | Das ist eine Entscheidung der Struktur-/Copystufe. |
| Keine Zuordnung zu Sections | Das macht `infer_structure` / die Copystufe. |
| Keine Web-Recherche | Nur was im gelieferten Material steht. Fremde Fakten auf einer HNPM-Seite sind ein Haftungsrisiko, kein Feature. |
| Keine Formulierungsarbeit | Der Merge-Schritt fasst zusammen, er textet nicht. |
| Keine Keyword-/SEO-Logik | Eigener Agent, falls gewünscht. |

### Einordnung in die Pipeline

```
Input/Content/*  ──► infos_from_content ──► infos.md ──┐
                                                       ├─► [ copywriting ]
design/content   ──► image_to_json / infer_structure ──┘        │
                     └─► structure.json                          ▼
                                                        Website_Content.md
```

Der Agent ist damit der **zweite Producer** für die Copystufe: `structure.json`
sagt *wo etwas hin soll*, `infos.md` sagt *was inhaltlich wahr ist*.

---

## 2. Ablauf

Vier Phasen. Phase 1 und 3 rufen das Modell, Phase 2 und 4 sind deterministisch
und laufen ohne API-Key.

```
Eingabeverzeichnis (z.B. Input/Content/)
        │
        │  ── Phase 1: EXTRAKTION ─────────── 1 LLM-Call je Dokument
        ▼
  je Dokument: Liste von Info-Bulletpoints
        │      → infos/<stem>.json                (Zwischenartefakt, reviewbar)
        │
        │  ── Phase 2: DEDUPLIZIERUNG ─────── kein LLM, deterministisch
        ▼
  alle Infos → Embeddings → Cosinus-Ähnlichkeit
  Paare ≥ SIMILARITY_THRESHOLD → Cluster
        │      → clusters.json                    (Zwischenartefakt, reviewbar)
        │
        │  ── Phase 3: MERGE ──────────────── 1 LLM-Call je Cluster (>1 Element)
        ▼
  je Cluster: ein Bulletpoint, der alle Fakten des Clusters enthält
  Singletons: unverändert übernommen, kein Call
        │      → merged.json                      (Zwischenartefakt, reviewbar)
        │
        │  ── Phase 4: RENDERING ──────────── kein LLM, reines Formatieren
        ▼
      infos.md                                    (das Ergebnis)
```

**Phase 4 ruft bewusst kein Modell.** Ein abschließender „schreib das schön
zusammen"-Call wäre genau die Stelle, an der Informationen still verloren gehen.
Das Markdown wird aus `merged.json` gerendert — was in der JSON steht, steht in
der `.md`.

### Eingabe

Ein Verzeichnis, **nicht rekursiv** gelesen: nur die Dateien direkt darin, mit
einem unterstützten Format. Unterordner werden ignoriert.

Das ist die Umsetzung der Entscheidung, Keywords in einen eigenen Unterordner
unter `Input/` zu legen: Keywords sind formal Dateien, inhaltlich aber keine
Informationsquelle — eine Keyword-Liste würde sonst als 51 „Infos" im Ergebnis
landen. Die Trennung passiert damit im Dateisystem statt über ein
Ausschlussmuster in der Konfiguration, was ohne Code auskommt und beim Blick in
den Ordner sofort sichtbar ist.

```
Input/
├── Content/     ← das ist der Eingabeordner des Agenten
│   └── HNPM_OEM_Seite.md
└── Keywords/    ← liegt daneben, nicht darin
    └── keywords.md
```

### Phase 1 — Extraktion, im Detail

- Ein Call **pro Dokument**, nicht pro Verzeichnis: kleiner Kontext, keine
  Vermischung, ein defektes Dokument reißt nicht den ganzen Lauf mit.
- Temperatur **0.0** (Prinzip 11: Extraktion ist keine kreative Aufgabe).
- Die Aufgabe ist **Ton abziehen, Information behalten** — keine Zerlegung, keine
  Umstrukturierung, keine Verdichtung. Was das Dokument als eine Aussage
  transportiert, bleibt ein Bulletpoint.
- Prompt-Regeln, die den Kern der Arbeit ausmachen:
  - **Der Ton fällt weg, der Inhalt nicht.** Werbesprache, Superlative,
    Adressierung des Lesers, rhetorische Rahmung, Spannungsbögen und
    Call-to-Actions gehören zum Ton. Was danach übrig bleibt, ist die Information.
  - **Nicht zerlegen und nicht zusammenfassen.** Enthält eine Aussage drei
    Fakten, bleibt sie ein Punkt mit drei Fakten. Der Agent entscheidet nicht,
    was zusammengehört — das würde bereits Struktur bedeuten.
  - **Nichts erfinden, nichts interpretieren, nichts weglassen.** Zahlen,
    Einheiten, Eigennamen, Bedingungen und Einschränkungen wörtlich übernehmen.
  - **Keine Meta-Aussagen** über das Dokument („der Text beschreibt …").
  - **Navigation, Footer, Boilerplate ignorieren** — konfigurierbar, aber
    per Default keine Menüpunkte als „Information".
  - Sprache des Quellmaterials beibehalten (Deutsch bleibt Deutsch).

> **Folge für Phase 2, bewusst in Kauf genommen:** Ähnlichkeit wird auf ganzen
> Bulletpoints gemessen. Zwei Punkte, die sich nur in einem von drei Fakten
> überschneiden, landen unter dem Schwellwert und bleiben beide stehen — die
> Dopplung überlebt dann *innerhalb* der Punkte. Das ist der Preis dafür, die
> Informationen so zu lassen, wie das Dokument sie transportiert, und der
> harmlosere Fehler: eine überlebende Dopplung ist sichtbar und beim Texten
> korrigierbar, eine fälschlich verschmolzene Information ist weg. Der
> Merge-Prompt in Phase 3 muss deshalb auch **teilweise** überlappende Punkte
> verlustfrei vereinen, nicht nur deckungsgleiche.
- Ausgabe: ein ` ```json `-Block mit einem Array von Objekten
  `{"text": …, "source_section": …}`. Die IDs vergibt Python, nicht das Modell.

### Phase 2 — Deduplizierung, im Detail

- **Embeddings lokal** über `sentence-transformers`, Default-Modell
  `paraphrase-multilingual-mpnet-base-v2` — multilingual (das Material ist
  deutsch) und genau auf Paraphrasen-Ähnlichkeit trainiert.
- Vektoren normalisiert, Ähnlichkeit = Cosinus.
- Alle Paare über dem Schwellwert bilden Kanten; **Zusammenhangskomponenten**
  (Union-Find) sind die Cluster.
- **Bekanntes Risiko dieser Wahl:** Ähnlichkeit ist nicht transitiv. A~B und B~C
  ohne A~C hängt trotzdem in einem Cluster. Gegenmaßnahmen:
  `MAX_CLUSTER_SIZE` als harte Obergrenze (darüber wird der Cluster nicht
  gemerged, sondern im Report als Auffälligkeit markiert), und `clusters.json`
  enthält die Paar-Ähnlichkeiten, damit der Schwellwert überhaupt kalibrierbar
  ist.
- Ein Cluster darf Infos **aus demselben Dokument** enthalten — Dopplungen
  innerhalb eines Dokuments sind genauso Dopplungen.
- Deterministisch: gleicher Input, gleiches Modell, gleicher Schwellwert →
  identische Cluster. Deshalb gehört diese Phase nicht ins LLM.

### Phase 3 — Merge, im Detail

- **Ein Call je Cluster** mit mehr als einem Element. Cluster der Größe 1 werden
  ohne Call durchgereicht — das ist der Normalfall und kostet damit nichts.
- Temperatur **0.0**.
- Prompt-Regeln:
  - **Verlustfrei.** Jede Tatsache aus jedem Eingabepunkt muss im Ergebnis
    stehen. Im Zweifel länger statt kürzer.
  - **Keine neuen Fakten.** Nichts ergänzen, was in keinem Eingabepunkt steht.
  - **Widersprüche werden nicht aufgelöst, sondern benannt.** Wenn zwei
    Dokumente unterschiedliche Zahlen nennen, erscheinen beide, mit Quelle.
  - **Nicht als „Info A und Info B" verketten**, sondern zu einer Aussage
    verschmelzen — sonst hätten wir die Dopplung nur umformatiert.
- Ausgabe: ein ` ```json `-Block mit `{"text": …}`. Die Herkunfts-IDs hängt
  Python an, nicht das Modell.
- Ein fehlgeschlagener Cluster-Merge darf **nicht** den Lauf abbrechen: der
  Cluster wird ungemerged (alle Punkte einzeln) übernommen und in der Ausgabe
  markiert. Informationsverlust ist der schlimmere Fehler.

### Phase 4 — Rendering, im Detail

`infos.md`, Reihenfolge = erstes Auftreten (stabil, diffbar):

```markdown
# Informationen aus <Verzeichnisname>

Quellen: 3 Dokumente · 84 Infos extrahiert · 12 zusammengeführt · 71 im Ergebnis

- HNPM integriert präzise Mikropumpen von der Machbarkeitsprüfung bis zur Serie. `[HNPM_OEM_Seite.md]`
- Die Dosiergenauigkeit ist für Analysegeräte das entscheidende Kriterium. `[HNPM_OEM_Seite.md, Notes.md]`
```

Die Quellenangabe pro Punkt ist nicht Kosmetik: sie ist der Grund, warum die
Copystufe der Datei trauen kann, und der einzige Weg, eine Aussage im
Rohmaterial wiederzufinden.

---

## 3. Artefakte

Alles unter `$OUTPUT_DIR/<verzeichnisname>/` (Default; `-o` überschreibt):

| Datei | Phase | Zweck |
|-------|-------|-------|
| `infos/<stem>.json` | 1 | Extraktion je Dokument. Der Ort, an dem man prüft, ob der Extraktions-Prompt taugt. |
| `clusters.json` | 2 | Cluster + Paar-Ähnlichkeiten. Der Ort, an dem man den Schwellwert kalibriert. |
| `merged.json` | 3 | Endgültige Info-Liste mit Herkunft. Die eigentliche Maschinen-Schnittstelle. |
| `infos.md` | 4 | **Das Ergebnis.** |
| `infos.md.run.json` | — | Provenienz: Modell, Tokens über alle Calls, Prompt-Fingerprint, Embedding-Modell, Schwellwert. |

Die Zwischenartefakte sind kein Debug-Ballast, sondern die Umsetzung von
Prinzip 8 innerhalb eines Agenten: jede Phase ist einzeln prüfbar, ohne die
teure vorherige Phase erneut zu bezahlen.

`pickle` bewusst **nicht**: nicht diffbar, nicht von Hand korrigierbar, an eine
Pandas-Version gebunden. Wenn wir in Phase 2 einen DataFrame wollen, bauen wir
ihn im Speicher aus der JSON.

---

## 4. Schema (`Code/core/schemas.py`)

Neu, in der bestehenden Datei — Prinzip 5, ein Ort für jedes Schema:

```
InfoItem        id, text, source_document, source_section?
DocumentInfos   source_document, infos[]              → infos/<stem>.json
InfoCluster     cluster_id, member_ids[], max_similarity, merged?
MergedInfo      id, text, source_ids[], source_documents[], merged: bool
InfoSet         MergedInfo[]                          → merged.json
```

Dazu `parse_extracted_infos(json_text)` und `parse_merged_info(json_text)` als
Validierung der Modellausgabe, analog zu `parse_blueprint`.

**Kein Eintrag in `Code/prompts/shared/`**: das Schema hat genau einen Producer.
Der Shared-Ordner ist für Artefakte mit mehreren Erzeugern (der Grund, warum es
ihn gibt, war die Blueprint-Drift). Sobald ein zweiter Agent Infos produziert,
zieht es dorthin um.

---

## 5. Konfiguration (`settings.py`)

| Name | Default | Wirkung |
|------|---------|---------|
| `MODEL` | Opus, 16 000 tok, **temp 0.0** | Extraktion und Merge sind Extraktionsaufgaben. |
| `SUPPORTED_FORMATS` | `.md .markdown .txt` | Wie `infer_structure`. |
| `MAX_DOCUMENT_BYTES` | 1 MB | Je Datei. |
| `MAX_DOCUMENTS` | 50 | Kostendeckel: die Zahl der Calls folgt aus der Zahl der Dateien. |
| `SIMILARITY_THRESHOLD` | **0.80** | *Der* Stellhebel. Muss an echtem Material kalibriert werden — siehe §8. |
| `MAX_CLUSTER_SIZE` | 8 | Schutz gegen Ketten-Drift. |
| `EMBEDDING_MODEL` | `paraphrase-multilingual-mpnet-base-v2` | Multilingual und auf Paraphrasen-Ähnlichkeit trainiert. Über Env überschreibbar. |
| `MERGE_MAX_WORKERS` | 4 | Cluster-Merges laufen parallel; deckelt gleichzeitige API-Last. |
| `EXTRACT_MAX_WORKERS` | 4 | Dito für Phase 1. |

Der Schwellwert gehört in `settings.py` **und** in `clusters.json` — sonst ist
später nicht mehr feststellbar, mit welcher Einstellung ein Ergebnis entstand.

---

## 6. Was im `core` dazukommt

| Wo | Was | Warum dort |
|----|-----|------------|
| `core/embeddings.py` (neu) | `embed(texts)`, `cluster(texts, threshold, max_size)` | **Das einzige Modul, das `sentence_transformers` importiert** — dieselbe Regel wie „nur `client.py` importiert `anthropic"` (Prinzip 6). Modell wird einmal je Prozess geladen und gecacht. |
| `core/artifacts.py` | `validate_input_dir(...)`, `list_inputs(dir, formats)` — **nicht rekursiv**, sortiert | Filesystem-Zugriff gehört ausschließlich hierher. Sortiert, weil die Reihenfolge der Dateien die Reihenfolge in `infos.md` bestimmt und ein Lauf reproduzierbar sein muss. |
| `core/base.py` | `IOSpec.input_kind: "file" \| "directory"` (Default `"file"`) | Ohne das kann kein generischer Aufrufer wissen, dass hier ein Ordner erwartet wird. |
| `Code/api/app.py` | Validierung verzweigt auf `input_kind` | Sonst lehnt die API jeden Verzeichnis-Input mit „Not a file" ab, bevor der Agent überhaupt startet. |
| `core/settings.py` | `HNPM_EMBEDDING_MODEL`, `HNPM_MODEL_CACHE_DIR` | Der einzige Ort, der die Umgebung liest. |

Das Clustering liegt bewusst im `core` und nicht im Agenten: es ist generische
Infrastruktur ohne Bezug zu diesem einen Auftrag, und der Agent soll aus
`agent.py`, `settings.py` und `prompts/` bestehen (§5 der Architektur).

---

## 7. Verhältnis zur Architektur

Zwei Einordnungen und **ein** echter Preis. Alle drei gehören in `doc.md`, sonst
werden sie in sechs Monaten neu diskutiert.

**(a) Prinzip 17 — kein Konflikt.**
Gemeint ist ein *agentischer* Loop: ein Agent, der wiederholt aufgerufen wird
und dessen Kontrollfluss das Modell bestimmt. Den gibt es hier nicht. Die Zahl
der Calls folgt deterministisch aus den Daten — so viele Dokumente, so viele
Cluster —, kein Planner, keine Reflexion, kein Modell entscheidet, was als
Nächstes passiert. Vor dem ersten Call steht fest, wie viele es werden.

**(b) Prinzip 3 — kein Konflikt.**
Ein Agent, ein Job („Informationen aus einem Korpus konsolidieren"), mehrere
Werkzeuge auf dem Weg dorthin: Extraktion, Embedding, Merge, Rendering. Dass ein
Agent mehrere Werkzeuge benutzt, macht ihn nicht zu mehreren Agenten. Damit ist
§8.2 entschieden: **ein Agent**.

> Begriffsschärfung fürs `doc.md`: Diese Werkzeuge sind **nicht
> modellaufrufbar**. Es gibt keine `tool_use`-Blöcke, das Modell fordert keines
> von ihnen an — Python orchestriert sie. Das ist wichtig, weil
> `ARCHITECTURE.md` §10 den Namen `core/tools.py` für echte, modellaufrufbare
> Tools freihält. Was hier entsteht, ist `core/embeddings.py`: eine Fähigkeit
> des Agenten, kein Tool im Sinne der Messages API.

**(c) Prinzip 13 — der reale Preis.**
Semantische Ähnlichkeit ohne LLM braucht Vektoren, und die gibt es nicht ohne
neue Abhängigkeit. Das ist ein echtes Requirement, also gerechtfertigt.

`sentence-transformers` zieht `torch` nach: das Image wächst um grob 1–2 GB, und
die Modellgewichte (~1,1 GB für `paraphrase-multilingual-mpnet-base-v2`) müssen
**beim Build** geladen werden — ein Download zur Laufzeit im Container ist keine
Option. Konsequenzen: Modell-Cache über eine Env-Variable, ein Build-Schritt,
der das Modell vorlädt, und ein sauberer Fehler statt eines Hängers, wenn das
Modell fehlt.

Das ist es wert, weil dafür kein zweiter Anbieter Quellmaterial zu sehen bekommt
und kein zweiter API-Key verwaltet werden muss. **Weitere neue Abhängigkeiten:
keine** — insbesondere kein `pandas` (§3) und kein `scikit-learn`; Union-Find
und Cosinus sind ein Dutzend Zeilen gegen `numpy`, das mit `torch` ohnehin
mitkommt. Jede weitere Installation braucht ein eigenes Requirement.

---

## 8. Offene Entscheidungen

Ein Punkt, und er blockiert den Start nicht.

1. **Schwellwert-Kalibrierung.** 0.80 ist ein Startwert, kein Ergebnis. Vorschlag:
   Phase 1 einmal auf `Input/Content/` laufen lassen, dann ein Notebook, das die
   Cluster für 0.70 / 0.75 / 0.80 / 0.85 / 0.90 nebeneinander zeigt. Der Wert
   wird an echtem Material entschieden, nicht am Schreibtisch.

### Entschieden

| Frage | Entscheidung |
|-------|--------------|
| Ein Agent oder zwei | Ein Agent, mehrere Werkzeuge (§7b). |
| Keywords im Eingabeordner | Eigener Unterordner unter `Input/`, Verzeichnis wird nicht rekursiv gelesen (§2, Eingabe). |
| Gliederung von `infos.md` | **Flache Liste, Reihenfolge des ersten Auftretens.** Keine Überschriften je Quelldokument (bricht bei zusammengeführten Punkten, die zu mehreren gehören), keine thematische Gruppierung (wäre Struktur-Arbeit und damit ein Nicht-Ziel aus §1). |
| Embedding-Backend | Lokal, `sentence-transformers`, `paraphrase-multilingual-mpnet-base-v2` (§5, §7c). |
| Merge-Taktung | Ein Call je Cluster (§2, Phase 3). |

---

## 9. Umsetzungsreihenfolge

Jeder Schritt ist für sich lauffähig und prüfbar.

| # | Schritt | Fertig, wenn |
|---|---------|--------------|
| 1 | `core`-Erweiterungen: `validate_input_dir`, `list_inputs`, `IOSpec.input_kind`, API-Verzweigung | `pytest` grün, bestehende Agenten unverändert |
| 2 | Schemas + `parse_*`-Funktionen in `core/schemas.py` | Unit-Tests für gültige/ungültige Modellausgaben |
| 3 | Agent-Gerüst: `agent.py`, `settings.py`, `__init__.py`, `__main__.py`, `IO` | `python main.py list` zeigt den Agenten, Contract-Test greift |
| 4 | **Phase 1** end-to-end: Prompts + Extraktion + `infos/*.json` | Lauf auf `Input/Content/` liefert plausible Bulletpoints |
| 5 | Prompt-Iteration an echtem Material | Ton ist weg, Information vollständig, nichts zerlegt oder verdichtet, keine Boilerplate |
| 6 | `core/embeddings.py` + **Phase 2** + `clusters.json` | Cluster ohne API-Key reproduzierbar |
| 7 | Schwellwert kalibrieren (§8.1) | Ein begründeter Default in `settings.py` |
| 8 | **Phase 3**: Merge-Prompt, Parallelisierung, Fehlertoleranz | Ein absichtlich fehlschlagender Cluster bricht den Lauf nicht ab |
| 9 | **Phase 4**: Rendering + Provenienz über alle Calls | `infos.md` vollständig, `run.json` mit Gesamttokens |
| 10 | `doc.md` (englisch, was · wie · **warum** · Grenzen), ARCHITECTURE.md §5-Tabelle ergänzen | — |

Nach Schritt 4 lohnt der erste gemeinsame Blick: die Qualität des
Extraktions-Prompts entscheidet über alles Nachfolgende.

---

## 10. Tests (ohne API-Key, unter einer Sekunde)

| Datei | Deckt ab |
|-------|----------|
| `test_artifacts.py` (erweitert) | Verzeichnis-Validierung: leer, unbekannte Formate, zu viele Dateien, Datei statt Ordner |
| `test_schemas.py` (erweitert) | Info-Schemas, erfundene Keys, fehlende Felder, kaputtes JSON |
| `test_embeddings.py` (neu) | Clustering gegen eine **Stub-Embedding-Funktion**: bekannte Vektoren → bekannte Cluster; Schwellwertgrenzen; `MAX_CLUSTER_SIZE`; Determinismus. Lädt kein echtes Modell. |
| `test_agents.py` | Greift automatisch — Contract und Prompt-Rendering |
| `test_infos_from_content.py` (neu) | Phase 4 als reine Funktion: `merged.json` → erwartetes Markdown |

Der Stub in `test_embeddings.py` ist der Grund, warum `embed()` und `cluster()`
getrennte Funktionen sind: das Clustering ist die Logik mit Fehlerpotenzial, das
Modell nur der Vektorlieferant.

---

## 11. Bekannte Grenzen ab Tag 1

- **Der Schwellwert ist eine Stellschraube, keine Wahrheit.** Zu hoch: Dopplungen
  bleiben stehen. Zu niedrig: verschiedene Infos werden verschmolzen — der
  teurere Fehler, weil er Information zerstört statt sie zu wiederholen. Im
  Zweifel höher ansetzen.
- **Ähnlichkeit ist nicht transitiv** (§2, Phase 2). `MAX_CLUSTER_SIZE` begrenzt
  den Schaden, beseitigt ihn nicht.
- **Teilüberschneidungen werden nicht erkannt.** Weil die Bulletpoints nicht
  atomar sind, misst Phase 2 die Ähnlichkeit ganzer Punkte. Ein Fakt, der in
  zwei sonst verschiedenen Punkten steckt, bleibt doppelt. Bewusste
  Entscheidung, begründet in §2, Phase 1.
- **„Ton" ist eine Bewertung, keine Messgröße.** Wo die Grenze zwischen
  Werbesprache und Aussage verläuft, entscheidet das Modell. Die
  Extraktionsartefakte je Dokument sind der Ort, an dem man das kontrolliert.
- **„Verlustfrei" ist eine Prompt-Regel, keine Garantie.** Maschinell prüfbar
  wäre nur die Herkunft, nicht der Inhalt. `merged.json` behält deshalb die
  Quell-IDs, damit jeder Merge gegen seine Eingaben lesbar bleibt.
- **Nur Text.** Keine PDFs, keine Bilder, keine `.docx` — obwohl in `files/`
  eine liegt. Konvertierung ist ein eigener Schritt.
- **Kosten skalieren mit dem Material**: N Dokumente + M Cluster Calls.
  `MAX_DOCUMENTS` ist der einzige harte Deckel.
- **Kein Überschreibschutz**, wie bei allen Agenten.
