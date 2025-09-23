"""
Valideringsfunksjoner for Rede-applikasjonen
"""

import sys
from decimal import Decimal
from typing import Union, Optional
from rich.console import Console

console = Console()

def sjekk_systemkrav() -> bool:
    """
    Sjekker at alle systemkrav er oppfylt
    
    Returns:
        True hvis alle krav er oppfylt, False ellers
    """
    requirements_met = True
    
    # Sjekk Python-versjon
    if sys.version_info < (3, 8):
        console.print("[red]⚠ Python 3.8 eller høyere kreves[/red]")
        requirements_met = False
    else:
        console.print("[green]✓ Python-versjon OK[/green]")
    
    # Sjekk nødvendige pakker
    required_packages = ['pandas', 'numpy', 'pydantic', 'typer', 'rich']
    
    for package in required_packages:
        try:
            __import__(package)
            console.print(f"[green]✓ {package} installert[/green]")
        except ImportError:
            console.print(f"[red]⚠ {package} mangler - kjør 'pip install {package}'[/red]")
            requirements_met = False
    
    return requirements_met

def valider_nok_belop(belop: Union[str, int, float, Decimal], 
                      minimumsverdi: Decimal = Decimal('0')) -> Optional[Decimal]:
    """
    Validerer og konverterer NOK-beløp
    
    Args:
        belop: Beløp som string, int, float eller Decimal
        minimumsverdi: Minimum tillatt verdi
    
    Returns:
        Decimal-verdi hvis gyldig, None hvis ugyldig
    """
    try:
        if isinstance(belop, str):
            # Fjern eventuelle mellomrom og tusenskillere
            belop = belop.replace(' ', '').replace(',', '').replace('\u00A0', '')  # nbsp
        
        decimal_belop = Decimal(str(belop))
        
        if decimal_belop < minimumsverdi:
            return None
        
        return decimal_belop.quantize(Decimal('0.01'))
    
    except (ValueError, TypeError, ArithmeticError):
        return None

def valider_prosentsats(prosent: Union[str, int, float, Decimal], 
                       som_desimal: bool = True) -> Optional[Decimal]:
    """
    Validerer prosentsats
    
    Args:
        prosent: Prosentsats som string, int, float eller Decimal
        som_desimal: Hvis True, forventer input som desimal (0.05 = 5%)
                     Hvis False, forventer input som prosent (5 = 5%)
    
    Returns:
        Decimal-verdi som desimal (0-1) hvis gyldig, None hvis ugyldig
    """
    try:
        if isinstance(prosent, str):
            prosent = prosent.replace('%', '').replace(' ', '')
        
        decimal_prosent = Decimal(str(prosent))
        
        if som_desimal:
            # Input er allerede som desimal (0.05 = 5%)
            if decimal_prosent < 0 or decimal_prosent > 1:
                return None
            return decimal_prosent
        else:
            # Input er som prosent (5 = 5%)
            if decimal_prosent < 0 or decimal_prosent > 100:
                return None
            return decimal_prosent / 100
    
    except (ValueError, TypeError, ArithmeticError):
        return None

def valider_aar(aar: Union[str, int]) -> Optional[int]:
    """
    Validerer årstall
    
    Args:
        aar: År som string eller int
    
    Returns:
        Int hvis gyldig år (1900-2100), None hvis ugyldig
    """
    try:
        aar_int = int(aar)
        if 1900 <= aar_int <= 2100:
            return aar_int
        return None
    except (ValueError, TypeError):
        return None

def valider_score(score: Union[str, int, float], 
                  minimum: int = 0, 
                  maksimum: int = 10) -> Optional[int]:
    """
    Validerer score/vurdering
    
    Args:
        score: Score som string, int eller float
        minimum: Minimum score
        maksimum: Maksimum score
    
    Returns:
        Int hvis gyldig score, None hvis ugyldig
    """
    try:
        score_int = int(float(score))  # Håndterer både int og float input
        if minimum <= score_int <= maksimum:
            return score_int
        return None
    except (ValueError, TypeError):
        return None

def formater_nok(belop: Decimal, med_valuta: bool = True) -> str:
    """
    Formaterer NOK-beløp for visning
    
    Args:
        belop: Beløp som Decimal
        med_valuta: Inkluder "NOK" i formateringen
    
    Returns:
        Formatert string
    """
    formatert = f"{belop:,.2f}".replace(',', ' ').replace('.', ',')
    
    # Fjern unødvendige desimaler hvis de er ,00
    if formatert.endswith(',00'):
        formatert = formatert[:-3]
    
    if med_valuta:
        formatert += " NOK"
    
    return formatert

def formater_prosent(prosent: Decimal, antall_desimaler: int = 1) -> str:
    """
    Formaterer prosentsats for visning
    
    Args:
        prosent: Prosentsats som desimal (0.05 = 5%)
        antall_desimaler: Antall desimaler å vise
    
    Returns:
        Formatert string med %-tegn
    """
    prosent_verdi = prosent * 100
    return f"{prosent_verdi:.{antall_desimaler}f}%"