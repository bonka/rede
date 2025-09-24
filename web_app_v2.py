#!/usr/bin/env python3
"""
Rede Web App V2 - Professional Norwegian Property Purchase Analysis Tool

This is the main Streamlit application for Rede v0.9.0, a comprehensive
property purchase analysis tool designed for the Norwegian real estate market.

Features:
- Multi-user authentication with secure login system
- Comprehensive financial analysis and property comparison
- Support for couples with customizable cost/loan distribution
- Real-time calculations with Norwegian market defaults
- Professional data persistence with backup functionality

Architecture:
- Professional English variable names with Norwegian UI
- Modular design with separate authentication, data, and UI layers
- Type hints and comprehensive error handling
- Streamlit-optimized state management

Author: Rede Development Team
Version: 0.9.0
Compatibility: Python 3.8+, Streamlit 1.28+
"""

import streamlit as st
from decimal import Decimal
from datetime import date
from typing import Optional, List
import os
from pathlib import Path

# Import our new modules
from src.ui.auth_components import require_authentication
from src.session.session_manager import SessionManager
from src.models.user_data import UserProfile, Person, CurrentProperty, PropertyListing, PropertyType
from src.beregninger.finans import (
    beregn_maanedlig_laan_betaling,
    beregn_total_rentekostnad,
    beregn_belaaningsgrad,
    beregn_egenkapitalandel,
    beregn_dokumentavgift,
)
from src.utils.validering import formater_nok, formater_prosent

# =============================================================================
# CONFIGURATION CONSTANTS
# =============================================================================

# Norwegian market defaults
DEFAULT_PROPERTY_VALUE = 5_000_000  # 5 million NOK typical property value
DEFAULT_INTEREST_RATE = 5.28        # Current Norwegian interest rate
DEFAULT_LOAN_PERIOD = 30            # 30 years standard loan period
PROPERTY_INCREMENT = 50_000          # 50k NOK increments for property values
INCOME_INCREMENT = 10_000            # 10k NOK increments for income values

# Document fees by property type (Norwegian regulations)
DOCUMENT_FEE_RATES = {
    'freehold': 0.025,    # 2.5% for selveier
    'cooperative': 0.0,   # 0% for borettslag
    'condominium': 0.0,   # 0% for eierseksjon
}

# UI Configuration
TAB_NAMES = ["🏠 Eiendeler", "🏡 Boliger", "💵 Økonomi", "📊 Resultater"]
SIDEBAR_WIDTH = 300

# =============================================================================
# STREAMLIT CONFIGURATION
# =============================================================================

# Configure Streamlit page
st.set_page_config(
    page_title="Rede – Boligkjøpsanalyse",
    layout="wide",
    initial_sidebar_state="expanded"
)

# CSS for better styling
st.markdown("""
<style>
.stNumberInput input {
    text-align: right !important;
    font-family: 'Source Code Pro', monospace;
    font-size: 14px;
}
</style>
""", unsafe_allow_html=True)

# Temporary simple inflation calculation (reused from old app)
def calculate_simple_inflation(start_date: date, end_date: date = None, start_value: Decimal = None) -> dict:
    """Simple inflation calculation as fallback"""
    if end_date is None:
        end_date = date.today()
    
    years_between = end_date.year - start_date.year
    if years_between <= 0:
        annual_inflation = 0.0
        total_inflation = 0.0
        inflation_factor = 1.0
    else:
        # Use average Norwegian inflation of approximately 2.5% per year as estimate
        annual_inflation = 2.5
        inflation_factor = (1 + annual_inflation/100) ** years_between
        total_inflation = (inflation_factor - 1) * 100
    
    result = {
        "start_date": start_date,
        "end_date": end_date,
        "years_between": years_between,
        "total_inflation_percent": total_inflation,
        "annual_inflation_percent": annual_inflation
    }
    
    if start_value:
        inflation_adjusted_value = start_value * Decimal(str(inflation_factor))
        result["start_value"] = start_value
        result["inflation_adjusted_value"] = inflation_adjusted_value
        result["increase_amount"] = inflation_adjusted_value - start_value
    
    return result


def main():
    """Main application function"""
    
    # Require authentication
    is_authenticated, user_email, session_token = require_authentication()
    
    if not is_authenticated:
        return  # Show login/register forms
    
    # Initialize session manager
    session_manager = SessionManager()
    
    # Get user profile
    user_profile = session_manager.get_authenticated_user_profile(session_token)
    
    if not user_profile:
        st.error("Could not load user profile")
        return
    
    # Auto-save function
    def save_profile():
        """Save user profile automatically"""
        session_manager.save_user_profile(user_profile)
    
    # Main app header
    st.title("🏠 Rede – Boligkjøpsanalyse")
    st.markdown("*Webbasert verktøy for analyse av boligkjøp*")
    
    # Sidebar for settings and migration
    with st.sidebar:
        st.subheader("⚙️ Innstillinger")
        
        # Number of people
        num_people = len(user_profile.people)
        new_num_people = st.radio(
            "Antall personer",
            options=[1, 2],
            index=0 if num_people == 1 else 1,
            horizontal=True,
            help="Velg om dette er et enkeltpersonkjøp eller parkjøp"
        )
        
        # Adjust number of people if changed
        if new_num_people != num_people:
            if new_num_people == 1 and len(user_profile.people) > 1:
                # Remove second person
                user_profile.people = user_profile.people[:1]
            elif new_num_people == 2 and len(user_profile.people) == 1:
                # Add second person with defaults
                person2 = Person(
                    name="Person 2",
                    gross_annual_income=Decimal("750000"),
                    tax_rate_percent=Decimal("30.0"),
                    liquid_equity=Decimal("500000"),
                    monthly_savings=Decimal("2000"),
                    student_loan_monthly=Decimal("2000"),
                    other_loans_monthly=Decimal("0"),
                    loan_distribution_percent=Decimal("50"),
                    cost_distribution_percent=Decimal("50")
                )
                user_profile.people.append(person2)
            save_profile()
            st.rerun()
        
        st.divider()
        
        # Data management
        st.subheader("💾 Data")
        
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("💾 Lagre", help="Lagre alle endringer"):
                if save_profile():
                    st.success("Lagret!")
                else:
                    st.error("Lagringsfeil")
        
        with col2:
            if st.button("📁 Backup", help="Opprett backup"):
                if session_manager.backup_user_data(session_token):
                    st.success("Backup opprettet!")
                else:
                    st.error("Backup feilet")
        
        # Legacy data migration
        st.subheader("🔄 Migrasjon")
        
        if st.button("Migrer gammel data"):
            legacy_file = Path("user_settings.json")
            if legacy_file.exists():
                if session_manager.migrate_legacy_data_for_user(session_token, str(legacy_file)):
                    st.success("Data migrert!")
                    st.rerun()
                else:
                    st.error("Migrasjon feilet")
            else:
                st.info("Ingen gammel data funnet")
    
    # Main content tabs
    tab1, tab2, tab3, tab4 = st.tabs(["🏠 Eiendeler", "🏡 Boliger", "💵 Økonomi", "📊 Resultater"])
    
    # Tab 1: Assets
    with tab1:
        st.header("Eiendeler")
        
        # Current property section
        st.subheader("🏠 Nåværende bolig og lån")
        
        with st.container(border=True):
            col1, col2 = st.columns(2)
            
            with col1:
                st.write("**Boliginformasjon:**")
                
                # Initialize current property if None
                if user_profile.current_property is None:
                    from src.models.user_data import CurrentProperty
                    user_profile.current_property = CurrentProperty(
                        purchase_price=Decimal("6500000"),
                        purchase_date=date(2018, 3, 15),
                        current_loan_balance=Decimal("4390105"),
                        current_interest_rate=Decimal("5.13"),
                        appraiser_valuation=Decimal("9300000")
                    )
                
                current_prop = user_profile.current_property
                
                # Purchase price
                purchase_price = st.number_input(
                    "Kjøpspris nåværende bolig (NOK)",
                    min_value=0,
                    value=int(current_prop.purchase_price),
                    step=50000,
                    format="%d"
                )
                current_prop.purchase_price = Decimal(str(purchase_price))
                
                # Purchase date
                purchase_date = st.date_input(
                    "Kjøpsdato",
                    value=current_prop.purchase_date
                )
                current_prop.purchase_date = purchase_date
                
                # Time owned calculation
                today = date.today()
                time_owned = today - purchase_date
                years_owned = time_owned.days / 365.25
                st.info(f"📅 Eid i {time_owned.days} dager ({years_owned:.1f} år)")
                
                # Calculate and show inflation-adjusted value
                inflation_result = calculate_simple_inflation(
                    start_date=purchase_date,
                    end_date=today,
                    start_value=current_prop.purchase_price
                )
                
                if "error" not in inflation_result:
                    inflation_adjusted = inflation_result['inflation_adjusted_value']
                    st.success(f"📈 **Inflasjonsjustert verdi:** {formater_nok(inflation_adjusted)}")
                    st.caption(f"📅 Periode: {purchase_date.strftime('%Y')}-{today.strftime('%Y')} | 📈 {inflation_result['total_inflation_percent']:.1f}% total")
            
            with col2:
                st.write("**Verdivurdering:**")
                
                # Appraiser valuation
                appraiser_val = st.number_input(
                    "Meglers verdivurdering (NOK)",
                    min_value=0,
                    value=int(current_prop.appraiser_valuation),
                    step=50000,
                    format="%d",
                    help="Siste takst fra eiendomsmegler"
                )
                current_prop.appraiser_valuation = Decimal(str(appraiser_val))
                
                # Compare with inflation
                if "error" not in inflation_result:
                    inflation_adjusted = inflation_result['inflation_adjusted_value']
                    deviation_from_inflation = (current_prop.appraiser_valuation - inflation_adjusted) / inflation_adjusted * 100
                    
                    if deviation_from_inflation > 0:
                        st.success(f"⬆️ **{deviation_from_inflation:.1f}% over inflasjon**")
                    elif deviation_from_inflation < -5:
                        st.error(f"⬇️ **{abs(deviation_from_inflation):.1f}% under inflasjon**")
                    else:
                        st.info(f"🔄 **{deviation_from_inflation:.1f}% vs inflasjon**")
        
        # Sale price estimates
        st.divider()
        st.write("**💰 Estimerte salgspriser:**")
        
        optimistic_pct = st.slider(
            "Optimistisk scenario (% over takst)",
            min_value=0,
            max_value=20,
            value=int(current_prop.optimistic_percent),
            step=1
        )
        current_prop.optimistic_percent = Decimal(str(optimistic_pct))
        
        pessimistic_pct = st.slider(
            "Pessimistisk scenario (% under takst)",
            min_value=0,
            max_value=20,
            value=int(current_prop.pessimistic_percent),
            step=1
        )
        current_prop.pessimistic_percent = Decimal(str(pessimistic_pct))
        
        col5, col6, col7 = st.columns(3)
        
        with col5:
            st.error(f"**Laveste:** {formater_nok(current_prop.pessimistic_value)}")
            st.write(f"({pessimistic_pct}% under takst)")
        
        with col6:
            st.info(f"**Takstverdi:** {formater_nok(current_prop.appraiser_valuation)}")
            st.write("(Meglers vurdering)")
        
        with col7:
            st.success(f"**Høyeste:** {formater_nok(current_prop.optimistic_value)}")
            st.write(f"({optimistic_pct}% over takst)")
        
        # Show estimated equity
        # We need the current loan balance for this
        current_loan = st.number_input(
            "Nåværende huslån (NOK)",
            min_value=0,
            value=int(current_prop.current_loan_balance),
            step=10000,
            format="%d",
            help="Gjenstående lånebalanse"
        )
        current_prop.current_loan_balance = Decimal(str(current_loan))
        
        estimated_equity = current_prop.estimated_equity
        st.success(f"💰 **Estimert egenkapital i bolig:** {formater_nok(estimated_equity)}")
        
        # People section
        st.subheader("💵 Inntekt og økonomi")
        
        people_cols = st.columns(len(user_profile.people))
        
        for i, person in enumerate(user_profile.people):
            with people_cols[i]:
                st.write(f"**Person {i+1}**" if len(user_profile.people) == 1 else f"**Person {i+1} ({'Venstre' if i == 0 else 'Høyre'} side)**")
                
                with st.container(border=True):
                    # Name
                    name = st.text_input(
                        "Navn",
                        value=person.name,
                        key=f"person_{i}_name"
                    )
                    person.name = name
                    
                    # Income
                    gross_income = st.number_input(
                        "Brutto årsinntekt (NOK)",
                        min_value=0,
                        value=int(person.gross_annual_income),
                        step=10000,
                        format="%d",
                        key=f"person_{i}_income"
                    )
                    person.gross_annual_income = Decimal(str(gross_income))
                    
                    # Tax rate
                    tax_rate = st.number_input(
                        "Skatteprosent (%)",
                        min_value=0.0,
                        max_value=100.0,
                        value=float(person.tax_rate_percent),
                        step=1.0,
                        format="%.1f",
                        key=f"person_{i}_tax"
                    )
                    person.tax_rate_percent = Decimal(str(tax_rate))
                    
                    # Liquid equity
                    liquid_equity = st.number_input(
                        "Kontant egenkapital (NOK)",
                        min_value=0,
                        value=int(person.liquid_equity),
                        step=50000,
                        format="%d",
                        key=f"person_{i}_equity"
                    )
                    person.liquid_equity = Decimal(str(liquid_equity))
                    
                    # Monthly savings
                    monthly_savings = st.number_input(
                        "Månedlig sparing (NOK)",
                        min_value=0,
                        value=int(person.monthly_savings),
                        step=500,
                        format="%d",
                        key=f"person_{i}_savings"
                    )
                    person.monthly_savings = Decimal(str(monthly_savings))
                    
                    # Student loans
                    student_loan = st.number_input(
                        "Studielån månedlig (NOK)",
                        min_value=0,
                        value=int(person.student_loan_monthly),
                        step=100,
                        format="%d",
                        key=f"person_{i}_student_loan"
                    )
                    person.student_loan_monthly = Decimal(str(student_loan))
                    
                    # Other loans
                    other_loans = st.number_input(
                        "Andre lån månedlig (NOK)",
                        min_value=0,
                        value=int(person.other_loans_monthly),
                        step=100,
                        format="%d",
                        key=f"person_{i}_other_loans"
                    )
                    person.other_loans_monthly = Decimal(str(other_loans))
                    
                    # Show calculated values
                    st.divider()
                    st.success(f"💰 **Netto månedsinntekt:** {formater_nok(person.net_monthly_income)}")
                    st.info(f"📊 **Totale låneforpliktelser:** {formater_nok(person.total_monthly_obligations)}")
    
    # Tab 2: Property Listings
    with tab2:
        st.header("Boligjakt - objekter i vurdering")
        st.write("Her administrerer du boligene du vurderer å kjøpe. Informasjon om nåværende bolig finner du i Eiendeler-fanen.")
        
        st.divider()
        
        # Initialize property listings if empty
        if not user_profile.property_listings:
            # Add default sample properties
            user_profile.property_listings = [
                PropertyListing(
                    id=1,
                    title="Fagerborg",
                    asking_price=Decimal("6000000"),
                    below_valuation_percent=Decimal("-5.0"),
                    above_valuation_percent=Decimal("10.0"),
                    property_type=PropertyType.FREEHOLD,
                    renovation_cost=Decimal("0"),
                    personal_score=8,
                    url="https://privatmegleren.no/eiendom/baerum/67088",
                    comments="Flott hage og god beliggenhet",
                    active=True
                ),
                PropertyListing(
                    id=2,
                    title="Rekkehus Vest",
                    asking_price=Decimal("5200000"),
                    below_valuation_percent=Decimal("-3.0"),
                    above_valuation_percent=Decimal("8.0"),
                    property_type=PropertyType.COOPERATIVE,
                    renovation_cost=Decimal("0"),
                    personal_score=7,
                    url="https://finn.no/234567",
                    comments="God planløsning",
                    active=True
                )
            ]
            save_profile()
        
        # Display existing properties
        for idx, obj in enumerate(user_profile.property_listings):
            with st.container(border=True):
                col_check, col_title, col_price, col_edit = st.columns([1, 3, 2, 1])
                
                with col_check:
                    active = st.checkbox(
                        "Aktiv",
                        value=obj.active,
                        key=f"aktiv_{obj.id}",
                        help="Kryss av for å inkludere i analysen"
                    )
                    user_profile.property_listings[idx].active = active
                
                with col_title:
                    if obj.url:
                        st.markdown(f"**[{obj.title}]({obj.url})**")
                    else:
                        st.write(f"**{obj.title}**")
                
                with col_price:
                    st.write(f"Prisantydning: {formater_nok(obj.asking_price)}")
                    st.write(f"Score: {obj.personal_score}/10")
                
                with col_edit:
                    if st.button("Rediger", key=f"edit_{obj.id}"):
                        st.session_state[f"editing_{obj.id}"] = True
                
                # Show details if being edited
                if st.session_state.get(f"editing_{obj.id}", False):
                    with st.expander(f"Rediger {obj.title}", expanded=True):
                        col_a, col_b = st.columns(2)
                        
                        with col_a:
                            new_title = st.text_input("Tittel", value=obj.title, key=f"tittel_edit_{obj.id}")
                            new_url = st.text_input("URL", value=obj.url, key=f"url_edit_{obj.id}")
                            new_price = st.number_input("Prisantydning (NOK)", value=int(obj.asking_price), step=50000, key=f"pris_edit_{obj.id}", format="%d")
                            
                            property_type_options = [("selveier", PropertyType.FREEHOLD), ("borettslag", PropertyType.COOPERATIVE), ("eierseksjon", PropertyType.CONDOMINIUM)]
                            current_type_index = next((i for i, (_, t) in enumerate(property_type_options) if t == obj.property_type), 0)
                            new_property_type_name = st.selectbox(
                                "Eierform",
                                options=[name for name, _ in property_type_options],
                                index=current_type_index,
                                key=f"eier_edit_{obj.id}",
                                help="Selveier: 2.5% dokumentavgift. Borettslag og eierseksjon: 0% dokumentavgift."
                            )
                            new_property_type = next(t for name, t in property_type_options if name == new_property_type_name)
                        
                        with col_b:
                            new_below = st.number_input("Under takst (%)", value=float(obj.below_valuation_percent), key=f"under_edit_{obj.id}", format="%.1f")
                            new_above = st.number_input("Over takst (%)", value=float(obj.above_valuation_percent), key=f"over_edit_{obj.id}", format="%.1f")
                            new_renovation = st.number_input("Oppussingsbehov (NOK)", value=int(obj.renovation_cost), key=f"oppussing_edit_{obj.id}", format="%d")
                            new_score = st.slider("Score", 0, 10, obj.personal_score, key=f"score_edit_{obj.id}")
                            new_comments = st.text_area("Kommentar", value=obj.comments, key=f"kommentar_edit_{obj.id}", help="Personlige notater om denne boligen")
                        
                        col_save, col_cancel, col_delete = st.columns([1, 1, 1])
                        
                        with col_save:
                            if st.button("Lagre", key=f"save_{obj.id}"):
                                user_profile.property_listings[idx].title = new_title
                                user_profile.property_listings[idx].url = new_url
                                user_profile.property_listings[idx].asking_price = Decimal(str(new_price))
                                user_profile.property_listings[idx].property_type = new_property_type
                                user_profile.property_listings[idx].below_valuation_percent = Decimal(str(new_below))
                                user_profile.property_listings[idx].above_valuation_percent = Decimal(str(new_above))
                                user_profile.property_listings[idx].renovation_cost = Decimal(str(new_renovation))
                                user_profile.property_listings[idx].personal_score = new_score
                                user_profile.property_listings[idx].comments = new_comments
                                st.session_state[f"editing_{obj.id}"] = False
                                save_profile()
                                st.rerun()
                        
                        with col_cancel:
                            if st.button("Avbryt", key=f"cancel_{obj.id}"):
                                st.session_state[f"editing_{obj.id}"] = False
                                st.rerun()
                        
                        with col_delete:
                            if st.button("Slett", key=f"delete_{obj.id}", type="secondary"):
                                user_profile.property_listings = [o for o in user_profile.property_listings if o.id != obj.id]
                                st.session_state[f"editing_{obj.id}"] = False
                                save_profile()
                                st.rerun()
        
        # Add new property
        with st.expander("➕ Legg til nytt objekt"):
            col_a, col_b = st.columns(2)
            
            with col_a:
                new_title = st.text_input("Tittel", key="ny_tittel")
                new_url = st.text_input("URL", key="ny_url")
                new_price = st.number_input("Prisantydning (NOK)", min_value=0, value=5000000, step=50000, key="ny_pris", format="%d")
                property_type_options = [("selveier", PropertyType.FREEHOLD), ("borettslag", PropertyType.COOPERATIVE), ("eierseksjon", PropertyType.CONDOMINIUM)]
                new_property_type_name = st.selectbox(
                    "Eierform",
                    options=[name for name, _ in property_type_options],
                    key="ny_eierform",
                    help="Selveier: 2.5% dokumentavgift. Borettslag og eierseksjon: 0% dokumentavgift."
                )
                new_property_type = next(t for name, t in property_type_options if name == new_property_type_name)
            
            with col_b:
                new_below = st.number_input("Under takst (%)", value=-5.0, key="ny_under", format="%.1f")
                new_above = st.number_input("Over takst (%)", value=10.0, key="ny_over", format="%.1f")
                new_renovation = st.number_input("Oppussingsbehov (NOK)", min_value=0, value=0, key="ny_oppussing", format="%d")
                new_score = st.slider("Score", 0, 10, 8, key="ny_score")
                new_comments = st.text_area("Kommentar", key="ny_kommentar", help="Personlige notater om denne boligen")
            
            if st.button("Legg til objekt"):
                if new_title:
                    new_id = max([o.id for o in user_profile.property_listings], default=0) + 1
                    new_property = PropertyListing(
                        id=new_id,
                        title=new_title,
                        url=new_url,
                        asking_price=Decimal(str(new_price)),
                        property_type=new_property_type,
                        below_valuation_percent=Decimal(str(new_below)),
                        above_valuation_percent=Decimal(str(new_above)),
                        renovation_cost=Decimal(str(new_renovation)),
                        personal_score=new_score,
                        comments=new_comments,
                        active=True
                    )
                    user_profile.property_listings.append(new_property)
                    save_profile()
                    st.success(f"Objekt '{new_title}' lagt til!")
                    st.rerun()
                else:
                    st.error("Tittel må fylles ut")
    
    # Tab 3: Economy and Financing
    with tab3:
        st.header("Økonomi og finansiering")
        
        # Loan terms and current mortgage
        st.subheader("🏦 Lånevilkår og boliglån")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            interest_rate = st.number_input(
                "Årlig rente (%)",
                min_value=0.0,
                max_value=20.0,
                value=float(user_profile.loan_terms.annual_interest_rate),
                step=0.25,
                format="%.2f",
                help="Eksempel: 5.28 = 5.28%"
            )
            user_profile.loan_terms.annual_interest_rate = Decimal(str(interest_rate))
        
        with col2:
            loan_period = st.number_input(
                "Låneperiode (år)",
                min_value=1,
                max_value=40,
                value=user_profile.loan_terms.loan_period_years,
                step=1
            )
            user_profile.loan_terms.loan_period_years = loan_period
        
        with col3:
            current_mortgage = st.number_input(
                "Nåværende huslån (NOK)",
                min_value=0,
                value=int(user_profile.current_property.current_loan_balance if user_profile.current_property else 0),
                step=50000,
                format="%d",
                help="Dette er ditt nåværende huslån som skal refinansieres eller overføres"
            )
            if user_profile.current_property:
                user_profile.current_property.current_loan_balance = Decimal(str(current_mortgage))
        
        # Calculate monthly payment
        if current_mortgage > 0:
            estimated_monthly_loan = abs(beregn_maanedlig_laan_betaling(
                laanebelop=Decimal(str(current_mortgage)),
                aarlig_rente=Decimal(str(interest_rate)) / 100,
                laaneperiode_aar=int(loan_period)
            ))
        else:
            estimated_monthly_loan = Decimal('0')
        
        st.info(f"💰 **Estimert månedlig lånebetaling:** {formater_nok(estimated_monthly_loan)}")
        
        # Loan distribution between people (only for 2 people)
        if len(user_profile.people) == 2:
            st.subheader("⚖️ Fordeling av lånebetaling")
            
            name_a = user_profile.people[0].name
            name_b = user_profile.people[1].name
            
            with st.container(border=True):
                # Simple header with percentage labels
                col_header1, col_header2, col_header3 = st.columns([1, 2, 1])
                with col_header1:
                    st.write(f"**{name_a}: 100%**")
                with col_header2:
                    st.write(f"**50% / 50%**")
                    st.caption("Lik fordeling")
                with col_header3:
                    st.write(f"**{name_b}: 100%**")
                
                loan_distribution_pct = st.slider(
                    "Fordeling av lånebetaling",
                    min_value=0,
                    max_value=100,
                    value=int(user_profile.people[0].loan_distribution_percent),
                    step=1,
                    format="%d%%",
                    key="loan_distribution_slider",
                    label_visibility="collapsed"
                )
                
                # Update loan distribution
                user_profile.people[0].loan_distribution_percent = Decimal(str(loan_distribution_pct))
                user_profile.people[1].loan_distribution_percent = Decimal(str(100 - loan_distribution_pct))
                
                # Calculate individual loan shares
                loan_share_a = estimated_monthly_loan * Decimal(str(loan_distribution_pct)) / 100
                loan_share_b = estimated_monthly_loan * Decimal(str(100 - loan_distribution_pct)) / 100
                
                # Show distribution with live update and visual line
                col1, col_center, col2 = st.columns([3, 1, 3])
                with col1:
                    st.success(f"**{name_a}:** {formater_nok(loan_share_a)} /måned ({loan_distribution_pct}%)")
                with col_center:
                    if loan_distribution_pct == 50:
                        st.info("⚖️ 50/50")
                    elif loan_distribution_pct > 50:
                        st.warning(f"⬅️ {loan_distribution_pct-50}% mer")
                    else:
                        st.warning(f"➡️ {50-loan_distribution_pct}% mer")
                with col2:
                    st.success(f"**{name_b}:** {formater_nok(loan_share_b)} /måned ({100-loan_distribution_pct}%)")
        
        st.divider()
        
        # Expense categories
        st.subheader("💰 Kostnadskategorier")
        
        expenses = user_profile.expense_categories
        
        # Housing category
        with st.expander("🏠 Bolig", expanded=True):
            col1, col2 = st.columns(2)
            with col1:
                electricity = st.number_input("Strøm", min_value=0, value=int(expenses.electricity), step=100, key="electricity")
                expenses.electricity = Decimal(str(electricity))
                
                insurance = st.number_input("Forsikringer", min_value=0, value=int(expenses.insurance), step=100, key="insurance")
                expenses.insurance = Decimal(str(insurance))
            
            with col2:
                internet_tv = st.number_input("Internett/TV", min_value=0, value=int(expenses.internet_tv), step=50, key="internet_tv")
                expenses.internet_tv = Decimal(str(internet_tv))
                
                maintenance_fees = st.number_input("Felleskostnader", min_value=0, value=int(expenses.maintenance_fees), step=200, key="maintenance_fees")
                expenses.maintenance_fees = Decimal(str(maintenance_fees))
            
            housing_total = expenses.housing_monthly_total
            st.success(f"🏠 **Bolig totalt:** {formater_nok(housing_total)} /måned")
        
        # Food and drink category
        with st.expander("🍽️ Mat og drikke", expanded=True):
            col1, col2 = st.columns(2)
            with col1:
                groceries = st.number_input("Dagligvarer", min_value=0, value=int(expenses.groceries_monthly), step=500, key="groceries")
                expenses.groceries_monthly = Decimal(str(groceries))
                
                specialty_food = st.number_input("Delikatesser (årlig)", min_value=0, value=int(expenses.specialty_food_annual), step=1000, key="specialty_food")
                expenses.specialty_food_annual = Decimal(str(specialty_food))
            
            with col2:
                dining_out = st.number_input("Uteliv/restaurant (årlig)", min_value=0, value=int(expenses.dining_out_annual), step=1000, key="dining_out")
                expenses.dining_out_annual = Decimal(str(dining_out))
                
                coffee_cafes = st.number_input("Kaffe/café (årlig)", min_value=0, value=int(expenses.coffee_cafes_annual), step=500, key="coffee_cafes")
                expenses.coffee_cafes_annual = Decimal(str(coffee_cafes))
            
            food_total = expenses.food_monthly_total
            st.success(f"🍽️ **Mat og drikke totalt:** {formater_nok(food_total)} /måned")
        
        # Transport category
        with st.expander("🚗 Transport", expanded=True):
            col1, col2 = st.columns(2)
            with col1:
                public_transport = st.number_input("Transport (månedlig)", min_value=0, value=int(expenses.public_transport_monthly), step=50, key="public_transport")
                expenses.public_transport_monthly = Decimal(str(public_transport))
                
                fuel = st.number_input("Drivstoff (årlig)", min_value=0, value=int(expenses.fuel_annual), step=500, key="fuel")
                expenses.fuel_annual = Decimal(str(fuel))
            
            with col2:
                maintenance_repair = st.number_input("Service/reparasjon (årlig)", min_value=0, value=int(expenses.maintenance_repair_annual), step=500, key="maintenance_repair")
                expenses.maintenance_repair_annual = Decimal(str(maintenance_repair))
                
                tolls_parking = st.number_input("Bompenger/parkering (årlig)", min_value=0, value=int(expenses.tolls_parking_annual), step=200, key="tolls_parking")
                expenses.tolls_parking_annual = Decimal(str(tolls_parking))
            
            transport_total = expenses.transport_monthly_total
            st.success(f"🚗 **Transport totalt:** {formater_nok(transport_total)} /måned")
        
        # Hobby and recreation category
        with st.expander("🎨 Hobby og fritid", expanded=True):
            col1, col2 = st.columns(2)
            with col1:
                hobbies = st.number_input("Hobby og fritid (årlig)", min_value=0, value=int(expenses.hobbies_annual), step=1000, key="hobbies")
                expenses.hobbies_annual = Decimal(str(hobbies))
                
                sports_fitness = st.number_input("Sport og trening (årlig)", min_value=0, value=int(expenses.sports_fitness_annual), step=500, key="sports_fitness")
                expenses.sports_fitness_annual = Decimal(str(sports_fitness))
            
            with col2:
                entertainment = st.number_input("Underholdning (årlig)", min_value=0, value=int(expenses.entertainment_annual), step=1000, key="entertainment")
                expenses.entertainment_annual = Decimal(str(entertainment))
                
                subscriptions = st.number_input("Abonnementer (årlig)", min_value=0, value=int(expenses.subscriptions_annual), step=200, key="subscriptions")
                expenses.subscriptions_annual = Decimal(str(subscriptions))
            
            recreation_total = expenses.recreation_monthly_total
            st.success(f"🎨 **Hobby og fritid totalt:** {formater_nok(recreation_total)} /måned")
        
        # Travel and vacation category
        with st.expander("✈️ Reise og ferie", expanded=True):
            travel_vacation = st.number_input("Reise og ferie (årlig)", min_value=0, value=int(expenses.travel_vacation_annual), step=5000, key="travel_vacation")
            expenses.travel_vacation_annual = Decimal(str(travel_vacation))
            
            travel_total = expenses.travel_monthly_total
            st.success(f"✈️ **Reise og ferie totalt:** {formater_nok(travel_total)} /måned")
        
        # Personal and health category
        with st.expander("💆‍♂️ Person og helse", expanded=True):
            col1, col2 = st.columns(2)
            with col1:
                health_wellness = st.number_input("Helse og velvære (årlig)", min_value=0, value=int(expenses.health_wellness_annual), step=1000, key="health_wellness")
                expenses.health_wellness_annual = Decimal(str(health_wellness))
                
                clothing_accessories = st.number_input("Klær og tilbehør (årlig)", min_value=0, value=int(expenses.clothing_accessories_annual), step=500, key="clothing_accessories")
                expenses.clothing_accessories_annual = Decimal(str(clothing_accessories))
            
            with col2:
                gifts_celebrations = st.number_input("Gaver og feiringer (årlig)", min_value=0, value=int(expenses.gifts_celebrations_annual), step=500, key="gifts_celebrations")
                expenses.gifts_celebrations_annual = Decimal(str(gifts_celebrations))
                
                miscellaneous = st.number_input("Andre utgifter (årlig)", min_value=0, value=int(expenses.miscellaneous_annual), step=500, key="miscellaneous")
                expenses.miscellaneous_annual = Decimal(str(miscellaneous))
            
            personal_total = expenses.personal_monthly_total
            st.success(f"💆‍♂️ **Person og helse totalt:** {formater_nok(personal_total)} /måned")
        
        # Cost overview
        st.divider()
        st.subheader("📊 Kostnadsoversikt")
        
        # Calculate totals
        categories = {
            "🏠 Bolig": housing_total,
            "🍽️ Mat og drikke": food_total,
            "🚗 Transport": transport_total,
            "🎨 Hobby og fritid": recreation_total,
            "✈️ Reise og ferie": travel_total,
            "💆‍♂️ Person og helse": personal_total
        }
        
        total_monthly_costs = sum(categories.values())
        
        # Show overview in columns
        col1, col2 = st.columns([2, 1])
        
        with col1:
            for category, amount in categories.items():
                percent = (amount / total_monthly_costs * 100) if total_monthly_costs > 0 else 0
                amount_formatted = f"{int(amount):,}".replace(',', ' ')
                st.write(f"**{category}:** {amount_formatted} ({percent:.1f}%)")
        
        with col2:
            total_costs_formatted = f"{int(total_monthly_costs):,}".replace(',', ' ')
            st.metric("Total kostnader/mnd", total_costs_formatted, help="Kun levekostnader - ikke lån")
        
        # Cost distribution between people
        if len(user_profile.people) == 2:
            st.divider()
            st.subheader("⚖️ Kostnadsfordeling mellom personer")
            
            name_a = user_profile.people[0].name
            name_b = user_profile.people[1].name
            
            with st.container(border=True):
                # Simple header with percentage labels
                col_header1, col_header2, col_header3 = st.columns([1, 2, 1])
                with col_header1:
                    st.write(f"**{name_a}: 100%**")
                with col_header2:
                    st.write(f"**50% / 50%**")
                    st.caption("Lik fordeling")
                with col_header3:
                    st.write(f"**{name_b}: 100%**")
                
                cost_distribution_pct = st.slider(
                    "Fordeling av kostnader",
                    min_value=0,
                    max_value=100,
                    value=int(user_profile.people[0].cost_distribution_percent),
                    step=1,
                    format="%d%%",
                    key="cost_distribution_slider",
                    label_visibility="collapsed"
                )
                
                # Update cost distribution
                user_profile.people[0].cost_distribution_percent = Decimal(str(cost_distribution_pct))
                user_profile.people[1].cost_distribution_percent = Decimal(str(100 - cost_distribution_pct))
                
                # Calculate individual cost shares
                costs_a = total_monthly_costs * Decimal(str(cost_distribution_pct)) / 100
                costs_b = total_monthly_costs * Decimal(str(100 - cost_distribution_pct)) / 100
                
                # Show distribution with live update and visual line
                col1, col_center, col2 = st.columns([3, 1, 3])
                with col1:
                    st.info(f"**{name_a}:** {formater_nok(costs_a)} /måned ({cost_distribution_pct}%)")
                with col_center:
                    if cost_distribution_pct == 50:
                        st.info("⚖️ 50/50")
                    elif cost_distribution_pct > 50:
                        st.warning(f"⬅️ {cost_distribution_pct-50}% mer")
                    else:
                        st.warning(f"➡️ {50-cost_distribution_pct}% mer")
                with col2:
                    st.info(f"**{name_b}:** {formater_nok(costs_b)} /måned ({100-cost_distribution_pct}%)")
        
        # Summary of monthly economics
        st.divider()
        st.subheader("💸 Månedlig økonomisk sammendrag")
        
        # Total overview for household
        if len(user_profile.people) >= 1:
            with st.container(border=True):
                st.write("**🏠 Totaloversikt husholdning**")
                
                col1, col2 = st.columns(2)
                
                # Calculate total values
                total_net_income = user_profile.total_net_monthly_income
                total_other_loans = user_profile.total_monthly_obligations
                total_savings = user_profile.total_monthly_savings
                
                with col1:
                    income_formatted = f"{int(total_net_income):,}".replace(',', ' ')
                    st.metric(
                        "Total netto inntekt",
                        income_formatted,
                        help="Sum av alle netto månedsinntekter"
                    )
                
                with col2:
                    total_expenses = estimated_monthly_loan + total_monthly_costs + total_other_loans + total_savings
                    expenses_formatted = f"{int(total_expenses):,}".replace(',', ' ')
                    st.metric(
                        "Totale utgifter (gj.sn/mnd)",
                        expenses_formatted,
                        delta="-" + expenses_formatted,
                        delta_color="inverse",
                        help="Lån + Kostnader + Andre lån + Sparing"
                    )
        
        # Individual overview for couples
        if len(user_profile.people) == 2:
            # CSS for table formatting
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
            
            for i, person in enumerate(user_profile.people[:2]):
                with col1 if i == 0 else col2:
                    # Calculate values without decimals
                    net_income = int(person.net_monthly_income)
                    loan_share = int(estimated_monthly_loan * person.loan_distribution_percent / 100)
                    cost_share = int(total_monthly_costs * person.cost_distribution_percent / 100)
                    other_loans_total = int(person.total_monthly_obligations)
                    savings = int(person.monthly_savings)
                    available = net_income - loan_share - cost_share - other_loans_total - savings
                    
                    # Format with spaces
                    def format_amount(amount):
                        return f"{abs(amount):,}".replace(',', ' ')
                    
                    # HTML table
                    table_html = f"""
                    <div class="person-header">{person.name}</div>
                    <table class="person-table">
                        <tr><td class="label">Netto inntekt</td><td class="value positive">+ {format_amount(net_income)}</td></tr>
                        <tr><td class="label">Lånebetaling</td><td class="value negative">- {format_amount(loan_share)}</td></tr>
                        <tr><td class="label">Kostnader</td><td class="value negative">- {format_amount(cost_share)}</td></tr>
                    """
                    
                    if other_loans_total > 0:
                        table_html += f'<tr><td class="label">Andre lån</td><td class="value negative">- {format_amount(other_loans_total)}</td></tr>'
                    
                    table_html += f'<tr><td class="label">Sparing</td><td class="value negative">- {format_amount(savings)}</td></tr>'
                    
                    if available >= 0:
                        table_html += f'<tr style="border-top: 2px solid #0e8043;"><td class="label"><strong>Disponibelt</strong></td><td class="value positive"><strong>+ {format_amount(available)}</strong></td></tr>'
                    else:
                        table_html += f'<tr style="border-top: 2px solid #d73027;"><td class="label"><strong>Underskudd</strong></td><td class="value negative"><strong>- {format_amount(available)}</strong></td></tr>'
                    
                    table_html += "</table>"
                    
                    st.markdown(table_html, unsafe_allow_html=True)
        
        elif len(user_profile.people) == 1:
            person = user_profile.people[0]
            
            # Calculate values without decimals
            net_income = int(person.net_monthly_income)
            loan_share = int(estimated_monthly_loan)
            cost_share = int(total_monthly_costs)
            other_loans_total = int(person.total_monthly_obligations)
            savings = int(person.monthly_savings)
            available = net_income - loan_share - cost_share - other_loans_total - savings
            
            # Format with spaces
            def format_amount(amount):
                return f"{abs(amount):,}".replace(',', ' ')
            
            # HTML table for single person
            table_html = f"""
            <div class="person-header">{person.name} (én person)</div>
            <table class="person-table">
                <tr><td class="label">Netto inntekt</td><td class="value positive">+ {format_amount(net_income)}</td></tr>
                <tr><td class="label">Lånebetaling</td><td class="value negative">- {format_amount(loan_share)}</td></tr>
                <tr><td class="label">Kostnader</td><td class="value negative">- {format_amount(cost_share)}</td></tr>
            """
            
            if other_loans_total > 0:
                table_html += f'<tr><td class="label">Andre lån</td><td class="value negative">- {format_amount(other_loans_total)}</td></tr>'
            
            table_html += f'<tr><td class="label">Sparing</td><td class="value negative">- {format_amount(savings)}</td></tr>'
            
            if available >= 0:
                table_html += f'<tr style="border-top: 2px solid #0e8043;"><td class="label"><strong>Disponibelt</strong></td><td class="value positive"><strong>+ {format_amount(available)}</strong></td></tr>'
            else:
                table_html += f'<tr style="border-top: 2px solid #d73027;"><td class="label"><strong>Underskudd</strong></td><td class="value negative"><strong>- {format_amount(available)}</strong></td></tr>'
            
            table_html += "</table>"
            
            with st.container(border=True):
                st.markdown(table_html, unsafe_allow_html=True)
    
    # Tab 4: Results
    with tab4:
        st.header("📊 Analyseresultater")
        
        # Find active properties
        active_properties = [prop for prop in user_profile.property_listings if prop.active]
        
        if not active_properties:
            st.warning("Ingen aktive objekter valgt. Gå til Boliger-fanen og aktiver minst étt objekt.")
        else:
            # Overview table for all active properties
            st.subheader("📋 Oversikt aktive objekter")
            
            overview_data = []
            for prop in active_properties:
                # Calculate different price scenarios
                asking_price = prop.asking_price
                lowest_price = asking_price * (1 + prop.below_valuation_percent / 100)
                highest_price = asking_price * (1 + prop.above_valuation_percent / 100)
                
                scenarios = [
                    ("Prisantydning", asking_price),
                    ("Laveste", lowest_price),
                    ("Høyeste", highest_price)
                ]
                
                for scenario_name, purchase_price in scenarios:
                    # Calculate financing
                    combined_equity = (user_profile.current_property.estimated_equity if user_profile.current_property else Decimal('0')) + user_profile.total_liquid_equity
                    
                    # Calculate transaction costs (simplified)
                    doc_fee_rate = Decimal('0.025') if prop.property_type == PropertyType.FREEHOLD else Decimal('0')
                    transaction_costs = purchase_price * doc_fee_rate + prop.renovation_cost
                    total_cost = purchase_price + transaction_costs
                    loan_amount = max(Decimal('0'), total_cost - combined_equity)
                    
                    if loan_amount > 0:
                        monthly_loan_payment = abs(beregn_maanedlig_laan_betaling(
                            laanebelop=loan_amount,
                            aarlig_rente=user_profile.loan_terms.annual_interest_rate / 100,
                            laaneperiode_aar=user_profile.loan_terms.loan_period_years
                        ))
                    else:
                        monthly_loan_payment = Decimal('0')
                    
                    # Calculate available monthly income (simplified)
                    total_net_income = user_profile.total_net_monthly_income
                    total_living_costs = user_profile.expense_categories.total_monthly_expenses
                    other_obligations = user_profile.total_monthly_obligations
                    savings = user_profile.total_monthly_savings
                    
                    available_monthly = total_net_income - monthly_loan_payment - total_living_costs - other_obligations - savings
                    
                    overview_data.append({
                        "Objekt": prop.title,
                        "URL": prop.url,
                        "Scenario": scenario_name,
                        "Kjøpspris": int(purchase_price),
                        "Lånebeløp": int(loan_amount),
                        "Månedlig lån": int(monthly_loan_payment),
                        "Disponibelt": int(available_monthly),
                        "Score": prop.personal_score
                    })
            
            # Display overview as interactive cards
            st.markdown("**Oversikt over aktive objekter - klikk på tittel for å åpne annonse**")
            
            # Group data by property
            properties_grouped = {}
            for data in overview_data:
                prop_name = data["Objekt"]
                if prop_name not in properties_grouped:
                    properties_grouped[prop_name] = []
                properties_grouped[prop_name].append(data)
            
            # Show each property as a card
            for prop_name, scenarios in properties_grouped.items():
                prop_url = scenarios[0].get("URL", "")
                
                with st.container(border=True):
                    # Property name with link
                    if prop_url:
                        st.markdown(f"### <a href='{prop_url}' target='_blank' style='text-decoration: none; color: #1f77b4;'>{prop_name} 🔗</a>", unsafe_allow_html=True)
                    else:
                        st.markdown(f"### {prop_name}")
                    
                    # Scenario data in columns
                    cols = st.columns(len(scenarios))
                    for i, scenario in enumerate(scenarios):
                        with cols[i]:
                            st.write(f"**{scenario['Scenario']}**")
                            st.write(f"Kjøpspris: {int(scenario['Kjøpspris']):,}".replace(',', ' '))
                            st.write(f"Lånebeløp: {int(scenario['Lånebeløp']):,}".replace(',', ' '))
                            st.write(f"Månedlig lån: {int(scenario['Månedlig lån']):,}".replace(',', ' '))
                            
                            # Color coding for available amount
                            available = scenario['Disponibelt']
                            if available >= 0:
                                st.success(f"Disponibelt: {int(available):,}".replace(',', ' '))
                            else:
                                st.error(f"Underskudd: {int(abs(available)):,}".replace(',', ' '))
                            
                            st.write(f"Score: {scenario['Score']}/10")
            
            st.divider()
            
            # Detailed analysis for selected property
            st.subheader("🔍 Detaljert analyse")
            
            selected_property_title = st.selectbox(
                "Velg objekt for detaljert analyse:",
                options=[prop.title for prop in active_properties],
                index=0
            )
            
            selected_property = next(prop for prop in active_properties if prop.title == selected_property_title)
            
            # Scenario selection
            scenario_choice = st.selectbox(
                "Velg prisscenario",
                options=["Prisantydning", "Laveste pris", "Høyeste pris"],
                index=0
            )
            
            # Select purchase price based on scenario
            if scenario_choice == "Laveste pris":
                purchase_price = selected_property.asking_price * (1 + selected_property.below_valuation_percent / 100)
            elif scenario_choice == "Høyeste pris":
                purchase_price = selected_property.asking_price * (1 + selected_property.above_valuation_percent / 100)
            else:
                purchase_price = selected_property.asking_price
            
            # Detailed calculations
            combined_equity = (user_profile.current_property.estimated_equity if user_profile.current_property else Decimal('0')) + user_profile.total_liquid_equity
            doc_fee_rate = Decimal('0.025') if selected_property.property_type == PropertyType.FREEHOLD else Decimal('0')
            transaction_costs = purchase_price * doc_fee_rate + selected_property.renovation_cost
            total_cost = purchase_price + transaction_costs
            loan_amount = max(Decimal('0'), total_cost - combined_equity)
            
            if loan_amount > 0:
                monthly_payment = abs(beregn_maanedlig_laan_betaling(
                    laanebelop=loan_amount,
                    aarlig_rente=user_profile.loan_terms.annual_interest_rate / 100,
                    laaneperiode_aar=user_profile.loan_terms.loan_period_years
                ))
                
                total_interest = beregn_total_rentekostnad(
                    laanebelop=loan_amount,
                    aarlig_rente=user_profile.loan_terms.annual_interest_rate / 100,
                    laaneperiode_aar=user_profile.loan_terms.loan_period_years
                )
            else:
                monthly_payment = Decimal('0')
                total_interest = Decimal('0')
            
            loan_to_value = beregn_belaaningsgrad(laanebelop=loan_amount, boligverdi=purchase_price)
            equity_ratio = beregn_egenkapitalandel(egenkapital=combined_equity, boligverdi=purchase_price)
            
            # Price analysis section
            st.subheader("💰 Prisanalyseseksjon")
            
            metric_cols = st.columns(4)
            with metric_cols[0]:
                st.metric("Kjøpspris", f"{int(purchase_price):,}".replace(',', ' '))
            with metric_cols[1]:
                st.metric("Transaksjonskostnader", f"{int(transaction_costs):,}".replace(',', ' '))
            with metric_cols[2]:
                st.metric("Totalkostnad", f"{int(total_cost):,}".replace(',', ' '))
            with metric_cols[3]:
                st.metric("Lånebeløp", f"{int(loan_amount):,}".replace(',', ' '))
            
            metric_cols2 = st.columns(4)
            with metric_cols2[0]:
                st.metric("Månedlig lånebetaling", f"{int(monthly_payment):,}".replace(',', ' '))
            with metric_cols2[1]:
                st.metric("Belåningsgrad", f"{int(loan_to_value)}%")
            with metric_cols2[2]:
                st.metric("Egenkapitalandel", f"{int(equity_ratio)}%")
            with metric_cols2[3]:
                st.metric("Total rente (hele perioden)", f"{int(total_interest):,}".replace(',', ' '))
            
            st.divider()
            
            # Available amount per person
            st.subheader("💸 Disponibelt beløp per person")
            
            for i, person in enumerate(user_profile.people):
                # Calculate individual shares
                if len(user_profile.people) == 2:
                    loan_share = monthly_payment * person.loan_distribution_percent / 100
                    cost_share = user_profile.expense_categories.total_monthly_expenses * person.cost_distribution_percent / 100
                else:
                    loan_share = monthly_payment
                    cost_share = user_profile.expense_categories.total_monthly_expenses
                
                other_obligations = person.total_monthly_obligations
                available_total = person.net_monthly_income - loan_share - cost_share - other_obligations - person.monthly_savings
                
                if available_total >= 0:
                    st.success(f"**{person.name}:** {int(available_total):,} disponibelt per måned".replace(',', ' '))
                    st.caption(f"  Netto: {int(person.net_monthly_income):,}, Lån: -{int(loan_share):,}, Kostnader: -{int(cost_share):,}, Andre lån: -{int(other_obligations):,}, Sparing: -{int(person.monthly_savings):,}".replace(',', ' '))
                else:
                    st.error(f"**{person.name}:** {int(abs(available_total)):,} i underskudd per måned".replace(',', ' '))
                    st.caption(f"  Netto: {int(person.net_monthly_income):,}, Lån: -{int(loan_share):,}, Kostnader: -{int(cost_share):,}, Andre lån: -{int(other_obligations):,}, Sparing: -{int(person.monthly_savings):,}".replace(',', ' '))
            
            st.divider()
            
            # Risk indicators
            st.subheader("⚠️ Risikoindikatorer")
            
            risk_cols = st.columns(3)
            
            with risk_cols[0]:
                if loan_to_value > 85:
                    st.warning(f"Høy belåningsgrad: {loan_to_value:.1f}%")
                else:
                    st.success(f"OK belåningsgrad: {loan_to_value:.1f}%")
            
            with risk_cols[1]:
                # Check if anyone has negative available amount
                total_net_income = user_profile.total_net_monthly_income
                total_expenses = monthly_payment + user_profile.expense_categories.total_monthly_expenses + user_profile.total_monthly_obligations + user_profile.total_monthly_savings
                
                if total_expenses > total_net_income:
                    st.error("❌ Negativ kontantstrøm")
                else:
                    st.success("✅ Positiv kontantstrøm")
            
            with risk_cols[2]:
                if equity_ratio < 15:
                    st.warning(f"Lav egenkapital: {equity_ratio:.1f}%")
                else:
                    st.success(f"OK egenkapital: {equity_ratio:.1f}%")
    
    # Auto-save on any change
    save_profile()


if __name__ == "__main__":
    main()