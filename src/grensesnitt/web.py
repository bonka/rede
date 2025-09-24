import streamlit as st
import sys
from pathlib import Path
from decimal import Decimal
from datetime import date
from typing import Optional

# Add the project root to the Python path
sys.path.append(str(Path(__file__).parent.parent.parent))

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

st.set_page_config(page_title="Rede – Boligkjøpsanalyse", layout="wide")
st.title("Rede – Boligkjøpsanalyse (Web)")

with st.sidebar:
    st.header("Oppsett")
    antall_personer = st.radio("Antall personer", options=[1, 2], horizontal=True)
    st.caption("Alle beløp i NOK. Prosent som desimal (f.eks. 0.35 = 35%).")

# Input-seksjon for personer
st.subheader("Person(er)")
cols = st.columns(2 if antall_personer == 2 else 1)

personer = []
for i in range(antall_personer):
    with cols[i if antall_personer == 2 else 0]:
        st.markdown(f"#### Person {i+1}")
        navn = st.text_input(f"Navn {i+1}", value="Bruker" if i == 0 else f"Person {i+1}")
        brutto = st.number_input(f"Brutto årsinntekt {i+1}", min_value=0, value=800000 if i == 0 else 600000, step=10000)
        skatt = st.number_input(f"Skatteprosent (desimal) {i+1}", min_value=0.0, max_value=1.0, value=0.35, step=0.01, format="%.2f")
        egenkapital = st.number_input(f"Egenkapital {i+1}", min_value=0, value=1000000 if i == 0 else 500000, step=10000)
        studielan = st.number_input(f"Studielån/mnd {i+1}", min_value=0, value=0, step=100)
        andre_lan = st.number_input(f"Andre lån/mnd {i+1}", min_value=0, value=0, step=100)
        fordel_lan = st.number_input(f"Fordelingsnøkkel lån (0-1) {i+1}", min_value=0.0, max_value=1.0, value=0.5, step=0.05)
        fordel_kost = st.number_input(f"Fordelingsnøkkel kostnader (0-1) {i+1}", min_value=0.0, max_value=1.0, value=0.5, step=0.05)

        p = Person(
            navn=navn,
            brutto_aarsinntekt=Decimal(str(brutto)),
            skatteprosent=Decimal(str(skatt)),
            egenkapital=Decimal(str(egenkapital)),
            studielan_maaned=Decimal(str(studielan)),
            andre_lan_maaned=Decimal(str(andre_lan)),
            fordelingsnokkel_lan=Decimal(str(fordel_lan)),
            fordelingsnokkel_kostnader=Decimal(str(fordel_kost)),
        )
        personer.append(p)

# Input for boligobjekt
st.subheader("Boligobjekt")
col_a, col_b, col_c = st.columns(3)
with col_a:
    tittel = st.text_input("Tittel", value="Fagerborg")
    prisantydning = st.number_input("Prisantydning", min_value=0, value=6000000, step=50000)
    eierform_str = st.selectbox("Eierform", options=["selveier", "ikke_selveier"], index=0)
with col_b:
    under_takst = st.number_input("Under takst (desimal, f.eks. -0.05)", value=-0.05, step=0.01, format="%.2f")
    over_takst = st.number_input("Over takst (desimal, f.eks. 0.10)", value=0.10, step=0.01, format="%.2f")
    oppussing = st.number_input("Oppussingsbehov", min_value=0, value=0, step=10000)
with col_c:
    personlig_score = st.slider("Personlig score", min_value=0, max_value=10, value=8)
    ga_til_budsjett = st.number_input("Maks budsjett", min_value=0, value=7000000, step=50000)

objekt = Boligobjekt(
    id=1,
    tittel=tittel,
    prisantydning=Decimal(str(prisantydning)),
    under_takst_prosent=Decimal(str(under_takst)),
    over_takst_prosent=Decimal(str(over_takst)),
    eierform=Eierform.SELVEIER if eierform_str == "selveier" else Eierform.IKKE_SELVEIER,
    oppussingsbehov=Decimal(str(oppussing)),
    personlig_score=personlig_score,
)

# Lånevilkår og kostnader
st.subheader("Lånevilkår og kostnader")
col1, col2, col3 = st.columns(3)
with col1:
    aarlig_rente = st.number_input("Årlig rente (desimal)", min_value=0.0, max_value=1.0, value=0.0528, step=0.0025, format="%.4f")
with col2:
    laaneperiode_aar = st.number_input("Låneperiode (år)", min_value=1, max_value=40, value=30, step=1)
with col3:
    faste_kostnader_totalt = st.number_input("Faste kostnader (mnd, husholdning)", min_value=0, value=20000, step=500)

st.divider()

# Beregninger
samlet_egenkapital = sum(p.egenkapital for p in personer)
kjopspris = objekt.prisantydning  # scen: prisantydning, kunne valgt scenarioer her
transaksjonskostnader = beregn_dokumentavgift(kjopspris, er_selveier=objekt.er_selveier)
totalkost = objekt.beregn_totalkostnad(kjopspris) + transaksjonskostnader
laanebelop = max(Decimal('0'), totalkost - samlet_egenkapital)

maanedsbetaling = abs(beregn_maanedlig_laan_betaling(
    laanebelop=laanebelop,
    aarlig_rente=Decimal(str(aarlig_rente)),
    laaneperiode_aar=int(laaneperiode_aar)
))

total_rente = beregn_total_rentekostnad(
    laanebelop=laanebelop,
    aarlig_rente=Decimal(str(aarlig_rente)),
    laaneperiode_aar=int(laaneperiode_aar)
)

belaaningsgrad = beregn_belaaningsgrad(laanebelop=laanebelop, boligverdi=kjopspris)
egenkapitalandel = beregn_egenkapitalandel(egenkapital=samlet_egenkapital, boligverdi=kjopspris)

# Resultatvisning
st.subheader("Resultater")
colr1, colr2, colr3, colr4 = st.columns(4)
with colr1:
    st.metric("Kjøpspris", formater_nok(kjopspris))
with colr2:
    st.metric("Transaksjonskostnader", formater_nok(transaksjonskostnader))
with colr3:
    st.metric("Totalkostnad", formater_nok(totalkost))
with colr4:
    st.metric("Lån (beregnet)", formater_nok(laanebelop))

colr5, colr6, colr7, colr8 = st.columns(4)
with colr5:
    st.metric("Månedlig betaling", formater_nok(maanedsbetaling))
with colr6:
    st.metric("Belåningsgrad", f"{belaaningsgrad} %")
with colr7:
    st.metric("Egenkapitalandel", f"{egenkapitalandel} %")
with colr8:
    st.metric("Total rente (hele perioden)", formater_nok(total_rente))

# Disponibelt beløp per person gitt kostnadsdeling
st.subheader("Disponibelt beløp per person (etter kostnader og lån)")
for i, p in enumerate(personer, start=1):
    disponibelt = p.beregn_disponibelt_belop_etter_faste_kostnader(
        faste_kostnader_totalt=Decimal(str(faste_kostnader_totalt)),
        boliglan_maaned=Decimal(str(maanedsbetaling)),
    )
    st.write(f"Person {i} – {p.navn}: {formater_nok(disponibelt)}")

# Vurdering ift budsjett
st.subheader("Budsjettvurdering")
innenfor = objekt.er_innenfor_budsjett(Decimal(str(ga_til_budsjett)))
st.success("Innenfor budsjett" if innenfor else "Utenfor budsjett")

st.caption("Denne web-appen bruker eksisterende domenemodeller og finansberegninger i Rede.")
