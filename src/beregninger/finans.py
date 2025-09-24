"""
Finansberegninger for Rede-applikasjonen
Implementerer PMT-funksjoner og andre finansielle beregninger som i Excel-arket
"""

import math
from decimal import Decimal, ROUND_HALF_UP
from typing import Union
from datetime import date, datetime

def pmt(rente_per_periode: Decimal, antall_perioder: int, naaverdi: Decimal) -> Decimal:
    """
    Beregner månedlig betaling for lån (PMT-funksjon fra Excel)
    
    Args:
        rente_per_periode: Rentesats per periode (månedlig rente)
        antall_perioder: Totalt antall perioder (måneder)
        naaverdi: Lånebeløp (nåverdi)
    
    Returns:
        Månedlig betaling (negativt tall)
    """
    if rente_per_periode == 0:
        return -naaverdi / antall_perioder
    
    # PMT-formel: PMT = (rente * nåverdi) / (1 - (1 + rente)^(-antall_perioder))
    rente_faktor = (1 + rente_per_periode) ** antall_perioder
    betaling = (rente_per_periode * naaverdi * rente_faktor) / (rente_faktor - 1)
    
    return -betaling.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

def beregn_maanedlig_laan_betaling(
    laanebelop: Decimal,
    aarlig_rente: Decimal,
    laaneperiode_aar: int
) -> Decimal:
    """
    Beregner månedlig lånebetaling
    
    Args:
        laanebelop: Total lånesum i NOK
        aarlig_rente: Årlig rentesats (0.05 = 5%)
        laaneperiode_aar: Låneperiode i år
    
    Returns:
        Månedlig lånebetaling i NOK
    """
    maanedlig_rente = aarlig_rente / 12
    antall_maaneder = laaneperiode_aar * 12
    
    return pmt(maanedlig_rente, antall_maaneder, laanebelop)

def beregn_total_rentekostnad(
    laanebelop: Decimal,
    aarlig_rente: Decimal,
    laaneperiode_aar: int
) -> Decimal:
    """
    Beregner total rentekostnad over hele låneperioden
    """
    maanedlig_betaling = beregn_maanedlig_laan_betaling(laanebelop, aarlig_rente, laaneperiode_aar)
    total_betalt = abs(maanedlig_betaling) * (laaneperiode_aar * 12)
    
    return total_betalt - laanebelop

def beregn_gjenvaerende_laan(
    opprinnelig_laanebelop: Decimal,
    aarlig_rente: Decimal,
    laaneperiode_aar: int,
    utbetalt_startdato: date,
    beregningsdato: date = None
) -> Decimal:
    """
    Beregner gjenstående lånebeløp basert på når lånet ble utbetalt
    
    Args:
        opprinnelig_laanebelop: Opprinnelig lånebeløp
        aarlig_rente: Årlig rentesats
        laaneperiode_aar: Låneperiode i år
        utbetalt_startdato: Når lånet ble utbetalt
        beregningsdato: Beregningsdato (default: i dag)
    
    Returns:
        Gjenstående lånebeløp
    """
    if beregningsdato is None:
        beregningsdato = date.today()
    
    # Beregn antall måneder siden utbetaling (bruker Excel DAYS360 logikk)
    maaneder_betalt = beregn_maaneder_mellom_datoer(utbetalt_startdato, beregningsdato)
    
    if maaneder_betalt <= 0:
        return opprinnelig_laanebelop
    
    total_maaneder = laaneperiode_aar * 12
    if maaneder_betalt >= total_maaneder:
        return Decimal('0')
    
    maanedlig_rente = aarlig_rente / 12
    
    # Beregn gjenstående balanse med sammensatt rente
    gjenstaende_perioder = total_maaneder - maaneder_betalt
    maanedlig_betaling = abs(beregn_maanedlig_laan_betaling(
        opprinnelig_laanebelop, aarlig_rente, laaneperiode_aar
    ))
    
    # Nåverdi av gjenstående betalinger
    if maanedlig_rente == 0:
        gjenstaende_balanse = maanedlig_betaling * gjenstaende_perioder
    else:
        gjenstaende_balanse = maanedlig_betaling * (
            (1 - (1 + maanedlig_rente) ** (-gjenstaende_perioder)) / maanedlig_rente
        )
    
    return gjenstaende_balanse.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

def beregn_maaneder_mellom_datoer(startdato: date, sluttdato: date) -> int:
    """
    Beregner antall måneder mellom to datoer (tilsvarende Excel DAYS360/30)
    """
    if sluttdato <= startdato:
        return 0
    
    aar_diff = sluttdato.year - startdato.year
    maned_diff = sluttdato.month - startdato.month
    dag_diff = sluttdato.day - startdato.day
    
    total_maaneder = aar_diff * 12 + maned_diff
    
    # Juster for dag i måneden
    if dag_diff < 0:
        total_maaneder -= 1
    
    return max(0, total_maaneder)

def beregn_belaaningsgrad(laanebelop: Decimal, boligverdi: Decimal) -> Decimal:
    """
    Beregner belåningsgrad som prosent
    """
    if boligverdi <= 0:
        return Decimal('0')
    
    return (laanebelop / boligverdi * 100).quantize(Decimal('0.1'), rounding=ROUND_HALF_UP)

def beregn_egenkapitalandel(egenkapital: Decimal, boligverdi: Decimal) -> Decimal:
    """
    Beregner egenkapitalandel som prosent
    """
    if boligverdi <= 0:
        return Decimal('0')
    
    return (egenkapital / boligverdi * 100).quantize(Decimal('0.1'), rounding=ROUND_HALF_UP)

def beregn_dokumentavgift(kjopspris: Decimal, eierform: str) -> Decimal:
    """
    Beregner dokumentavgift - kun 2.5% for selveier, 0% for borettslag og eierseksjon
    """
    if eierform != "selveier":
        return Decimal('0')
    
    # Dokumentavgift er 2.5% av kjøpesum kun for selveier
    return (kjopspris * Decimal('0.025')).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
