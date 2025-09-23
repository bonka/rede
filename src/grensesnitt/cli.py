"""
Kommandolinjegrensesnitt for Rede-applikasjonen
"""

import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.prompt import Prompt, Confirm
from typing import Optional
from pathlib import Path

console = Console()
app = typer.Typer(help="Rede - Boligkjøpsanalytisk Tjeneste")

@app.command("start")
def start_analyse():
    """Start en ny boligkjøpsanalyse"""
    console.print("[bold green]Starter ny boligkjøpsanalyse[/bold green]")
    
    # Samle inn grunnleggende informasjon
    console.print("\\n[bold]Personlig informasjon[/bold]")
    
    navn = Prompt.ask("Hva heter du?", default="Bruker")
    brutto_aarsinntekt = Prompt.ask("Brutto årsinntekt (NOK)", default="800000")
    skatteprosent = Prompt.ask("Skatteprosent (0-100%)", default="35")
    egenkapital = Prompt.ask("Tilgjengelig egenkapital (NOK)", default="1000000")
    
    console.print(f"\\n[green]Takk, {navn}! Dine opplysninger er registrert.[/green]")
    
    # Vis sammendrag
    table = Table(title="Ditt økonomiske grunnlag")
    table.add_column("Kategori", style="cyan", no_wrap=True)
    table.add_column("Beløp", style="magenta")
    
    netto_aarsinntekt = float(brutto_aarsinntekt) * (1 - float(skatteprosent)/100)
    netto_maanedsinntekt = netto_aarsinntekt / 12
    
    table.add_row("Brutto årsinntekt", f"{float(brutto_aarsinntekt):,.0f} NOK")
    table.add_row("Netto årsinntekt", f"{netto_aarsinntekt:,.0f} NOK")
    table.add_row("Netto månedsinntekt", f"{netto_maanedsinntekt:,.0f} NOK")
    table.add_row("Egenkapital", f"{float(egenkapital):,.0f} NOK")
    
    console.print(table)

@app.command("objekter")
def list_boligobjekter():
    """List opp tilgjengelige boligobjekter"""
    console.print("[bold blue]Tilgjengelige boligobjekter[/bold blue]")
    
    # Mock data - dette vil senere komme fra database/fil
    objekter = [
        {"id": 1, "tittel": "Fagerborg", "pris": 10900000, "score": 9, "status": "SOLGT"},
        {"id": 2, "tittel": "Rekkehus Vest", "pris": 5200000, "score": 7, "status": "TILGJENGELIG"},
        {"id": 3, "tittel": "Leilighet Øst", "pris": 3800000, "score": 6, "status": "TILGJENGELIG"},
    ]
    
    table = Table()
    table.add_column("ID", style="cyan", no_wrap=True)
    table.add_column("Tittel", style="white")
    table.add_column("Prisantydning", style="magenta")
    table.add_column("Score", style="yellow")
    table.add_column("Status", style="green")
    
    for obj in objekter:
        status_style = "green" if obj["status"] == "TILGJENGELIG" else "red"
        table.add_row(
            str(obj["id"]),
            obj["tittel"],
            f"{obj['pris']:,.0f} NOK",
            f"{obj['score']}/10",
            f"[{status_style}]{obj['status']}[/{status_style}]"
        )
    
    console.print(table)

@app.command("analyser")
def analyser_objekt(objekt_id: Optional[int] = typer.Argument(None, help="ID til boligobjekt")):
    """Analyser et spesifikt boligobjekt"""
    if objekt_id is None:
        objekt_id = int(Prompt.ask("Hvilken boligobjekt ID vil du analysere?", default="1"))
    
    console.print(f"[bold blue]Analyserer boligobjekt ID {objekt_id}[/bold blue]")
    
    # Mock scenario-analyse
    scenarios = [
        {"navn": "Scenario 0 (Prisantydning)", "kjopspris": 10900000, "maanedlig_endring": -8363},
        {"navn": "Scenario 1 (-4% / +4%)", "kjopspris": 11336000, "maanedlig_endring": -9294},
        {"navn": "Scenario 2 (+5%)", "kjopspris": 11445000, "maanedlig_endring": -14475},
    ]
    
    table = Table(title=f"Scenarioanalyse - Objekt {objekt_id}")
    table.add_column("Scenario", style="cyan")
    table.add_column("Kjøpspris", style="magenta")
    table.add_column("Månedlig endring", style="yellow")
    table.add_column("Vurdering", style="green")
    
    for scenario in scenarios:
        endring = scenario["maanedlig_endring"]
        vurdering = "✓ Overkommelig" if endring > -10000 else "⚠ Stramt" if endring > -15000 else "✗ Kritisk"
        vurdering_style = "green" if endring > -10000 else "yellow" if endring > -15000 else "red"
        
        table.add_row(
            scenario["navn"],
            f"{scenario['kjopspris']:,.0f} NOK",
            f"{endring:,.0f} NOK",
            f"[{vurdering_style}]{vurdering}[/{vurdering_style}]"
        )
    
    console.print(table)

@app.command("web")
def start_web():
    """Start webgrensesnitt med Streamlit"""
    console.print("[bold green]Starter webgrensesnitt...[/bold green]")
    console.print("Åpner Streamlit på http://localhost:8501")
    
    try:
        import subprocess
        import sys
        subprocess.run([sys.executable, "-m", "streamlit", "run", "src/grensesnitt/web.py"])
    except ImportError:
        console.print("[red]Streamlit er ikke installert. Kjør 'pip install streamlit'[/red]")
    except Exception as e:
        console.print(f"[red]Feil ved oppstart av webgrensesnitt: {e}[/red]")

@app.command("eksporter")
def eksporter_analyse(
    filbane: str = typer.Argument(..., help="Filbane for eksport"),
    format: str = typer.Option("json", help="Eksportformat (json/csv/excel)")
):
    """Eksporter analyseresultater"""
    console.print(f"[blue]Eksporterer analyse til {filbane} (format: {format})[/blue]")
    
    # Mock eksportfunksjonalitet
    if format.lower() == "json":
        console.print("[green]✓ JSON-eksport fullført[/green]")
    elif format.lower() == "csv":
        console.print("[green]✓ CSV-eksport fullført[/green]")
    elif format.lower() == "excel":
        console.print("[green]✓ Excel-eksport fullført[/green]")
    else:
        console.print(f"[red]Ukjent format: {format}[/red]")

@app.command("versjon")
def vis_versjon():
    """Vis versjonsinformasjon"""
    console.print(Panel.fit(
        "[bold]Rede v1.0.0[/bold]\\n"
        "Boligkjøpsanalytisk Tjeneste\\n\\n"
        "[dim]Basert på Excel-arkanalyse 'Boligjakt 3.1'[/dim]",
        border_style="blue",
        title="Versjon"
    ))

if __name__ == "__main__":
    app()