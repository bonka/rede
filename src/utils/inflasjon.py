"""
Inflasjonsfunksjoner for Rede-applikasjonen
Beregner inflasjonsjusterte verdier basert på norsk konsumprisindeks
"""

import pandas as pd
from decimal import Decimal
from pathlib import Path
from datetime import date, datetime
import requests
import json
from typing import Optional

def les_inflasjon_data():
    """
    Leser inflasjon data fra CSV-fil
    """
    try:
        csv_path = Path(__file__).parent.parent.parent / "data" / "Konsumprisindeks, historisk serie fra 1924 (2015=100).csv"
        
        # Les CSV med riktig separater og skip første rad med metadata
        df = pd.read_csv(csv_path, sep=';', decimal=',', skiprows=0)
        
        # Rens data - fjern tekst-rader
        df = df[df.iloc[:, 0] != '1Tidligere indekser er å finne i tabell 08184 i Statistikkbanken']
        df = df[df.iloc[:, 0] != '2Gjennomsnitt av alle månedsindeksene']
        
        # Konverter år til numerisk
        df.iloc[:, 0] = pd.to_numeric(df.iloc[:, 0], errors='coerce')
        
        # Fjern rader der år ikke er numerisk
        df = df.dropna(subset=[df.columns[0]])
        
        # Sett år som index
        df.set_index(df.columns[0], inplace=True)
        
        return df
    except Exception as e:
        print(f"Feil ved lesing av inflasjon data: {e}")
        return None

def hent_inflasjon_ssb(år: int) -> Optional[float]:
    """
    Henter siste inflasjondata fra SSB API for gitt år
    """
    try:
        url = "https://data.ssb.no/api/v0/no/table/08981/"
        
        query = {
            "query": [
                {
                    "code": "Maaned",
                    "selection": {
                        "filter": "item",
                        "values": ["90"]  # Årsgjennomsnitt
                    }
                },
                {
                    "code": "Tid",
                    "selection": {
                        "filter": "item",
                        "values": [str(år)]
                    }
                }
            ],
            "response": {
                "format": "json-stat2"
            }
        }
        
        response = requests.post(url, json=query, timeout=10)
        if response.status_code == 200:
            data = response.json()
            if 'value' in data and len(data['value']) > 0:
                return float(data['value'][0])
        
        return None
    except Exception as e:
        print(f"Feil ved henting fra SSB: {e}")
        return None

def beregn_inflasjon(start_dato: date, slutt_dato: date = None, start_verdi: Decimal = None) -> dict:
    """
    Beregner inflasjonsjustert verdi mellom to datoer
    
    Args:
        start_dato: Startdato for beregning
        slutt_dato: Sluttdato (default: i dag)
        start_verdi: Startverdi i NOK (hvis oppgitt)
    
    Returns:
        dict med inflasjonsinformasjon
    """
    if slutt_dato is None:
        slutt_dato = date.today()
    
    df = les_inflasjon_data()
    if df is None:
        return {"error": "Kunne ikke lese inflasjondata"}
    
    start_år = start_dato.year
    slutt_år = slutt_dato.year
    
    # Hent konsumprisindeks for start og slutt år
    try:
        if start_år in df.index:
            start_kpi_str = str(df.loc[start_år, 'Årsgj.snitt2']).replace(',', '.').strip()
            if start_kpi_str == '.' or start_kpi_str == 'nan' or not start_kpi_str:
                return {"error": f"Ingen data for {start_år}"}
            start_kpi = float(start_kpi_str)
        else:
            return {"error": f"Mangler data for {start_år}"}
        
        if slutt_år in df.index:
            slutt_kpi_str = str(df.loc[slutt_år, 'Årsgj.snitt2']).replace(',', '.').strip()
            if slutt_kpi_str == '.' or slutt_kpi_str == 'nan' or not slutt_kpi_str:
                # Bruk siste tilgjengelige år hvis data ikke er komplett
                for test_år in range(slutt_år - 1, start_år - 1, -1):
                    if test_år in df.index:
                        test_str = str(df.loc[test_år, 'Årsgj.snitt2']).replace(',', '.').strip()
                        if test_str != '.' and test_str != 'nan' and test_str:
                            slutt_kpi = float(test_str)
                            slutt_år = test_år
                            break
                else:
                    return {"error": f"Ingen gyldige data funnet for slutt-periode"}
            else:
                slutt_kpi = float(slutt_kpi_str)
        elif slutt_år == date.today().year:
            # Prøv å hente fra SSB API for inneværende år
            slutt_kpi = hent_inflasjon_ssb(slutt_år)
            if slutt_kpi is None:
                # Bruk siste tilgjengelige år
                siste_år = df.index.max()
                slutt_kpi = float(str(df.loc[siste_år, 'Årsgj.snitt2']).replace(',', '.'))
                slutt_år = siste_år
        else:
            return {"error": f"Mangler data for {slutt_år}"}
        
        # Beregn inflasjon
        inflasjon_faktor = slutt_kpi / start_kpi
        total_inflasjon_prosent = (inflasjon_faktor - 1) * 100
        
        # Beregn årlig gjennomsnittlig inflasjon
        år_mellom = slutt_år - start_år
        if år_mellom > 0:
            årlig_inflasjon = (inflasjon_faktor ** (1/år_mellom) - 1) * 100
        else:
            årlig_inflasjon = 0
        
        resultat = {
            "start_dato": start_dato,
            "slutt_dato": slutt_dato,
            "år_mellom": år_mellom,
            "start_kpi": start_kpi,
            "slutt_kpi": slutt_kpi,
            "inflasjon_faktor": inflasjon_faktor,
            "total_inflasjon_prosent": total_inflasjon_prosent,
            "årlig_inflasjon_prosent": årlig_inflasjon
        }
        
        if start_verdi:
            inflasjonsjustert_verdi = start_verdi * Decimal(str(inflasjon_faktor))
            resultat["start_verdi"] = start_verdi
            resultat["inflasjonsjustert_verdi"] = inflasjonsjustert_verdi
            resultat["økning_kroner"] = inflasjonsjustert_verdi - start_verdi
        
        return resultat
        
    except Exception as e:
        return {"error": f"Feil i beregning: {e}"}

def formater_inflasjon_resultat(resultat: dict, med_valuta: bool = True) -> str:
    """
    Formaterer inflasjonresultat til lesbar tekst
    """
    if "error" in resultat:
        return f"Feil: {resultat['error']}"
    
    if med_valuta and "start_verdi" in resultat:
        from .validering import formater_nok
        return (f"Fra {resultat['start_dato'].year} til {resultat['slutt_dato'].year}: "
               f"{formater_nok(resultat['start_verdi'])} → {formater_nok(resultat['inflasjonsjustert_verdi'])} "
               f"({resultat['total_inflasjon_prosent']:.1f}% total, {resultat['årlig_inflasjon_prosent']:.1f}% årlig)")
    else:
        return (f"Fra {resultat['start_dato'].year} til {resultat['slutt_dato'].year}: "
               f"{resultat['total_inflasjon_prosent']:.1f}% total inflasjon "
               f"({resultat['årlig_inflasjon_prosent']:.1f}% årlig)")