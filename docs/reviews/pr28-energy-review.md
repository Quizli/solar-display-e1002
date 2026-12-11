# PR #28: Redaktion und technische Prüfung der Energievergleiche

Prüfdatum: 11. Dezember 2026. Geprüfter Ausgangsstand:
`ed79911f648b0647b9db60325c42ea7ebffc3ed0`, verglichen mit
`main` bei `542a6585436f67ae2a1bee1d45098e6fea72cde5`.

## Ergebnis und Umfang

Alle **76 Konzepte mit 190 Textvarianten** wurden einzeln geprüft: 152 reguläre
Vorlagen und 38 Singularvorlagen. Gegenüber dem ursprünglichen PR wurden
**129 Texte korrigiert und 61 unverändert akzeptiert**. Die vollständigen
Original- und Ersatztexte mit individuellem Entscheid stehen in
[pr28-energy-variants.json](pr28-energy-variants.json). Dort gibt es genau einen
Eintrag je Konzept, Variantengruppe und Variantennummer.

Die numerischen Faktoren, IDs, Familien, Berechnungstypen, Zulassungsschwellen,
Legacy-Zuordnungen und Variantenanzahlen bleiben unverändert. Eine schon vorher
vorhandene sachliche Ungenauigkeit in `battery_equivalent.basis` wurde berichtigt:
rund 15,8 kWh entsprechen der angegebenen nutzbaren Energie der Reserva 15.8,
nicht ihrer nominalen Energie. Der bestehende Vergleichsfaktor **15.795 kWh**
bleibt unverändert; die öffentliche Spezifikation nennt gerundet 15,79 kWh
nutzbare und 16,71 kWh nominale Energie.

Zusätzlich wurde ein tatsächliches Umbruchproblem in `editorial.wrap()`
behoben: Zahl und zugehörige Einheit werden nicht mehr auf zwei Zeilen verteilt.
Der Produktionsrenderer, seine SVG-Vorlage, Schriftgrösse und Bildschirmmasse
bleiben unverändert. Es gibt keine Änderung an Datenbank, Messwerten,
Auswahllogik oder Deployment-Konfiguration.

## Redaktionelle Befunde

### Heute und gestern

Im ursprünglichen PR enthielten **100 von 190 Vorlagen kein `{when}`**. Alle
finalen Vorlagen enthalten den Platzhalter in einem grammatisch passenden
Satzteil, beispielsweise «von {when}» oder «Das Dach hat {when} …». Damit bleibt
die Referenz sowohl mit `heute` als auch mit `gestern` sichtbar.

Beide Werte werden von der Kandidaten-/Renderer-API unterstützt und wurden
explizit getestet. Das ist kein Nachweis, dass der produktive Auswahlpfad jede
dieser Varianten am Morgen tatsächlich für gestern auswählt. Geändert wird
der sichtbare Bezug im Text, nicht der Auswahlzeitpunkt.

### Schweizer Hochdeutsch, Vielfalt und Singular

Geprüft wurden Schreibweise ohne ß, Satzbau, Kasus, übliche Begriffe wie
Tumbler, Velo, Trottinett und Lift sowie verständliche Gerätetätigkeiten.
Satzanfänge wechseln zwischen Gerät, Solarernte, Dachproduktion und Tätigkeit.
Kurze spielerische Bilder bleiben erhalten, etwa die ratternde Nähmaschine,
die Lavalampe und die Schulglocke. Wiederkehrende Einleitungen wurden dort
variiert, wo dies die Klarheit verbessert.

Numerische Singularformen wie «1 Waschgang» sind als kompakte Mengenschreibweise
nicht pauschal falsch. Für natürlichere Sätze verwenden die 38 expliziten
Singularvorlagen jetzt häufiger «einen Waschgang», «eine Ladung» und «einmal».
Die Auswahl der Singularvorlage bleibt an den tatsächlich angezeigten,
gerundeten Wert `count == "1"` gekoppelt.

Zwei echte Numerusprobleme betrafen Laufzeiten: «1 Stunde … wären» beim
Velogenerator und beim Kinovergleich. Die Ersatzsätze haben ein festes Subjekt
und bleiben deshalb mit einer oder mehreren Stunden, Tagen oder Jahren korrekt.
Der Speichervergleich verwendet «das {quantity}-Fache» statt einer Zählung
angeblicher Füllungen. Das funktioniert auch mit 0,5, 1,0 und 2,0.

### Physikalische Aussagen

Die Geräteleistungen und Energiebedarfe bleiben illustrative Annahmen aus dem
Katalog. Es wurde daraus kein Herstellerdatenblatt und keine Aussage über
tatsächlich erfolgte Nutzung gemacht. Bei den wissenschaftlichen und grossen
Vergleichen wurden die notwendigen Bedingungen ausdrücklich erhalten:

| Konzept | Bedingung im finalen Text |
| --- | --- |
| Velogenerator | 125 W elektrische Generatorleistung; keine Stoffwechselbilanz |
| Warmes Wasser | 20 K Erwärmung bzw. 20 auf 40 °C, ohne Verluste |
| Eisschmelze | Eis bei 0 °C, ohne Verluste |
| Tonne anheben | Eine Tonne, 100 m Hubhöhe, ohne Verluste |
| Wasser pumpen | 100 m Hubhöhe, 80 % Pumpenwirkungsgrad |
| AKW Gösgen | Vergleich bei Nennleistung, kein aktueller Betriebswert |
| LHC | Jahresmittel für LHC, Experimente und allgemeine Dienste |
| Windrad | 3-MW-Anlage bei voller Leistung, keine Windprognose |
| Auto beschleunigen | 1 t, von 0 auf 50 km/h, ideal ohne Verluste |
| Person anheben | 80 kg, 2’800 m, ideale mechanische Hubarbeit; kein Wanderverbrauch |
| Schokolade | Vergleich des Energieinhalts; keine Stromerzeugung aus Schokolade |
| Hausbatterie | Referenzenergie, keine tatsächlichen Füllungen oder Ladezyklen |

Die Warmwasser-, Schmelz-, Hub- und Beschleunigungsfaktoren wurden zusätzlich
aus den hinterlegten physikalischen Formeln nachgerechnet und mit Tests
abgesichert. Der LHC-Faktor entspricht weiterhin 600 GWh geteilt durch 8’760 h.

Geprüfte Primärquellen:

- [CERN: Large Hadron Collider](https://home.web.cern.ch/science/accelerators/large-hadron-collider/): rund 600 GWh pro Jahr für LHC, Experimente und allgemeine Dienste.
- [KKG: Technische Hauptdaten](https://www.kkg.ch/de/technik/technische-hauptdaten.html): 1’010 MW elektrische Nettonennleistung.
- [Fronius Reserva: Bedienungsanleitung](https://manuals.fronius.com/html/4204260564/de.html): Reserva 15.8 mit 15,79 kWh nutzbarer und 16,71 kWh nominaler Energie.

## Konkrete Beispiele der Ersatztexte

Die Platzhalter sind die tatsächlich vom Produktionscode unterstützten Felder.
Alle 190 endgültigen Vorlagen einschliesslich der 61 übernommenen stehen in
der separaten Auditdatei.

| Konzept / Variante | Finaler Text |
| --- | --- |
| Nähmaschine 2 | Die Nähmaschine könnte mit dem Solarstrom von {when} rund {duration} rattern. |
| Waschmaschine, Singular 1 | Das Dach hat {when} Energie für etwa einen Waschgang geliefert. |
| Beamer 2 | Die Solarernte von {when} würde für rund {duration} Kino auf der Leinwand reichen. |
| Velogenerator 1 | Ein Velogenerator müsste für den Solarstrom von {when} rund {duration} lang 125 W liefern. |
| Gösgen 2 | Die Solarernte von {when} entspricht rund {duration} Strom aus dem AKW Gösgen bei Nennleistung. |
| LHC 2 | Für den LHC, seine Experimente und allgemeinen Dienste würde die Solarernte von {when} im Jahresmittel rund {duration} reichen. |
| Person anheben 1 | Die Solarernte von {when} könnte eine 80-kg-Person verlustfrei rund {count} Mal 2’800 m anheben. |
| Batterie 2 | Eine Hausbatterie mit 15,8 kWh als Massstab: Die Solarernte von {when} beträgt rund das {quantity}-Fache. |

## Statische Prüfung und tatsächlich ausgeführte Tests

### Statisch und redaktionell geprüft

- Alle 190 Originaltexte und alle 190 finalen Texte, jeweils gegen Konzept,
  Berechnungsbasis und Platzhalter.
- Sprache, Vielfalt, Singular und Bedeutung der physikalischen Bedingungen.
- Vergleich aller Katalogmetadaten zwischen `main`, ursprünglichem PR und
  korrigierter Fassung. Einzige Ausnahme: die dokumentierte Beschreibung der
  Batterie-Referenz; keine numerische Änderung.
- Zeichenanzahl: ursprünglich zwölf, final sieben Vorlagen über 100 Zeichen.
  Es gibt bewusst keine pauschale 100-Zeichen-Grenze. Entscheidend sind die
  tatsächlich eingesetzten Werte und die resultierenden SVG-Zeilen.

### Ausgeführt

| Prüfung | Ergebnis |
| --- | --- |
| Ursprüngliche vollständige Testsuite | 226 Tests, ein Fehler durch alte wörtliche Singular-Erwartung |
| Finale vollständige Testsuite | **233 Tests bestanden**, Exit-Code 0 |
| Produktionsformatter und vollständige SVG-Erzeugung | **3’788 Fälle**, alle 190 Vorlagen abgedeckt |
| Heute-/Gestern-Kontext | Beide Kontexte für jede Vorlage, kein fehlender Bezug |
| Singular-Rundung | 0,51 / 0,99 / 1 / 1,49 Einheiten ergeben Singular; 1,51 / 2 ergeben Plural |
| Numerische Grenzen | Kleine und grosse zugelassene Tagesenergien bis 300 kWh sowie Einheitenwechsel der Laufzeiten |
| Native SVG-Glyphenmessung | Alle 3’788 Fälle ohne horizontalen oder vertikalen Überlauf |
| Zahl-/Einheit-Umbruch | Vor Korrektur 41 getrennte Fälle in vier Varianten; final **null** |
| Vollständige Rasterbilder | Sechs breiteste unterschiedliche Vorlagen als 800 × 480 SVG und PNG erzeugt; breitesten Fall visuell geprüft |

Die neuen Tests isolieren jede Vorlage bei der Prüfung. Ein stilles Ausweichen
auf die zweite Variante kann dadurch keinen Fehler verdecken. Die bestehenden
Tests kontrollieren zusätzlich die tatsächlich gewählte bevorzugte Variante.
Der alte Singular-Test wurde mit konkreten richtigen Kasusformen aktualisiert,
nicht entfernt oder durch ein schwächeres Nicht-leer-Kriterium ersetzt.

### Gemessene SVG-Breiten

Die Kette war `energy_candidate()` → `render()`/`wrap()` →
`render_dashboard()` mit der echten SVG-Vorlage → native Glyphenmessung mit
**Inkscape 1.4**. Die originalen Textknoten wurden unverändert für eine
gebündelte Messung übernommen; die sechs ausgewählten vollständigen Dashboards
wurden zusätzlich rasterisiert.

In der Testumgebung wird die vorgesehene Schrift `Arial,Helvetica,sans-serif`
über Fontconfig auf **Liberation Sans Regular** aufgelöst. Die Schriftgrösse
bleibt 15 px. Jeder nicht leere Textknoten muss eine tatsächlich gemessene
Bounding Box liefern; fehlende Messergebnisse führen zum Fehler.

| Messgrösse | Ursprünglicher PR | Finale Fassung |
| --- | ---: | ---: |
| Maximal gemessene Glyphenbreite | 457,595 px | **445,166 px** |
| Maximal konservativ geschätzte Breite | 489,75 px | **489,25 px** |
| Zulässiges Umbruchlimit | 510 px | 510 px |
| Physischer Textbereich | 530 px | 530 px |
| Layoutfehler | 0 | 0 |

Der Textbereich liegt bei x=255 bis x=785 und y=325 bis y=395. Eine ausdrücklich
angegebene Toleranz von 0,5 px am linken Textanker berücksichtigt den normalen
optischen Überhang einzelner Glyphen. Der zuvor beobachtete Überhang betrug
0,022 px und liegt weit innerhalb des Abstands zum linken Trenner.

Die vollständig ausgeführte Messung inklusive Fallanzahl und maximaler Breite
je einzelner Vorlage steht kompakt in
[pr28-svg-validation.json](pr28-svg-validation.json).

### Nicht ausgeführt und Grenzen

- **Kein Test am physischen reTerminal E1002** und kein Nachweis des dortigen
  SenseCraft-Rasterizers oder seiner installierten Schriften.
- **Kein ausgeführter Chromium-Test.** Die sichtbare Chromium-Startdatei verwies
  auf eine fehlende Browserbinärdatei. Der normale Playwright-Download scheiterte
  an HTTP 403. Die dokumentierten Glyphenmessungen stammen vollständig von
  Inkscape, nicht von Chromium.
- Die geprüften Energiebeispiele bilden ein breites endliches Testgitter.
  Unbegrenzte Energiemengen bei `max_kwh=null` sind damit nicht bewiesen. Der
  vorhandene Renderer verweigert weiterhin nicht passend umbrechbare Texte.
- Die Veröffentlichung auf GitHub und das anschliessende NAS-Deployment sind
  separate Betriebsaktionen. Diese Testdokumentation behauptet kein erfolgtes
  Deployment und keine Änderung am sichtbaren Hardwaredisplay.

## Reproduzierbare Testfälle für Codex

```bash
python3 -m unittest discover -s tests -v
python3 -m unittest tests.test_energy_catalog_review -v
python3 scripts/check_energy_catalog_svg.py --engine inkscape --output-dir /tmp/pr28-svg
```

Inkscape ist eine reine Prüfabhängigkeit. Der produktive Python-Container braucht
keine neue Bibliothek. Das Messscript unterstützt optional `--engine chromium`,
wenn Playwright und eine funktionierende Chromium-Installation vorhanden sind.

Besonders aussagekräftige Regressionen:

1. `washing_machine`, 0,5 kWh, beide Singularvorlagen und beide Zeitbezüge:
   «einen Waschgang» bzw. «einmal Wäsche», keine Pluralform.
2. `projector`, 0,25 kWh, Variante 2: «1 Stunde» mit einem Satz, der keine
   pluralische Verbform verlangt.
3. `cycling_generator`, 0,125 kWh: «1 Stunde», elektrische Leistung 125 W und
   passender Satzbau. Dieselben Vorlagen auch mit längeren Laufzeiten prüfen.
4. `goesgen`, 25 kWh, Variante 2, gestern: «89 Millisekunden» bleibt vollständig
   auf einer Zeile; Variante 2 bleibt tatsächlich ausgewählt.
5. `lhc`, beide Vorlagen: «Experimente», «Dienste» und «Jahresmittel» bleiben
   erhalten; der Jahresenergie-Faktor bleibt 600 GWh.
6. `battery_equivalent`, 15,795 kWh: `quantity == "1,0"`, Vergleich mit dem
   1,0-Fachen, keine Behauptung einer tatsächlichen Speicherfüllung.
7. Alle 19 Nutzungskonzepte um die Rundungsgrenze 1,49/1,51 Einheiten: Singular
   und Plural werden passend zum angezeigten Zählwert gewählt.
8. Alle 190 Vorlagen: bekannte Platzhalter, sichtbarer Zeitbezug, maximal zwei
   SVG-Zeilen, vollständige unveränderte Textübernahme und zusammenbleibende
   Zahlen mit ihren Einheiten.
