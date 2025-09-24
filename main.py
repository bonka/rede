#!/usr/bin/env python3
"""
Rede - Boligkjøpsanalytisk Tjeneste
Hovedapplikasjon for analyse av boligkjøp og økonomiske konsekvenser
"""

import typer
from rich.console import Console
from rich.panel import Panel
from pathlib import Path

from src.grensesnitt.cli import app as cli_app
from src.utils.validering import sjekk_systemkrav

console = Console()

def main():
    """Hovedfunksjon for Rede-applikasjonen"""
    # Sjekk systemkrav uten detaljert utskrift
    if not sjekk_systemkrav():
        console.print("[red]Systemkravene er ikke oppfylt. Avslutter.[/red]")
        return
    
    # Start CLI-applikasjonen
    cli_app()

if __name__ == "__main__":
    main()