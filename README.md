# Rede - Boligkjøpsanalytisk Tjeneste

**Rede** er en omfattende norsk analytisk tjeneste for analyse av boligkjøp og deres økonomiske konsekvenser.

## Funksjoner

### Hovedfunksjonalitet
- **Personlig Økonomi**: Håndtering av personopplysninger, inntekt, skatt og egenkapital
- **Boligobjekt Database**: Oversikt over potensielle kjøpsobjekter med prising og vurderinger
- **Låne- og Finansieringsberegninger**: PMT-funksjoner og lånekostnadanalyse
- **Scenario-Analyse**: Sammenligning av flere kjøps- og salgsscenarier
- **Kostnadsstruktur**: Faste og variable kostnader med personfordeling
- **Risiko- og Betjeningsevne**: Stresstest og betalingsevneanalyse

### Tekniske egenskaper
- Norsk språk og NOK-valuta
- Interaktive scenario-sammenligninger
- Automatiske økonomiske beregninger
- Data-validering og brukergrensesnitt

## Struktur

```
rede/
├── README.md
├── requirements.txt
├── .gitignore
├── main.py
├── src/
│   ├── __init__.py
│   ├── modeller/
│   │   ├── __init__.py
│   │   ├── person.py
│   │   ├── boligobjekt.py
│   │   ├── laan.py
│   │   └── scenario.py
│   ├── beregninger/
│   │   ├── __init__.py
│   │   ├── finans.py
│   │   ├── kostnader.py
│   │   └── risiko.py
│   ├── grensesnitt/
│   │   ├── __init__.py
│   │   ├── cli.py
│   │   └── web.py
│   └── utils/
│       ├── __init__.py
│       ├── valuta.py
│       └── validering.py
├── data/
│   ├── standarder.json
│   ├── boligobjekter.json
│   └── eksempel_data.json
├── tester/
│   ├── __init__.py
│   ├── test_modeller.py
│   ├── test_beregninger.py
│   └── test_grensesnitt.py
└── docs/
    ├── brukerhandbok.md
    ├── api_dokumentasjon.md
    └── utvikling.md
```

## Installasjon

```bash
pip install -r requirements.txt
python main.py
```

## Utviklet av

Basert på Excel-arkanalyse "Boligjakt 3.1" for å gi en moderne, programmatisk tilnærming til boligkjøpsanalyse.