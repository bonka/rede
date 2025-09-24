#!/usr/bin/env python3
"""
Rede Web App - Streamlit basert web-grensesnitt
"""

import streamlit as st
from decimal import Decimal
from datetime import date
from typing import Optional
import streamlit.components.v1 as components
import json
import os
from pathlib import Path

from src.modeller.person import Person
from src.modeller.boligobjekt import Boligobjekt, Eierform
from src.beregninger.finans import (
    beregn_maanedlig_laan_betaling,
    beregn_total_rentekostnad,
    beregn_belaaningsgrad,
    beregn_egenkapitalandel,
    beregn_dokumentavgift,
)
from src.utils.validering import formater_nok, formater_prosent
# from src.utils.inflasjon import beregn_inflasjon, formater_inflasjon_resultat

# Persistent storage functions
SETTINGS_FILE = Path("user_settings.json")

def save_settings_to_file():
    """Save current session state to persistent file"""
    try:
        # Get all relevant session state data
        settings = {}
        for key, value in st.session_state.items():
            # Skip non-serializable items
            if key in ['initialized', 'objekter']:
                continue
            # Convert date objects to string
            if isinstance(value, date):
                settings[key] = value.isoformat()
            # Convert Decimal to string
            elif isinstance(value, Decimal):
                settings[key] = str(value)
            else:
                settings[key] = value
        
        # Save objekter separately with special handling
        if 'objekter' in st.session_state:
            settings['objekter'] = st.session_state.objekter
        
        with open(SETTINGS_FILE, 'w') as f:
            json.dump(settings, f, indent=2, default=str)
        return True
    except Exception as e:
        st.error(f"Kunne ikke lagre innstillinger: {e}")
        return False

def load_settings_from_file():
    """Load persistent settings from file"""
    try:
        if not SETTINGS_FILE.exists():
            return False
        
        with open(SETTINGS_FILE, 'r') as f:
            settings = json.load(f)
        
        # Restore settings to session state
        for key, value in settings.items():
            if key == 'kjopsdato' and isinstance(value, str):
                # Convert date string back to date object
                st.session_state[key] = date.fromisoformat(value)
            else:
                st.session_state[key] = value
        
        return True
    except Exception as e:
        st.warning(f"Kunne ikke laste innstillinger: {e}")
        return False

# Temporary simple inflation calculation
def beregn_inflasjon_enkel(start_dato: date, slutt_dato: date = None, start_verdi: Decimal = None) -> dict:
    """Enkel inflasjonberegning som fallback"""
    if slutt_dato is None:
        slutt_dato = date.today()
    
    år_mellom = slutt_dato.year - start_dato.year
    if år_mellom <= 0:
        årlig_inflasjon = 0.0
        total_inflasjon = 0.0
        inflasjon_faktor = 1.0
    else:
        # Bruk gjennomsnittlig norsk inflasjon på ca 2.5% per år som estimat
        årlig_inflasjon = 2.5
        inflasjon_faktor = (1 + årlig_inflasjon/100) ** år_mellom
        total_inflasjon = (inflasjon_faktor - 1) * 100
    
    resultat = {
        "start_dato": start_dato,
        "slutt_dato": slutt_dato,
        "år_mellom": år_mellom,
        "total_inflasjon_prosent": total_inflasjon,
        "årlig_inflasjon_prosent": årlig_inflasjon
    }
    
    if start_verdi:
        inflasjonsjustert_verdi = start_verdi * Decimal(str(inflasjon_faktor))
        resultat["start_verdi"] = start_verdi
        resultat["inflasjonsjustert_verdi"] = inflasjonsjustert_verdi
        resultat["økning_kroner"] = inflasjonsjustert_verdi - start_verdi
    
    return resultat


# Basic CSS styling for better number inputs
def add_number_formatting_js():
    """Add CSS styling for better number input appearance"""
    css_code = r"""
    <style>
    .stNumberInput input {
        text-align: right !important;
        font-family: 'Source Code Pro', monospace;
        font-size: 14px;
    }
    </style>
    """
    st.markdown(css_code, unsafe_allow_html=True)

# Konfigurér side
st.set_page_config(
    page_title="Rede – Boligkjøpsanalyse", 
    layout="wide",
    initial_sidebar_state="collapsed"  # Start med lukket sidebar
)

# Session state initialisering for å huske verdier
if "initialized" not in st.session_state:
    # First, try to load from persistent storage
    settings_loaded = load_settings_from_file()
    
    if not settings_loaded:
        # Only set defaults if no saved settings found
        # Boligverdier - bruk samme keys som input widgets
        st.session_state.kjopspris_navaerende = 6500000
        st.session_state.kjopsdato = date(2018, 3, 15)
        st.session_state.navaerende_huslan_okonomi = 4390105  # Key matching the widget
        st.session_state.navaerende_rente = 5.13
        st.session_state.meglers_verdivurdering = 9300000
        st.session_state.optimistisk_prosent = 10
        st.session_state.pessimistisk_prosent = 3
        
        # Personverdier - bruk samme keys som input widgets
        st.session_state.navn_0 = "Bjørn"
        st.session_state.brutto_0 = 1200000
        st.session_state.skatt_0 = 36.0
        st.session_state.egenkapital_0 = 2000000
        st.session_state.sparing_0 = 3000
        st.session_state.studielan_0 = 1800
        st.session_state.andre_lan_0 = 0
        
        st.session_state.navn_1 = "Karen"
        st.session_state.brutto_1 = 750000
        st.session_state.skatt_1 = 30.0
        st.session_state.egenkapital_1 = 500000
        st.session_state.sparing_1 = 2000
        st.session_state.studielan_1 = 2000
        st.session_state.andre_lan_1 = 0
        
        # Økonomi verdier
        st.session_state.aarlig_rente = 5.28
        st.session_state.laaneperiode_aar = 30
        
        # Kostnadskategorier
        st.session_state.strom = 1500
        st.session_state.forsikringer = 1200
        st.session_state.internett_tv = 800
        st.session_state.felleskostnader = 4600
        st.session_state.dagligvarer = 10000
        st.session_state.delikatesser = 20000
        st.session_state.uteliv = 25000
        st.session_state.kaffe_cafe = 15000
        st.session_state.transport = 650
        st.session_state.drivstoff = 8000
        st.session_state.service_reparasjon = 5000
        st.session_state.bompenger = 3000
        st.session_state.hobby_fritid = 20000
        st.session_state.sport_trening = 14000
        st.session_state.underholdning = 20000
        st.session_state.abonnementer = 3000
        st.session_state.reise_ferie = 120000
        st.session_state.helse_velvare = 30000
        st.session_state.klaer_tilbehor = 10000
        st.session_state.gaver_feiringer = 5000
        st.session_state.andre_utgifter = 5000
        
        # Fordelingsverdier
        st.session_state.lan_fordeling_pct = 50
        st.session_state.kostnader_fordeling_pct = 54
    
    # Always mark as initialized after loading or setting defaults
    st.session_state.initialized = True

# Hovedtittel
st.title("🏠 Rede – Boligkjøpsanalyse")
st.markdown("*Webbasert verktøy for analyse av boligkjøp*")

# Add number formatting JavaScript
add_number_formatting_js()

# Sidebar for grunnleggende oppsett
with st.sidebar:
    st.header("⚙️ Oppsett")
    
    # Husk antall personer fra forrige gang
    if "antall_personer" not in st.session_state:
        st.session_state.antall_personer = 2  # Default til 2 personer
    
    antall_personer = st.radio(
        "Antall personer", 
        options=[1, 2], 
        horizontal=True,
        help="Velg om dette er et enkeltpersonkjøp eller parkjøp",
        index=st.session_state.antall_personer - 1
    )
    st.session_state.antall_personer = antall_personer
    
    st.divider()
    
    # Save/Load buttons
    col1, col2 = st.columns(2)
    with col1:
        if st.button("💾 Lagre", help="Lagre alle innstillinger permanent"):
            if save_settings_to_file():
                st.success("Innstillinger lagret!")
            else:
                st.error("Kunne ikke lagre innstillinger")
    
    with col2:
        if st.button("🔄 Tilbakestill", help="Tilbakestill til standardverdier"):
            # Clear session state and reload defaults
            for key in list(st.session_state.keys()):
                if key != 'initialized':
                    del st.session_state[key]
            st.session_state.initialized = False
            st.rerun()
    
    st.caption("💡 Alle beløp i NOK med mellomrom (1 000 000). Prosent som hele tall (35%).")

# Tab-struktur for bedre organisering
tab1, tab2, tab3, tab4 = st.tabs(["🏠 Eiendeler", "🏡 Boliger", "💵 Økonomi", "📊 Resultater"])

# Tab 1: Eiendeler
with tab1:
    st.header("Eiendeler")
    
    # Nåværende bolig seksjon
    st.subheader("🏠 Bolig og lån")
    with st.container(border=True):
        col1, col2 = st.columns(2)
        
        with col1:
            st.write("**Boliginformasjon:**")
            kjopspris_navaerende = st.number_input(
                "Kjøpspris nåværende bolig (NOK)",
                min_value=0,
                step=50000,
                format="%d",
                key="kjopspris_navaerende"
            )
            
            kjopsdato = st.date_input(
                "Kjøpsdato",
                key="kjopsdato"
            )
            
            # Beregn hvor lenge du har hatt boligen og inflasjon
            i_dag = date.today()
            tid_eid = i_dag - kjopsdato
            år_eid = tid_eid.days / 365.25
            st.info(f"📅 Eid i {tid_eid.days} dager ({år_eid:.1f} år)")
            
            # Beregn og vis inflasjonsjustert verdi her
            inflasjon_resultat = beregn_inflasjon_enkel(
                start_dato=kjopsdato,
                slutt_dato=i_dag,
                start_verdi=Decimal(str(kjopspris_navaerende))
            )
            
            if "error" not in inflasjon_resultat:
                st.success(f"📈 **Inflasjonsjustert verdi:** {formater_nok(inflasjon_resultat['inflasjonsjustert_verdi'])}")
                st.caption(f"📅 Periode: {kjopsdato.strftime('%Y')}-{i_dag.strftime('%Y')} | 📈 {inflasjon_resultat['total_inflasjon_prosent']:.1f}% total")
            
        with col2:
            st.write("**Verdivurdering:**")
            meglers_verdivurdering = st.number_input(
                "Meglers verdivurdering (NOK)",
                min_value=0,
                step=50000,
                format="%d",
                key="meglers_verdivurdering",
                help="Siste takst fra eiendomsmegler"
            )
            
            # Sammenlign med inflasjon (hvis tilgjengelig)
            if "error" not in inflasjon_resultat:
                avvik_fra_inflasjon = (Decimal(str(meglers_verdivurdering)) - inflasjon_resultat['inflasjonsjustert_verdi']) / inflasjon_resultat['inflasjonsjustert_verdi'] * 100
                
                if avvik_fra_inflasjon > 0:
                    st.success(f"⬆️ **{avvik_fra_inflasjon:.1f}% over inflasjon**")
                elif avvik_fra_inflasjon < -5:
                    st.error(f"⬇️ **{abs(avvik_fra_inflasjon):.1f}% under inflasjon**")
                else:
                    st.info(f"🔄 **{avvik_fra_inflasjon:.1f}% vs inflasjon**")
        
        # Beregn egenkapital basert på verdivurdering (bruk default hvis ikke satt)
        current_loan = getattr(st.session_state, 'navaerende_huslan_okonomi', 4390105)
        estimert_ek_bolig = Decimal(str(meglers_verdivurdering)) - Decimal(str(current_loan))
        inflasjonsjustert_verdi = inflasjon_resultat.get('inflasjonsjustert_verdi', Decimal(str(kjopspris_navaerende)))
        
        # Estimerte salgspriser
        st.divider()
        st.write("**💰 Estimerte salgspriser:**")
        
        col5, col6, col7 = st.columns(3)
        
        optimistisk_prosent = st.slider(
            "Optimistisk scenario (% over takst)",
            min_value=0,
            max_value=20,
            value=10,
            step=1,
            key="optimistisk_prosent"
        )
        
        pessimistisk_prosent = st.slider(
            "Pessimistisk scenario (% under takst)",
            min_value=0,
            max_value=20,
            value=3,
            step=1,
            key="pessimistisk_prosent"
        )
        
        takst_verdi = Decimal(str(meglers_verdivurdering))
        optimistisk_verdi = takst_verdi * (1 + Decimal(str(optimistisk_prosent)) / 100)
        pessimistisk_verdi = takst_verdi * (1 - Decimal(str(pessimistisk_prosent)) / 100)
        
        with col5:
            st.error(f"**Laveste:** {formater_nok(pessimistisk_verdi)}")
            st.write(f"({pessimistisk_prosent}% under takst)")
            
        with col6:
            st.info(f"**Takstverdi:** {formater_nok(takst_verdi)}")
            st.write("(Meglers vurdering)")
            
        with col7:
            st.success(f"**Høyeste:** {formater_nok(optimistisk_verdi)}")
            st.write(f"({optimistisk_prosent}% over takst)")
        
        # Beregn egenkapital i bolig (bruk default hvis ikke satt)
        current_loan = getattr(st.session_state, 'navaerende_huslan_okonomi', 4390105)
        estimert_ek_bolig = takst_verdi - Decimal(str(current_loan))
        st.success(f"💰 **Estimert egenkapital i bolig:** {formater_nok(estimert_ek_bolig)}")
    
    # Inntekt og skatt seksjon
    st.subheader("💵 Inntekt og skatt")
    
    cols = st.columns(2 if antall_personer == 2 else 1)
    
    personer = []
    for i in range(antall_personer):
        with cols[i if antall_personer == 2 else 0]:
            if antall_personer == 2:
                side_navn = "Venstre side" if i == 0 else "Høyre side"
                st.write(f"**Person {i+1} ({side_navn})**")
            else:
                st.write(f"**Person {i+1}**")
            
            with st.container(border=True):
                navn = st.text_input(
                    "Navn", 
                    key=f"navn_{i}"
                )
                
                brutto = st.number_input(
                    "Brutto årsinntekt (NOK)", 
                    min_value=0, 
                    step=10000,
                    key=f"brutto_{i}",
                    format="%d"
                )
                
                skatt = st.number_input(
                    "Skatteprosent (%)", 
                    min_value=0.0, 
                    max_value=100.0, 
                    step=1.0, 
                    format="%.1f",
                    key=f"skatt_{i}"
                )
                
                egenkapital = st.number_input(
                    "Kontant egenkapital (NOK)", 
                    min_value=0, 
                    step=50000,
                    key=f"egenkapital_{i}",
                    format="%d"
                )
                
                sparing = st.number_input(
                    "Månedlig sparing (NOK)",
                    min_value=0,
                    step=500,
                    key=f"sparing_{i}",
                    help="Hvor mye sparer denne personen per måned?"
                )
                
                studielan = st.number_input(
                    "Studielån (månedlig)", 
                    min_value=0, 
                    step=100,
                    key=f"studielan_{i}"
                )
                
                andre_lan = st.number_input(
                    "Andre lån (månedlig)", 
                    min_value=0, 
                    step=100,
                    key=f"andre_lan_{i}"
                )
                
                # Opprett Person-objekt tidlig så det kan brukes nedenfor
                person = Person(
                    navn=navn,
                    brutto_aarsinntekt=Decimal(str(brutto)),
                    skatteprosent=Decimal(str(skatt)) / 100,
                    egenkapital=Decimal(str(egenkapital)),
                    studielan_maaned=Decimal(str(studielan)),
                    andre_lan_maaned=Decimal(str(andre_lan)),
                    maanedlig_sparing=Decimal(str(sparing)),
                    fordelingsnokkel_lan=Decimal('0.5'),
                    fordelingsnokkel_kostnader=Decimal('0.5'),
                )
                
                # Vis estimert boliglån (hentet fra Økonomi-tab)
                if "estimert_maanedlig_lan" in st.session_state:
                    estimert_lan = st.session_state.estimert_maanedlig_lan
                    if antall_personer == 2 and i == 0:  # Vis kun for første person
                        st.text_input(
                            "Estimert boliglån (fra Økonomi-tab)",
                            value=f"{formater_nok(estimert_lan)}",
                            disabled=True,
                            help="Dette er estimatet fra Økonomi-tabben. Juster lånebeløp der for å endre denne verdien."
                        )
                        
                        # Legg til andre kostnader (fra kostnader-tab)
                        if "total_kostnader_mnd" in st.session_state:
                            total_kostnader_decimal = Decimal(str(st.session_state.total_kostnader_mnd))
                            andre_kostnader = total_kostnader_decimal * person.fordelingsnokkel_kostnader if hasattr(person, 'fordelingsnokkel_kostnader') else total_kostnader_decimal * Decimal('0.5')
                            st.text_input(
                                "Andre kostnader/mnd (fra Økonomi-tab)",
                                value=f"{int(andre_kostnader):,}".replace(',', ' '),
                                disabled=True,
                                help="Dine andel av kostnadene fra Økonomi-tabben basert på fordelingsslideren"
                            )
                        
                        # Beregn og vis netto etter boligkostnad
                        netto_inntekt = person.netto_maanedsinntekt
                        bolig_lan_andel = estimert_lan * (person.fordelingsnokkel_lan if hasattr(person, 'fordelingsnokkel_lan') else Decimal('0.5'))
                        kostnader_andel = andre_kostnader if "total_kostnader_mnd" in st.session_state else Decimal('0')
                        
                        netto_etter_bolig = netto_inntekt - bolig_lan_andel - kostnader_andel
                        
                        st.text_input(
                            "Netto etter boligkostnad",
                            value=f"{formater_nok(netto_etter_bolig)}",
                            disabled=True,
                            help=f"Netto inntekt minus lån og kostnadsandel = {formater_nok(netto_inntekt)} - {formater_nok(bolig_lan_andel)} - {formater_nok(kostnader_andel)}"
                        )
                
                # Person-objekt allerede opprettet over
                personer.append(person)
                
                # Sammendrag
                netto_mnd = person.netto_maanedsinntekt
                totale_lan = person.totale_maanedlige_lan + person.maanedlig_sparing
                disponibelt = netto_mnd - totale_lan
                
                st.write(f"**Netto/mnd:** {formater_nok(netto_mnd)}")
                st.write(f"**Lån+sparing:** {formater_nok(totale_lan)}")
                if disponibelt >= 0:
                    st.success(f"**Disponibelt:** {formater_nok(disponibelt)}")
                else:
                    st.error(f"**Underskudd:** {formater_nok(abs(disponibelt))}")
    
    # Notis om fordelinger
    if antall_personer == 2:
        st.info("ℹ️ **Fordelinger av lån og kostnader konfigureres i 'Økonomi'-fanen**")
    
    # Total egenkapital
    total_egenkapital = estimert_ek_bolig + sum(p.egenkapital for p in personer)
    st.success(f"💰 **Total estimert egenkapital:** {formater_nok(total_egenkapital)}")

# Tab 2: Boliger
with tab2:
    st.header("Boligjakt - objekter i vurdering")
    st.write("Her administrerer du boligene du vurderer å kjøpe. Informasjon om nåværende bolig finner du i Eiendeler-fanen.")
    
    st.divider()
    
    # Initialisering av objekter i session state
    if "objekter" not in st.session_state:
        st.session_state.objekter = [
            {
                "id": 1,
                "tittel": "Fagerborg", 
                "prisantydning": 6000000,
                "under_takst": -5.0,
                "over_takst": 10.0,
                "eierform": "selveier",
                "oppussing": 0,
                "score": 8,
                "url": "https://privatmegleren.no/eiendom/baerum/67088",
                "kommentar": "Flott hage og god beliggenhet",
                "aktiv": True
            },
            {
                "id": 2,
                "tittel": "Rekkehus Vest",
                "prisantydning": 5200000,
                "under_takst": -3.0,
                "over_takst": 8.0,
                "eierform": "borettslag",
                "oppussing": 0,
                "score": 7,
                "url": "https://finn.no/234567",
                "kommentar": "God planløsning",
                "aktiv": True
            }
        ]
    
    # Vis eksisterende objekter
    for idx, obj in enumerate(st.session_state.objekter):
        with st.container(border=True):
            col_check, col_title, col_price, col_edit = st.columns([1, 3, 2, 1])
            
            with col_check:
                aktiv = st.checkbox(
                    "Aktiv", 
                    value=obj["aktiv"], 
                    key=f"aktiv_{obj['id']}",
                    help="Kryss av for å inkludere i analysen"
                )
                st.session_state.objekter[idx]["aktiv"] = aktiv
            
            with col_title:
                if obj["url"]:
                    st.markdown(f"**[{obj['tittel']}]({obj['url']})**")
                else:
                    st.write(f"**{obj['tittel']}**")
            
            with col_price:
                st.write(f"Prisantydning: {formater_nok(Decimal(str(obj['prisantydning'])))}")
                st.write(f"Score: {obj['score']}/10")
            
            with col_edit:
                if st.button("Rediger", key=f"edit_{obj['id']}"):
                    st.session_state[f"editing_{obj['id']}"] = True
            
            # Vis detaljer hvis det redigeres
            if st.session_state.get(f"editing_{obj['id']}", False):
                with st.expander(f"Rediger {obj['tittel']}", expanded=True):
                    col_a, col_b = st.columns(2)
                    
                    with col_a:
                        ny_tittel = st.text_input("Tittel", value=obj["tittel"], key=f"tittel_edit_{obj['id']}")
                        ny_url = st.text_input("URL", value=obj.get("url", ""), key=f"url_edit_{obj['id']}")
                        ny_pris = st.number_input("Prisantydning (NOK)", value=obj["prisantydning"], key=f"pris_edit_{obj['id']}", format="%d")
                        eierform_options = ["selveier", "borettslag", "eierseksjon"]
                        current_index = eierform_options.index(obj["eierform"]) if obj["eierform"] in eierform_options else 0
                        ny_eierform = st.selectbox(
                            "Eierform", 
                            eierform_options, 
                            index=current_index, 
                            key=f"eier_edit_{obj['id']}",
                            help="Selveier: 2.5% dokumentavgift. Borettslag og eierseksjon: 0% dokumentavgift."
                        )
                    
                    with col_b:
                        ny_under = st.number_input("Under takst (%)", value=obj["under_takst"], key=f"under_edit_{obj['id']}", format="%.1f")
                        ny_over = st.number_input("Over takst (%)", value=obj["over_takst"], key=f"over_edit_{obj['id']}", format="%.1f")
                        ny_oppussing = st.number_input("Oppussingsbehov (NOK)", value=obj["oppussing"], key=f"oppussing_edit_{obj['id']}", format="%d")
                        ny_score = st.slider("Score", 0, 10, obj["score"], key=f"score_edit_{obj['id']}")
                        ny_kommentar = st.text_area("Kommentar", value=obj.get("kommentar", ""), key=f"kommentar_edit_{obj['id']}", help="Personlige notater om denne boligen")
                    
                    col_save, col_cancel, col_delete = st.columns([1, 1, 1])
                    
                    with col_save:
                        if st.button("Lagre", key=f"save_{obj['id']}"):
                            st.session_state.objekter[idx].update({
                                "tittel": ny_tittel,
                                "url": ny_url,
                                "prisantydning": ny_pris,
                                "eierform": ny_eierform,
                                "under_takst": ny_under,
                                "over_takst": ny_over,
                                "oppussing": ny_oppussing,
                                "score": ny_score,
                                "kommentar": ny_kommentar
                            })
                            st.session_state[f"editing_{obj['id']}"] = False
                            st.rerun()
                    
                    with col_cancel:
                        if st.button("Avbryt", key=f"cancel_{obj['id']}"):
                            st.session_state[f"editing_{obj['id']}"] = False
                            st.rerun()
                    
                    with col_delete:
                        if st.button("Slett", key=f"delete_{obj['id']}", type="secondary"):
                            st.session_state.objekter = [o for o in st.session_state.objekter if o["id"] != obj["id"]]
                            st.session_state[f"editing_{obj['id']}"] = False
                            st.rerun()
    
    # Legg til nytt objekt
    with st.expander("➕ Legg til nytt objekt"):
        col_a, col_b = st.columns(2)
        
        with col_a:
            ny_tittel = st.text_input("Tittel", key="ny_tittel")
            ny_url = st.text_input("URL", key="ny_url")
            ny_pris = st.number_input("Prisantydning (NOK)", min_value=0, value=5000000, key="ny_pris", format="%d")
            ny_eierform = st.selectbox(
                "Eierform", 
                ["selveier", "borettslag", "eierseksjon"], 
                key="ny_eierform",
                help="Selveier: 2.5% dokumentavgift. Borettslag og eierseksjon: 0% dokumentavgift."
            )
        
        with col_b:
            ny_under = st.number_input("Under takst (%)", value=-5.0, key="ny_under", format="%.1f")
            ny_over = st.number_input("Over takst (%)", value=10.0, key="ny_over", format="%.1f")
            ny_oppussing = st.number_input("Oppussingsbehov (NOK)", min_value=0, value=0, key="ny_oppussing", format="%d")
            ny_score = st.slider("Score", 0, 10, 8, key="ny_score")
            ny_kommentar = st.text_area("Kommentar", key="ny_kommentar", help="Personlige notater om denne boligen")
        
        if st.button("Legg til objekt"):
            if ny_tittel:
                ny_id = max([o["id"] for o in st.session_state.objekter], default=0) + 1
                st.session_state.objekter.append({
                    "id": ny_id,
                    "tittel": ny_tittel,
                    "url": ny_url,
                    "prisantydning": ny_pris,
                    "eierform": ny_eierform,
                    "under_takst": ny_under,
                    "over_takst": ny_over,
                    "oppussing": ny_oppussing,
                    "score": ny_score,
                    "kommentar": ny_kommentar,
                    "aktiv": True
                })
                st.success(f"Objekt '{ny_tittel}' lagt til!")
                st.rerun()
            else:
                st.error("Tittel må fylles ut")

# Tab 3: Økonomi
with tab3:
    st.header("Økonomi og finansiering")
    
    # Lånevilkår og boliglån
    st.subheader("🏦 Lånevilkår og boliglån")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        aarlig_rente = st.number_input(
            "Årlig rente (%)", 
            min_value=0.0, 
            max_value=20.0, 
            step=0.25, 
            format="%.2f",
            key="aarlig_rente",
            help="Eksempel: 5.28 = 5.28%"
        )
    
    with col2:
        laaneperiode_aar = st.number_input(
            "Låneperiode (år)", 
            min_value=1, 
            max_value=40, 
            step=1,
            key="laaneperiode_aar"
        )
    
    with col3:
        navaerende_huslan = st.number_input(
            "Nåværende huslån (NOK)",
            min_value=0,
            step=10000,
            help="Dette er ditt nåværende huslån som skal refinansieres eller overføres",
            format="%d",
            key="navaerende_huslan_okonomi"
        )
    
    # Beregn månedlig lånebetaling basert på nåværende huslån
    if navaerende_huslan > 0:
        estimert_maanedlig_lan = abs(beregn_maanedlig_laan_betaling(
            laanebelop=Decimal(str(navaerende_huslan)),
            aarlig_rente=Decimal(str(aarlig_rente)) / 100,
            laaneperiode_aar=int(laaneperiode_aar)
        ))
    else:
        estimert_maanedlig_lan = Decimal('0')
    
    # Lagre i session state for bruk i andre tabs
    st.session_state.estimert_maanedlig_lan = estimert_maanedlig_lan
    
    st.info(f"💰 **Estimert månedlig lånebetaling:** {formater_nok(estimert_maanedlig_lan)}")
    
    # Lånefordeling mellom personer (kun for 2 personer)
    if antall_personer == 2:
        st.subheader("⚖️ Fordeling av lånebetaling")
        
        
        navn_a = personer[0].navn if len(personer) > 0 else "Person A"
        navn_b = personer[1].navn if len(personer) > 1 else "Person B"
        
        with st.container(border=True):
            # Simple header with percentage labels
            col_header1, col_header2, col_header3 = st.columns([1, 2, 1])
            with col_header1:
                st.write(f"**{navn_a}: 100%**")
            with col_header2:
                st.write(f"**50% / 50%**")
                st.caption("Lik fordeling")
            with col_header3:
                st.write(f"**{navn_b}: 100%**")
            
            lan_fordeling_pct = st.slider(
                "Fordeling av lånebetaling",
                min_value=0,
                max_value=100,
                value=st.session_state.lan_fordeling_pct,
                step=1,
                format="%d%%",
                key="lan_fordeling_slider",
                label_visibility="collapsed"
            )
            
            # Oppdater session state
            st.session_state.lan_fordeling_pct = lan_fordeling_pct
            
            # Beregn individuelle låneandeler
            lan_andel_a = estimert_maanedlig_lan * Decimal(str(lan_fordeling_pct)) / 100
            lan_andel_b = estimert_maanedlig_lan * Decimal(str(100-lan_fordeling_pct)) / 100
            
            # Vis fordeling med live-oppdatering og visuell linje
            col1, col_center, col2 = st.columns([3, 1, 3])
            with col1:
                st.success(f"**{navn_a}:** {formater_nok(lan_andel_a)} /måned ({lan_fordeling_pct}%)")
            with col_center:
                if lan_fordeling_pct == 50:
                    st.info("⚖️ 50/50")
                elif lan_fordeling_pct > 50:
                    st.warning(f"⬅️ {lan_fordeling_pct-50}% mer")
                else:
                    st.warning(f"➡️ {50-lan_fordeling_pct}% mer")
            with col2:
                st.success(f"**{navn_b}:** {formater_nok(lan_andel_b)} /måned ({100-lan_fordeling_pct}%)")
            
            # Oppdater persons fordelingsnøkkel for lån
            if len(personer) >= 2:
                personer[0].fordelingsnokkel_lan = Decimal(str(lan_fordeling_pct)) / 100
                personer[1].fordelingsnokkel_lan = Decimal(str(100-lan_fordeling_pct)) / 100
    
    st.divider()
    
    # Kostnadskategorier
    st.subheader("💰 Kostnadskategorier")
    
    # Bolig kategori
    with st.expander("🏠 Bolig", expanded=True):
        col1, col2 = st.columns(2)
        with col1:
            strom = st.number_input("Strøm", min_value=0, value=1500, step=100, key="strom")
            forsikringer = st.number_input("Forsikringer", min_value=0, value=1200, step=100, key="forsikringer")
        with col2:
            internett_tv = st.number_input("Internett/TV", min_value=0, value=800, step=50, key="internett_tv")
            felleskostnader = st.number_input("Felleskostnader", min_value=0, value=4600, step=200, key="felleskostnader")
        
        bolig_total = strom + forsikringer + internett_tv + felleskostnader
        st.success(f"🏠 **Bolig totalt:** {formater_nok(Decimal(str(bolig_total)))} /måned")
    
    # Mat og drikke kategori
    with st.expander("🍽️ Mat og drikke", expanded=True):
        col1, col2 = st.columns(2)
        with col1:
            dagligvarer = st.number_input("Dagligvarer", min_value=0, value=10000, step=500, key="dagligvarer")
            delikatesser = st.number_input("Delikatesser (årlig)", min_value=0, value=20000, step=1000, key="delikatesser")
        with col2:
            uteliv = st.number_input("Uteliv/restaurant (årlig)", min_value=0, value=25000, step=1000, key="uteliv")
            kaffe_cafe = st.number_input("Kaffe/café (årlig)", min_value=0, value=15000, step=500, key="kaffe_cafe")
        
        mat_drikke_mnd = dagligvarer + (delikatesser + uteliv + kaffe_cafe) / 12
        st.success(f"🍽️ **Mat og drikke totalt:** {formater_nok(Decimal(str(mat_drikke_mnd)))} /måned")
    
    # Transport kategori
    with st.expander("🚗 Transport", expanded=True):
        col1, col2 = st.columns(2)
        with col1:
            transport_mnd = st.number_input("Transport (månedlig)", min_value=0, value=650, step=50, key="transport")
            drivstoff = st.number_input("Drivstoff (årlig)", min_value=0, value=8000, step=500, key="drivstoff")
        with col2:
            service_reparasjon = st.number_input("Service/reparasjon (årlig)", min_value=0, value=5000, step=500, key="service_reparasjon")
            bompenger_parkering = st.number_input("Bompenger/parkering (årlig)", min_value=0, value=3000, step=200, key="bompenger")
        
        transport_total_mnd = transport_mnd + (drivstoff + service_reparasjon + bompenger_parkering) / 12
        st.success(f"🚗 **Transport totalt:** {formater_nok(Decimal(str(transport_total_mnd)))} /måned")
    
    # Hobby og fritid kategori
    with st.expander("🎨 Hobby og fritid", expanded=True):
        col1, col2 = st.columns(2)
        with col1:
            hobby_fritid = st.number_input("Hobby og fritid (årlig)", min_value=0, value=20000, step=1000, key="hobby_fritid")
            sport_trening = st.number_input("Sport og trening (årlig)", min_value=0, value=14000, step=500, key="sport_trening")
        with col2:
            underholdning = st.number_input("Underholdning (årlig)", min_value=0, value=20000, step=1000, key="underholdning")
            abonnementer = st.number_input("Abonnementer (årlig)", min_value=0, value=3000, step=200, key="abonnementer")
        
        hobby_fritid_mnd = (hobby_fritid + sport_trening + underholdning + abonnementer) / 12
        st.success(f"🎨 **Hobby og fritid totalt:** {formater_nok(Decimal(str(hobby_fritid_mnd)))} /måned")
    
    # Reise og ferie kategori
    with st.expander("✈️ Reise og ferie", expanded=True):
        reise_ferie = st.number_input("Reise og ferie (årlig)", min_value=0, value=120000, step=5000, key="reise_ferie")
        reise_ferie_mnd = reise_ferie / 12
        st.success(f"✈️ **Reise og ferie totalt:** {formater_nok(Decimal(str(reise_ferie_mnd)))} /måned")
    
    # Person og helse kategori
    with st.expander("💆‍♂️ Person og helse", expanded=True):
        col1, col2 = st.columns(2)
        with col1:
            helse_velvare = st.number_input("Helse og velvære (årlig)", min_value=0, value=30000, step=1000, key="helse_velvare")
            klaer_tilbehor = st.number_input("Klær og tilbehør (årlig)", min_value=0, value=10000, step=500, key="klaer_tilbehor")
        with col2:
            gaver_feiringer = st.number_input("Gaver og feiringer (årlig)", min_value=0, value=5000, step=500, key="gaver_feiringer")
            andre_utgifter = st.number_input("Andre utgifter (årlig)", min_value=0, value=5000, step=500, key="andre_utgifter")
        
        person_helse_mnd = (helse_velvare + klaer_tilbehor + gaver_feiringer + andre_utgifter) / 12
        st.success(f"💆‍♂️ **Person og helse totalt:** {formater_nok(Decimal(str(person_helse_mnd)))} /måned")
    
    # Kostnadsoversikt
    st.divider()
    st.subheader("📊 Kostnadsoversikt")
    
    # Beregn totaler
    kategorier = {
        "🏠 Bolig": bolig_total,
        "🍽️ Mat og drikke": mat_drikke_mnd,
        "🚗 Transport": transport_total_mnd,
        "🎨 Hobby og fritid": hobby_fritid_mnd,
        "✈️ Reise og ferie": reise_ferie_mnd,
        "💆‍♂️ Person og helse": person_helse_mnd
    }
    
    total_kostnader_mnd = sum(kategorier.values())
    
    # Vis oversikt i kolonner
    col1, col2 = st.columns([2, 1])
    
    with col1:
        for kategori, belop in kategorier.items():
            prosent = (belop / total_kostnader_mnd * 100) if total_kostnader_mnd > 0 else 0
            # Formater uten desimaler og NOK
            belop_formatert = f"{int(belop):,}".replace(',', ' ')
            st.write(f"**{kategori}:** {belop_formatert} ({prosent:.1f}%)")
    
    with col2:
        # Kun vise totale kostnader (ikke disponibelt her siden det er komplekst med lån)
        total_kostnader_formatert = f"{int(total_kostnader_mnd):,}".replace(',', ' ')
        st.metric("Total kostnader/mnd", total_kostnader_formatert, help="Kun levekostnader - ikke lån")
    
    # Kostnadsfordeling mellom personer
    if antall_personer == 2:
        st.divider()
        st.subheader("⚖️ Kostnadsfordeling mellom personer")
        
        
        navn_a = personer[0].navn if len(personer) > 0 else "Person A"
        navn_b = personer[1].navn if len(personer) > 1 else "Person B"
        
        with st.container(border=True):
            # Simple header with percentage labels
            col_header1, col_header2, col_header3 = st.columns([1, 2, 1])
            with col_header1:
                st.write(f"**{navn_a}: 100%**")
            with col_header2:
                st.write(f"**50% / 50%**")
                st.caption("Lik fordeling")
            with col_header3:
                st.write(f"**{navn_b}: 100%**")
            
            kostnader_fordeling_pct = st.slider(
                "Fordeling av kostnader",
                min_value=0,
                max_value=100,
                value=st.session_state.kostnader_fordeling_pct,
                step=1,
                format="%d%%",
                key="kostnader_fordeling_slider",
                label_visibility="collapsed"
            )
            
            # Oppdater session state
            st.session_state.kostnader_fordeling_pct = kostnader_fordeling_pct
            
            # Beregn individuelle kostnadsandeler
            kostnader_a = Decimal(str(total_kostnader_mnd)) * Decimal(str(kostnader_fordeling_pct)) / 100
            kostnader_b = Decimal(str(total_kostnader_mnd)) * Decimal(str(100-kostnader_fordeling_pct)) / 100
            
            # Vis fordeling med live-oppdatering og visuell linje
            col1, col_center, col2 = st.columns([3, 1, 3])
            with col1:
                st.info(f"**{navn_a}:** {formater_nok(kostnader_a)} /måned ({kostnader_fordeling_pct}%)")
            with col_center:
                if kostnader_fordeling_pct == 50:
                    st.info("⚖️ 50/50")
                elif kostnader_fordeling_pct > 50:
                    st.warning(f"⬅️ {kostnader_fordeling_pct-50}% mer")
                else:
                    st.warning(f"➡️ {50-kostnader_fordeling_pct}% mer")
            with col2:
                st.info(f"**{navn_b}:** {formater_nok(kostnader_b)} /måned ({100-kostnader_fordeling_pct}%)")
            
            # Oppdater persons fordelingsnøkkel for kostnader
            if len(personer) >= 2:
                personer[0].fordelingsnokkel_kostnader = Decimal(str(kostnader_fordeling_pct)) / 100
                personer[1].fordelingsnokkel_kostnader = Decimal(str(100-kostnader_fordeling_pct)) / 100
    
    # Sammendrag av månedlig økonomi
    st.divider()
    st.subheader("💸 Månedlig økonomisk sammendrag")
    
    # Totaloversikt for husholdningen
    if len(personer) >= 1:
        with st.container(border=True):
            st.write("**🏠 Totaloversikt husholdning**")
            
            col1, col2 = st.columns(2)
            
            # Beregn totale verdier
            total_netto_inntekt = sum(p.netto_maanedsinntekt for p in personer)
            total_andre_lan = sum(p.studielan_maaned + p.andre_lan_maaned for p in personer)
            total_sparing = sum(p.maanedlig_sparing for p in personer)
            
            with col1:
                # Format uten NOK og desimaler
                inntekt_formatert = f"{int(total_netto_inntekt):,}".replace(',', ' ')
                st.metric(
                    "Total netto inntekt",
                    inntekt_formatert,
                    help="Sum av alle netto månedsinntekter"
                )
            
            with col2:
                total_utgifter = estimert_maanedlig_lan + Decimal(str(total_kostnader_mnd)) + total_andre_lan + total_sparing
                utgifter_formatert = f"{int(total_utgifter):,}".replace(',', ' ')
                # Vis som negativ/rød verdi
                st.metric(
                    "Totale utgifter (gj.sn/mnd)", 
                    utgifter_formatert,
                    delta="-" + utgifter_formatert,
                    delta_color="inverse",
                    help="Lån + Kostnader + Andre lån + Sparing"
                )
    
    # Individuell oversikt
    
    if antall_personer == 2 and len(personer) >= 2:
        # CSS for tabellformatering
        st.markdown("""
        <style>
        .person-table {
            border-collapse: collapse;
            width: 100%;
            margin: 10px 0;
        }
        .person-table td {
            padding: 8px 12px;
            border-bottom: 1px solid #e0e0e0;
        }
        .person-table .label {
            font-weight: 500;
            width: 60%;
        }
        .person-table .value {
            text-align: right;
            width: 40%;
            font-family: 'Source Code Pro', monospace;
        }
        .person-table .positive {
            color: #0e8043;
        }
        .person-table .negative {
            color: #d73027;
        }
        .person-header {
            font-size: 18px;
            font-weight: 600;
            margin-bottom: 10px;
            color: #1f77b4;
        }
        </style>
        """, unsafe_allow_html=True)
        
        col1, col2 = st.columns(2)
        
        for i, person in enumerate(personer[:2]):
            with col1 if i == 0 else col2:
                # Beregn verdier uten desimaler
                netto_inntekt = int(person.netto_maanedsinntekt)
                lan_andel = int(estimert_maanedlig_lan * person.fordelingsnokkel_lan)
                kostnad_andel = int(Decimal(str(total_kostnader_mnd)) * person.fordelingsnokkel_kostnader)
                andre_lan_total = int(person.studielan_maaned + person.andre_lan_maaned)
                sparing = int(person.maanedlig_sparing)
                disponibelt = netto_inntekt - lan_andel - kostnad_andel - andre_lan_total - sparing
                
                # Format med mellomrom
                def format_amount(amount):
                    return f"{abs(amount):,}".replace(',', ' ')
                
                # HTML-tabell
                table_html = f"""
                <div class="person-header">{person.navn}</div>
                <table class="person-table">
                    <tr><td class="label">Netto inntekt</td><td class="value positive">+ {format_amount(netto_inntekt)}</td></tr>
                    <tr><td class="label">Lånebetaling</td><td class="value negative">- {format_amount(lan_andel)}</td></tr>
                    <tr><td class="label">Kostnader</td><td class="value negative">- {format_amount(kostnad_andel)}</td></tr>
                """
                
                if andre_lan_total > 0:
                    table_html += f'<tr><td class="label">Andre lån</td><td class="value negative">- {format_amount(andre_lan_total)}</td></tr>'
                
                table_html += f'<tr><td class="label">Sparing</td><td class="value negative">- {format_amount(sparing)}</td></tr>'
                
                if disponibelt >= 0:
                    table_html += f'<tr style="border-top: 2px solid #0e8043;"><td class="label"><strong>Disponibelt</strong></td><td class="value positive"><strong>+ {format_amount(disponibelt)}</strong></td></tr>'
                else:
                    table_html += f'<tr style="border-top: 2px solid #d73027;"><td class="label"><strong>Underskudd</strong></td><td class="value negative"><strong>- {format_amount(disponibelt)}</strong></td></tr>'
                
                table_html += "</table>"
                
                st.markdown(table_html, unsafe_allow_html=True)
    
    elif antall_personer == 1 and len(personer) >= 1:
        person = personer[0]
        
        # Beregn verdier uten desimaler
        netto_inntekt = int(person.netto_maanedsinntekt)
        lan_andel = int(estimert_maanedlig_lan)
        kostnad_andel = int(total_kostnader_mnd)
        andre_lan_total = int(person.studielan_maaned + person.andre_lan_maaned)
        sparing = int(person.maanedlig_sparing)
        disponibelt = netto_inntekt - lan_andel - kostnad_andel - andre_lan_total - sparing
        
        # Format med mellomrom
        def format_amount(amount):
            return f"{abs(amount):,}".replace(',', ' ')
        
        # HTML-tabell for enkeltperson
        table_html = f"""
        <div class="person-header">{person.navn} (én person)</div>
        <table class="person-table">
            <tr><td class="label">Netto inntekt</td><td class="value positive">+ {format_amount(netto_inntekt)}</td></tr>
            <tr><td class="label">Lånebetaling</td><td class="value negative">- {format_amount(lan_andel)}</td></tr>
            <tr><td class="label">Kostnader</td><td class="value negative">- {format_amount(kostnad_andel)}</td></tr>
        """
        
        if andre_lan_total > 0:
            table_html += f'<tr><td class="label">Andre lån</td><td class="value negative">- {format_amount(andre_lan_total)}</td></tr>'
        
        table_html += f'<tr><td class="label">Sparing</td><td class="value negative">- {format_amount(sparing)}</td></tr>'
        
        if disponibelt >= 0:
            table_html += f'<tr style="border-top: 2px solid #0e8043;"><td class="label"><strong>Disponibelt</strong></td><td class="value positive"><strong>+ {format_amount(disponibelt)}</strong></td></tr>'
        else:
            table_html += f'<tr style="border-top: 2px solid #d73027;"><td class="label"><strong>Underskudd</strong></td><td class="value negative"><strong>- {format_amount(disponibelt)}</strong></td></tr>'
        
        table_html += "</table>"
        
        with st.container(border=True):
            st.markdown(table_html, unsafe_allow_html=True)
    
    # Lagre kostnadsverdier for bruk i andre tabs
    faste_kostnader_totalt = total_kostnader_mnd
    variable_kostnader_totalt = 0  # Alle kostnader er nå integrert
    variable_kostnader_maanedlig = 0
    
    # Lagre i session state for bruk i Eiendeler
    st.session_state.total_kostnader_mnd = total_kostnader_mnd

# Tab 4: Resultater
with tab4:
    st.header("📊 Analyseresultater")
    
    # Finn aktive objekter
    aktive_objekter = [obj for obj in st.session_state.objekter if obj["aktiv"]]
    
    if not aktive_objekter:
        st.warning("Ingen aktive objekter valgt. Gå til Boliger-fanen og aktiver minst ett objekt.")
    else:
        # Oversiktstabell for alle aktive objekter
        st.subheader("📋 Oversikt aktive objekter")
        
        oversikt_data = []
        for obj in aktive_objekter:
            # Opprett midlertidig Boligobjekt for beregninger
            # Map eierform string to enum
            eierform_mapping = {
                "selveier": Eierform.SELVEIER,
                "borettslag": Eierform.BORETTSLAG,
                "eierseksjon": Eierform.EIERSEKSJON
            }
            
            temp_objekt = Boligobjekt(
                id=obj["id"],
                tittel=obj["tittel"],
                prisantydning=Decimal(str(obj["prisantydning"])),
                under_takst_prosent=Decimal(str(obj["under_takst"])) / 100,
                over_takst_prosent=Decimal(str(obj["over_takst"])) / 100,
                eierform=eierform_mapping.get(obj["eierform"], Eierform.SELVEIER),
                oppussingsbehov=Decimal(str(obj["oppussing"])),
                personlig_score=obj["score"],
            )
            
            # Beregn for hvert scenario
            for scenario_navn, kjopspris in [("Prisantydning", temp_objekt.prisantydning), 
                                            ("Laveste", temp_objekt.laveste_pris), 
                                            ("Høyeste", temp_objekt.hoyeste_pris)]:
                samlet_egenkapital = sum(p.egenkapital for p in personer) + estimert_ek_bolig
                transaksjonskostnader = beregn_dokumentavgift(kjopspris, eierform=temp_objekt.eierform.value)
                totalkost = temp_objekt.beregn_totalkostnad(kjopspris) + transaksjonskostnader
                laanebelop = max(Decimal('0'), totalkost - samlet_egenkapital)
                
                if laanebelop > 0:
                    maanedlig_lan = abs(beregn_maanedlig_laan_betaling(
                        laanebelop=laanebelop,
                        aarlig_rente=Decimal(str(aarlig_rente)) / 100,
                        laaneperiode_aar=int(laaneperiode_aar)
                    ))
                else:
                    maanedlig_lan = Decimal('0')
                
                # Beregn disponibelt beløp for hovedperson - bruk total_kostnader_mnd fra kostnadstabben
                hovedperson = personer[0] if personer else None
                if hovedperson:
                    # Vi må bruke en variabel som er tilgjengelig på dette nivået
                    # For nå bruker vi en estimert verdi basert på typiske kostnader
                    estimerte_totalkostnader = 25000  # Placeholder - vil bli oppdatert med riktige data
                    disp_faste = hovedperson.beregn_disponibelt_belop_etter_faste_kostnader(
                        faste_kostnader_totalt=Decimal(str(estimerte_totalkostnader)),
                        boliglan_maaned=maanedlig_lan,
                    )
                    disponibelt = disp_faste - hovedperson.maanedlig_sparing
                else:
                    disponibelt = Decimal('0')
                
                oversikt_data.append({
                    "Objekt": obj["tittel"],
                    "URL": obj["url"],
                    "Scenario": scenario_navn,
                    "Kjøpspris": int(kjopspris),
                    "Lånebeløp": int(laanebelop),
                    "Månedlig lån": int(maanedlig_lan),
                    "Disponibelt": int(disponibelt),
                    "Score": obj["score"]
                })
        
        # Vis oversiktstabell
        import pandas as pd
        df = pd.DataFrame(oversikt_data)
        
        # Formater tabell
        df_display = df.copy()
        for col in ["Kjøpspris", "Lånebeløp", "Månedlig lån", "Disponibelt"]:
            df_display[col] = df_display[col].apply(lambda x: formater_nok(Decimal(str(x))))
        
        # Lag klikkbare lenker med HTML
        if "URL" in df_display.columns:
            def make_clickable(row):
                if row["URL"]:
                    return f'<a href="{row["URL"]}" target="_blank">{row["Objekt"]}</a>'
                return row["Objekt"]
            
            df_display["Objekt"] = df_display.apply(make_clickable, axis=1)
            df_display = df_display.drop(columns=["URL"])
        
        # Vis oversikt som interaktive kort
        st.markdown("**Oversikt over aktive objekter - klikk på tittel for å åpne annonse**")
        
        # Grupper data per objekt
        objekter_grouped = {}
        for _, row in df.iterrows():
            obj_navn = row["Objekt"]
            if obj_navn not in objekter_grouped:
                objekter_grouped[obj_navn] = []
            objekter_grouped[obj_navn].append(row)
        
        # Vis hvert objekt som et kort
        for obj_navn, scenarios in objekter_grouped.items():
            # Finn URL for objektet
            obj_url = scenarios[0].get("URL", "")
            
            with st.container(border=True):
                # Objektnavn med lenke
                if obj_url:
                    st.markdown(f"### <a href='{obj_url}' target='_blank' style='text-decoration: none; color: #1f77b4;'>{obj_navn} 🔗</a>", unsafe_allow_html=True)
                else:
                    st.markdown(f"### {obj_navn}")
                
                # Scenario-data i kolonner
                cols = st.columns(len(scenarios))
                for i, scenario in enumerate(scenarios):
                    with cols[i]:
                        st.write(f"**{scenario['Scenario']}**")
                        st.write(f"Kjøpspris: {formater_nok(Decimal(str(scenario['Kjøpspris'])))}")
                        st.write(f"Lånebeløp: {formater_nok(Decimal(str(scenario['Lånebeløp'])))}")
                        st.write(f"Månedlig lån: {formater_nok(Decimal(str(scenario['Månedlig lån'])))}")
                        
                        # Fargekoding for disponibelt beløp
                        disponibelt = scenario['Disponibelt']
                        if disponibelt >= 0:
                            st.success(f"Disponibelt: {formater_nok(Decimal(str(disponibelt)))}")
                        else:
                            st.error(f"Underskudd: {formater_nok(Decimal(str(abs(disponibelt))))}")
                        
                        st.write(f"Score: {scenario['Score']}/10")
        
        st.divider()
        
        # Detaljert analyse for valgt objekt
        st.subheader("🔍 Detaljert analyse")
        
        valgt_objekt_navn = st.selectbox(
            "Velg objekt for detaljert analyse:",
            options=[obj["tittel"] for obj in aktive_objekter],
            index=0
        )
        
        valgt_obj_data = next(obj for obj in aktive_objekter if obj["tittel"] == valgt_objekt_navn)
        
        # Opprett Boligobjekt for detaljert analyse
        eierform_mapping = {
            "selveier": Eierform.SELVEIER,
            "borettslag": Eierform.BORETTSLAG,
            "eierseksjon": Eierform.EIERSEKSJON
        }
        
        objekt = Boligobjekt(
            id=valgt_obj_data["id"],
            tittel=valgt_obj_data["tittel"],
            prisantydning=Decimal(str(valgt_obj_data["prisantydning"])),
            under_takst_prosent=Decimal(str(valgt_obj_data["under_takst"])) / 100,
            over_takst_prosent=Decimal(str(valgt_obj_data["over_takst"])) / 100,
            eierform=eierform_mapping.get(valgt_obj_data["eierform"], Eierform.SELVEIER),
            oppussingsbehov=Decimal(str(valgt_obj_data["oppussing"])),
            personlig_score=valgt_obj_data["score"],
        )
        
        # Scenario selection
        scenario_valg = st.selectbox(
            "Velg prisscenario",
            options=["Prisantydning", "Laveste pris", "Høyeste pris"],
            index=0
        )
    
        # Velg kjøpspris basert på scenario
        if scenario_valg == "Laveste pris":
            kjopspris = objekt.laveste_pris
        elif scenario_valg == "Høyeste pris":
            kjopspris = objekt.hoyeste_pris
        else:
            kjopspris = objekt.prisantydning
        
        # Beregninger med total egenkapital (inkludert bolig)
        samlet_egenkapital = sum(p.egenkapital for p in personer) + estimert_ek_bolig
        transaksjonskostnader = beregn_dokumentavgift(kjopspris, eierform=objekt.eierform.value)
        totalkost = objekt.beregn_totalkostnad(kjopspris) + transaksjonskostnader
        laanebelop = max(Decimal('0'), totalkost - samlet_egenkapital)
        
        if laanebelop > 0:
            maanedsbetaling = abs(beregn_maanedlig_laan_betaling(
                laanebelop=laanebelop,
                aarlig_rente=Decimal(str(aarlig_rente)) / 100,  # Konverter fra prosent til desimal
                laaneperiode_aar=int(laaneperiode_aar)
            ))
            
            total_rente = beregn_total_rentekostnad(
                laanebelop=laanebelop,
                aarlig_rente=Decimal(str(aarlig_rente)) / 100,  # Konverter fra prosent til desimal
                laaneperiode_aar=int(laaneperiode_aar)
            )
        else:
            maanedsbetaling = Decimal('0')
            total_rente = Decimal('0')
        
        belaaningsgrad = beregn_belaaningsgrad(laanebelop=laanebelop, boligverdi=kjopspris)
        egenkapitalandel = beregn_egenkapitalandel(egenkapital=samlet_egenkapital, boligverdi=kjopspris)
    
        # Prisanalyseseksjon
        st.subheader("💰 Prisanalyseseksjon")
        
        # Hent kostnader fra session state (definert i Økonomi-tab)
        if "total_kostnader_mnd" not in st.session_state:
            st.session_state.total_kostnader_mnd = 25000  # Fallback
        
        # Beregn nåværende disponibel inntekt (baseline)
        navaerende_disponibel = Decimal('0')
        if personer:
            # Bruk nåværende lånebetaling og kostnader
            navaerende_lan_betaling = Decimal(str(st.session_state.estimert_maanedlig_lan))
            total_kostnader_decimal = Decimal(str(st.session_state.total_kostnader_mnd))
            
            for person in personer:
                # Beregn individuelle andeler
                if antall_personer == 2:
                    lan_andel = navaerende_lan_betaling * person.fordelingsnokkel_lan
                    kostnad_andel = total_kostnader_decimal * person.fordelingsnokkel_kostnader
                else:
                    lan_andel = navaerende_lan_betaling
                    kostnad_andel = total_kostnader_decimal
                
                andre_lan = person.studielan_maaned + person.andre_lan_maaned
                person_disponibel = person.netto_maanedsinntekt - lan_andel - kostnad_andel - andre_lan - person.maanedlig_sparing
                navaerende_disponibel += person_disponibel
        
        # Beregn for alle tre scenarier
        scenarier = {
            "Laveste": objekt.laveste_pris,
            "Prisantydning": objekt.prisantydning,
            "Høyeste": objekt.hoyeste_pris
        }
        
        scenario_data = {}
        for scenario_navn, pris in scenarier.items():
            # Beregn lånebehov
            tot_kostnad = objekt.beregn_totalkostnad(pris) + beregn_dokumentavgift(pris, eierform=objekt.eierform.value)
            lanebehov = max(Decimal('0'), tot_kostnad - samlet_egenkapital)
            
            # Beregn månedlig lånebetaling
            if lanebehov > 0:
                mnd_betaling = abs(beregn_maanedlig_laan_betaling(
                    laanebelop=lanebehov,
                    aarlig_rente=Decimal(str(aarlig_rente)) / 100,
                    laaneperiode_aar=int(laaneperiode_aar)
                ))
            else:
                mnd_betaling = Decimal('0')
            
            # Beregn ny disponibel inntekt
            ny_disponibel = Decimal('0')
            for person in personer:
                if antall_personer == 2:
                    lan_andel = mnd_betaling * person.fordelingsnokkel_lan
                    kostnad_andel = total_kostnader_decimal * person.fordelingsnokkel_kostnader
                else:
                    lan_andel = mnd_betaling
                    kostnad_andel = total_kostnader_decimal
                
                andre_lan = person.studielan_maaned + person.andre_lan_maaned
                person_disponibel = person.netto_maanedsinntekt - lan_andel - kostnad_andel - andre_lan - person.maanedlig_sparing
                ny_disponibel += person_disponibel
            
            # Beregn differanse
            diff = ny_disponibel - navaerende_disponibel
            
            scenario_data[scenario_navn] = {
                'pris': pris,
                'lanebehov': lanebehov,
                'mnd_betaling': mnd_betaling,
                'disponibel': ny_disponibel,
                'diff': diff
            }
        
        # Vis prissammenligning i tre kolonner
        col_lav, col_mid, col_hoy = st.columns(3)
        
        with col_lav:
            data_lav = scenario_data['Laveste']
            st.error(f"**Laveste pris**")
            st.write(f"Kjøpspris: {int(data_lav['pris']):,}".replace(',', ' '))
            st.write(f"Lånebehov: {int(data_lav['lanebehov']):,}".replace(',', ' '))
            st.write(f"Mnd betaling: {int(data_lav['mnd_betaling']):,}".replace(',', ' '))
            
            if data_lav['disponibel'] >= 0:
                st.success(f"Disponibelt: +{int(data_lav['disponibel']):,}".replace(',', ' '))
            else:
                st.error(f"Underskudd: -{int(abs(data_lav['disponibel'])):,}".replace(',', ' '))
            
            # Vis differanse
            if data_lav['diff'] >= 0:
                st.success(f"△ Diff: +{int(data_lav['diff']):,}".replace(',', ' '))
            else:
                st.error(f"△ Diff: {int(data_lav['diff']):,}".replace(',', ' '))
        
        with col_mid:
            data_mid = scenario_data['Prisantydning']
            st.info(f"**Prisantydning**")
            st.write(f"Kjøpspris: {int(data_mid['pris']):,}".replace(',', ' '))
            st.write(f"Lånebehov: {int(data_mid['lanebehov']):,}".replace(',', ' '))
            st.write(f"Mnd betaling: {int(data_mid['mnd_betaling']):,}".replace(',', ' '))
            
            if data_mid['disponibel'] >= 0:
                st.success(f"Disponibelt: +{int(data_mid['disponibel']):,}".replace(',', ' '))
            else:
                st.error(f"Underskudd: -{int(abs(data_mid['disponibel'])):,}".replace(',', ' '))
            
            # Vis differanse
            if data_mid['diff'] >= 0:
                st.success(f"△ Diff: +{int(data_mid['diff']):,}".replace(',', ' '))
            else:
                st.error(f"△ Diff: {int(data_mid['diff']):,}".replace(',', ' '))
        
        with col_hoy:
            data_hoy = scenario_data['Høyeste']
            st.warning(f"**Høyeste pris**")
            st.write(f"Kjøpspris: {int(data_hoy['pris']):,}".replace(',', ' '))
            st.write(f"Lånebehov: {int(data_hoy['lanebehov']):,}".replace(',', ' '))
            st.write(f"Mnd betaling: {int(data_hoy['mnd_betaling']):,}".replace(',', ' '))
            
            if data_hoy['disponibel'] >= 0:
                st.success(f"Disponibelt: +{int(data_hoy['disponibel']):,}".replace(',', ' '))
            else:
                st.error(f"Underskudd: -{int(abs(data_hoy['disponibel'])):,}".replace(',', ' '))
            
            # Vis differanse
            if data_hoy['diff'] >= 0:
                st.success(f"△ Diff: +{int(data_hoy['diff']):,}".replace(',', ' '))
            else:
                st.error(f"△ Diff: {int(data_hoy['diff']):,}".replace(',', ' '))
        
        st.caption("△ Diff viser endring i disponibel inntekt sammenlignet med nåværende situasjon")
        
        st.divider()
        
        # Økonomisk oversikt for valgt scenario
        st.subheader(f"📊 Detaljert oversikt - {scenario_valg}")
        
        metric_cols = st.columns(4)
        with metric_cols[0]:
            st.metric("Kjøpspris", f"{int(kjopspris):,}".replace(',', ' '))
        with metric_cols[1]:
            st.metric("Transaksjonskostnader", f"{int(transaksjonskostnader):,}".replace(',', ' '))
        with metric_cols[2]:
            st.metric("Totalkostnad", f"{int(totalkost):,}".replace(',', ' '))
        with metric_cols[3]:
            st.metric("Lånebeløp", f"{int(laanebelop):,}".replace(',', ' '))
        
        metric_cols2 = st.columns(4)
        with metric_cols2[0]:
            st.metric("Månedlig lånebetaling", f"{int(maanedsbetaling):,}".replace(',', ' '))
        with metric_cols2[1]:
            st.metric("Belåningsgrad", f"{int(belaaningsgrad)}%")
        with metric_cols2[2]:
            st.metric("Egenkapitalandel", f"{int(egenkapitalandel)}%")
        with metric_cols2[3]:
            st.metric("Total rente (hele perioden)", f"{int(total_rente):,}".replace(',', ' '))
        
        st.divider()
        
        # Disponibelt beløp per person
        st.subheader("💸 Disponibelt beløp per person")
        
        for i, person in enumerate(personer, start=1):
            disponibelt_etter_faste = person.beregn_disponibelt_belop_etter_faste_kostnader(
                faste_kostnader_totalt=Decimal(str(faste_kostnader_totalt)),
                boliglan_maaned=maanedsbetaling,
            )
            
            # Siden alle kostnader nå er integrert, trenger vi ikke variable kostnader
            disponibelt_totalt = disponibelt_etter_faste - person.maanedlig_sparing
            
            if disponibelt_totalt >= 0:
                st.success(f"**{person.navn}:** {formater_nok(disponibelt_totalt)} disponibelt per måned")
                st.caption(f"  Etter alle kostnader: {formater_nok(disponibelt_etter_faste)}, sparing: -{formater_nok(person.maanedlig_sparing)}")
            else:
                st.error(f"**{person.navn}:** {formater_nok(abs(disponibelt_totalt))} i underskudd per måned")
                st.caption(f"  Etter alle kostnader: {formater_nok(disponibelt_etter_faste)}, sparing: -{formater_nok(person.maanedlig_sparing)}")
        
        st.divider()
        
        # Risiko-indikatorer
        st.subheader("⚠️ Risikoindikatorer")
        
        risk_cols = st.columns(3)
        
        with risk_cols[0]:
            if belaaningsgrad > 85:
                st.warning(f"Høy belåningsgrad: {belaaningsgrad}%")
            else:
                st.success(f"OK belåningsgrad: {belaaningsgrad}%")
        
        with risk_cols[1]:
            # Sjekk om noen har negativt disponibelt beløp
            negativ_person = any(
                p.beregn_disponibelt_belop_etter_faste_kostnader(
                    Decimal(str(faste_kostnader_totalt)), maanedsbetaling
                ) - p.maanedlig_sparing < 0 
                for p in personer
            )
            
            if negativ_person:
                st.error("❌ Negativ kontantstrøm")
            else:
                st.success("✅ Positiv kontantstrøm")
        
        with risk_cols[2]:
            if egenkapitalandel < 15:
                st.warning(f"Lav egenkapital: {egenkapitalandel}%")
            else:
                st.success(f"OK egenkapital: {egenkapitalandel}%")

# Footer
st.markdown("---")
st.caption("🏠 Rede - Boligkjøpsanalytisk tjeneste basert på 'Boligjakt 3.1' Excel-ark")