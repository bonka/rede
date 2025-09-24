"""
Person-modell for Rede-applikasjonen
Håndterer personopplysninger, inntekt og økonomiske data
"""

from typing import Optional
from decimal import Decimal
from pydantic import BaseModel, Field, validator
from datetime import date

class Person(BaseModel):
    """Representerer en person med økonomiske opplysninger"""
    
    navn: str = Field(..., description="Navn på person")
    brutto_aarsinntekt: Decimal = Field(..., description="Brutto årsinntekt i NOK", gt=0)
    skatteprosent: Decimal = Field(..., description="Skatteprosent (0-1)", ge=0, le=1)
    egenkapital: Decimal = Field(default=Decimal('0'), description="Tilgjengelig egenkapital i NOK", ge=0)
    
    # Månedlige faste kostnader
    studielan_maaned: Optional[Decimal] = Field(default=Decimal('0'), description="Månedlig studielån i NOK", ge=0)
    andre_lan_maaned: Optional[Decimal] = Field(default=Decimal('0'), description="Andre månedlige lån i NOK", ge=0)
    maanedlig_sparing: Optional[Decimal] = Field(default=Decimal('0'), description="Månedlig sparing i NOK", ge=0)
    
    # Fordelingsnøkler (0-1)
    fordelingsnokkel_lan: Decimal = Field(default=Decimal('0.5'), description="Andel av boliglån (0-1)", ge=0, le=1)
    fordelingsnokkel_kostnader: Decimal = Field(default=Decimal('0.5'), description="Andel av faste kostnader (0-1)", ge=0, le=1)
    
    @validator('skatteprosent')
    def valider_skatteprosent(cls, v):
        if v < 0 or v > 1:
            raise ValueError('Skatteprosent må være mellom 0 og 1')
        return v
    
    @property
    def netto_aarsinntekt(self) -> Decimal:
        """Beregner netto årsinntekt"""
        return self.brutto_aarsinntekt * (Decimal('1') - self.skatteprosent)
    
    @property
    def netto_maanedsinntekt(self) -> Decimal:
        """Beregner netto månedsinntekt"""
        return self.netto_aarsinntekt / Decimal('12')
    
    @property
    def totale_maanedlige_lan(self) -> Decimal:
        """Beregner totale månedlige lånebetalinger (ekskl. boliglån)"""
        return self.studielan_maaned + self.andre_lan_maaned
    
    def beregn_disponibelt_belop_etter_faste_kostnader(
        self, 
        faste_kostnader_totalt: Decimal,
        boliglan_maaned: Decimal = Decimal('0')
    ) -> Decimal:
        """
        Beregner disponibelt beløp etter faste kostnader og boliglån
        """
        personens_andel_faste = faste_kostnader_totalt * self.fordelingsnokkel_kostnader
        personens_andel_boliglan = boliglan_maaned * self.fordelingsnokkel_lan
        
        return (
            self.netto_maanedsinntekt 
            - personens_andel_faste 
            - personens_andel_boliglan
            - self.totale_maanedlige_lan
        )
    
    def __str__(self) -> str:
        return f"{self.navn} (Netto: {self.netto_maanedsinntekt:,.0f} NOK/mnd)"
    
    class Config:
        json_encoders = {
            Decimal: str
        }