# Brukerhandbok - Rede

**Rede** er en norsk analytisk tjeneste for boligkjøpsanalyse som hjelper deg med å evaluere økonomiske konsekvenser av eiendomskjøp.

## Kom i gang

### Installasjon

1. **Klone eller last ned prosjektet**
   ```bash
   git clone <repository-url>
   cd rede
   ```

2. **Installer avhengigheter**
   ```bash
   pip install -r requirements.txt
   ```

3. **Start applikasjonen**
   ```bash
   python main.py
   ```

### Første gangs oppsett

Når du starter Rede for første gang, vil systemet guide deg gjennom:

1. **Personlig informasjon**
   - Navn
   - Brutto årsinntekt
   - Skatteprosent
   - Tilgjengelig egenkapital

2. **Økonomiske opplysninger**
   - Eksisterende lån (studielån, andre lån)
   - Månedlige faste kostnader
   - Variable utgifter

## Hovedfunksjonalitet

### 1. Personlig økonomi

Rede håndterer kompleks økonomimodellering med:
- **Inntektsberegninger**: Automatisk beregning av netto inntekt basert på brutto og skatt
- **Kostnadsfordeling**: Fleksibel fordeling av kostnader mellom personer
- **Låneberegninger**: Presise PMT-beregninger basert på Excel-funksjoner

### 2. Boligobjekt-database

Administrer potensielle kjøpsobjekter med:
- **Prisestimater**: Laveste og høyeste forventet pris
- **Eierform**: Selveier vs. ikke-selveier (påvirker dokumentavgift)
- **Oppussingsbehov**: Estimerte renoveringskostnader
- **Personlig vurdering**: Score 1-10 og kommentarer

### 3. Scenario-analyse

Rede's kjernefeature - sammenlign flere kjøpsscenarier:

#### Scenario 0 - Prisantydning
Basert på meglers prisantydning uten avvik.

#### Scenario 1 - Markedsvariasjoner
Inkluderer potensielle avvik fra prisantydning (over/under takst).

#### Scenario 2 - Stresstest
Høyere kjøpspris for å teste økonomisk tåleevne.

### 4. Kostnadsstruktur

#### Faste månedlige kostnader:
- Strøm, internett/TV, forsikringer
- Dagligvarer, transport
- Felleskostnader (for nye bolig)
- Studielån og andre eksisterende lån

#### Variable årlige kostnader:
- Restaurant, reise, underholdning
- Hobby, helse, klær
- Gaver, abonnementer, sport

### 5. Låne- og finansieringsanalyse

#### PMT-beregninger
Rede bruker nøyaktige PMT-funksjoner som replikerer Excel:
```python
månedlig_betaling = PMT(rente/12, år*12, lånebeløp)
```

#### Belåningsgrad og risiko
- Beregning av belåningsgrad (%)
- Egenkapitalandel (%)
- Stresstest ved høyere renter

### 6. Transaksjonskostnader

Automatisk beregning av:
- **Dokumentavgift**: 2.5% for selveier, 0% for ikke-selveier
- **Tinglysningsgebyr**: Fast gebyr (-585 NOK)
- **Meglerhonorar**: Prosentsats eller fastbeløp

## Kommandolinjegrensesnitt (CLI)

### Tilgjengelige kommandoer

```bash
# Start ny analyse
python main.py start

# Vis tilgjengelige boligobjekter
python main.py objekter

# Analyser spesifikt objekt
python main.py analyser [objekt-id]

# Start webgrensesnitt
python main.py web

# Eksporter resultater
python main.py eksporter filnavn.json --format json

# Vis versjon
python main.py versjon
```

### Eksempel på bruk

```bash
# Start interaktiv analyse
python main.py start

# Analyser boligobjekt med ID 1
python main.py analyser 1

# Eksporter til Excel
python main.py eksporter analyse_2024.xlsx --format excel
```

## Webgrensesnitt

For en mer visuell opplevelse, start webgrensesnittet:
```bash
python main.py web
```

Dette åpner Streamlit-applikasjonen på `http://localhost:8501` med:
- Interaktive skjemaer
- Grafiske visualiseringer
- Eksport-muligheter

## Dataformat

### JSON-struktur for boligobjekter
```json
{
  "id": 1,
  "tittel": "Fagerborg",
  "prisantydning": "10900000",
  "under_takst_prosent": "-0.05",
  "over_takst_prosent": "0.1",
  "eierform": "selveier",
  "oppussingsbehov": "1000000",
  "personlig_score": 9,
  "kommentar": "Flott hage"
}
```

### Eksempel på persondata
```json
{
  "navn": "Bjørn",
  "brutto_aarsinntekt": "1394357",
  "skatteprosent": "0.36",
  "egenkapital": "2700000",
  "studielan_maaned": "1800"
}
```

## Avanserte funksjoner

### Fordelingsnøkler
Rede støtter fleksible fordelingsnøkler for:
- Boliglån (hvem betaler hvor mye)
- Faste kostnader (fordeling av husholdsutgifter)

### Tidsberegninger
Automatisk beregning av gjenstående lånebeløp basert på:
- Opprinnelig lånesum
- Utbetalingsdato
- Rentesats og nedbetalingsperiode

### Stresstest
Evaluer økonomisk robusthet ved:
- Høyere renter
- Økte kostnader
- Redusert inntekt

## Feilsøking

### Vanlige problemer

1. **"Systemkravene er ikke oppfylt"**
   - Sjekk at Python 3.8+ er installert
   - Installer manglende pakker: `pip install -r requirements.txt`

2. **"Kan ikke laste data"**
   - Sjekk at `data/eksempel_data.json` eksisterer
   - Valider JSON-syntaks

3. **"Webgrensesnitt starter ikke"**
   - Installer Streamlit: `pip install streamlit`
   - Sjekk at port 8501 ikke er i bruk

### Debug-modus
Kjør med detaljert logging:
```bash
python main.py --verbose start
```

## Support og bidrag

### Rapporter feil
Opprett en issue med:
- Beskrivelse av problemet
- Steg for å reprodusere
- System-informasjon (OS, Python-versjon)

### Bidra til utviklingen
1. Fork prosjektet
2. Opprett feature branch
3. Legg til tester for nye funksjoner
4. Send pull request

## Lisens

Rede er utviklet basert på analyse av Excel-arket "Boligjakt 3.1" og er tilgjengelig for personlig bruk.