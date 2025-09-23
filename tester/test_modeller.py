"""
Enhetstester for Rede modeller
"""

import pytest
from decimal import Decimal
from src.modeller.person import Person
from src.modeller.boligobjekt import Boligobjekt, Eierform

class TestPerson:
    """Tester for Person-modellen"""
    
    def test_opprett_person(self):
        """Test opprettelse av Person-objekter"""
        person = Person(
            navn="Test Person",
            brutto_aarsinntekt=Decimal('800000'),
            skatteprosent=Decimal('0.35'),
            egenkapital=Decimal('1000000')
        )
        
        assert person.navn == "Test Person"
        assert person.brutto_aarsinntekt == Decimal('800000')
        assert person.skatteprosent == Decimal('0.35')
        assert person.egenkapital == Decimal('1000000')
    
    def test_netto_inntekt_beregning(self):
        """Test beregning av netto inntekt"""
        person = Person(
            navn="Test",
            brutto_aarsinntekt=Decimal('1000000'),
            skatteprosent=Decimal('0.30'),
            egenkapital=Decimal('0')
        )
        
        assert person.netto_aarsinntekt == Decimal('700000')
        assert person.netto_maanedsinntekt == Decimal('700000') / 12
    
    def test_ugyldig_skatteprosent(self):
        """Test validering av skatteprosent"""
        with pytest.raises(ValueError):
            Person(
                navn="Test",
                brutto_aarsinntekt=Decimal('800000'),
                skatteprosent=Decimal('1.5'),  # Over 100%
                egenkapital=Decimal('0')
            )
    
    def test_disponibelt_belop_beregning(self):
        """Test beregning av disponibelt beløp"""
        person = Person(
            navn="Test",
            brutto_aarsinntekt=Decimal('600000'),
            skatteprosent=Decimal('0.30'),
            egenkapital=Decimal('0'),
            studielan_maaned=Decimal('2000')
        )
        
        disponibelt = person.beregn_disponibelt_belop_etter_faste_kostnader(
            faste_kostnader_totalt=Decimal('20000'),
            boliglan_maaned=Decimal('15000')
        )
        
        # Netto månedsinntekt: 420000/12 = 35000
        # Faste kostnader (50%): 10000
        # Boliglån (50%): 7500
        # Studielån: 2000
        # Disponibelt: 35000 - 10000 - 7500 - 2000 = 15500
        assert disponibelt == Decimal('15500')

class TestBoligobjekt:
    """Tester for Boligobjekt-modellen"""
    
    def test_opprett_boligobjekt(self):
        """Test opprettelse av Boligobjekt"""
        objekt = Boligobjekt(
            id=1,
            tittel="Test Bolig",
            prisantydning=Decimal('5000000'),
            eierform=Eierform.SELVEIER
        )
        
        assert objekt.id == 1
        assert objekt.tittel == "Test Bolig"
        assert objekt.prisantydning == Decimal('5000000')
        assert objekt.eierform == Eierform.SELVEIER
    
    def test_pris_beregninger(self):
        """Test prisberegninger"""
        objekt = Boligobjekt(
            id=1,
            tittel="Test",
            prisantydning=Decimal('6000000'),
            under_takst_prosent=Decimal('-0.05'),
            over_takst_prosent=Decimal('0.10'),
            eierform=Eierform.SELVEIER
        )
        
        assert objekt.laveste_pris == Decimal('5700000')  # 6M * 0.95
        assert objekt.hoyeste_pris == Decimal('6600000')  # 6M * 1.10
    
    def test_totalkostnad_beregning(self):
        """Test beregning av totalkostnad"""
        objekt = Boligobjekt(
            id=1,
            tittel="Test",
            prisantydning=Decimal('5000000'),
            oppussingsbehov=Decimal('500000'),
            eierform=Eierform.SELVEIER
        )
        
        assert objekt.beregn_totalkostnad() == Decimal('5500000')
        assert objekt.beregn_totalkostnad(Decimal('5200000')) == Decimal('5700000')
    
    def test_er_solgt_property(self):
        """Test er_solgt property"""
        objekt = Boligobjekt(
            id=1,
            tittel="Test",
            prisantydning=Decimal('5000000'),
            eierform=Eierform.SELVEIER
        )
        
        assert not objekt.er_solgt
        
        objekt.gikk_for = Decimal('5100000')
        assert objekt.er_solgt
    
    def test_prisavvik_beregning(self):
        """Test beregning av prisavvik"""
        objekt = Boligobjekt(
            id=1,
            tittel="Test",
            prisantydning=Decimal('5000000'),
            eierform=Eierform.SELVEIER
        )
        
        avvik = objekt.beregn_prisavvik_prosent(Decimal('5250000'))
        assert avvik == Decimal('0.05')  # 5% over prisantydning