"""
Boligobjekt-modell for Rede-applikasjonen
Håndterer eiendomsinformasjon og prissetting
"""

from typing import Optional
from decimal import Decimal
from pydantic import BaseModel, Field, validator, HttpUrl
from enum import Enum

class Eierform(str, Enum):
    """Eierform for boligobjekt"""
    SELVEIER = "selveier"
    BORETTSLAG = "borettslag"
    EIERSEKSJON = "eierseksjon"

class Boligobjekt(BaseModel):
    """Representerer et boligobjekt med alle relevante detaljer"""
    
    id: int = Field(..., description="Unik ID for boligobjektet")
    tittel: str = Field(..., description="Tittel/navn på boligobjektet")
    
    # Prising
    prisantydning: Decimal = Field(..., description="Prisantydning i NOK", gt=0)
    under_takst_prosent: Decimal = Field(default=Decimal('0'), description="Prosentvis avvik under takst (-0.05 = 5% under)")
    over_takst_prosent: Decimal = Field(default=Decimal('0'), description="Prosentvis avvik over takst (0.1 = 10% over)")
    
    # Salgsinformasjon
    gikk_for: Optional[Decimal] = Field(default=None, description="Faktisk salgspris i NOK")
    
    # Eiendomsdetaljer
    eierform: Eierform = Field(..., description="Eierform (selveier/borettslag/eierseksjon)")
    oppussingsbehov: Decimal = Field(default=Decimal('0'), description="Estimert oppussingsbehov i NOK", ge=0)
    gateadresse: Optional[str] = Field(default=None, description="Gateadresse")
    
    # Metadata
    url: Optional[HttpUrl] = Field(default=None, description="URL til eiendomsannonse")
    personlig_score: Optional[int] = Field(default=None, description="Personlig vurdering (0-10)", ge=0, le=10)
    kommentar: Optional[str] = Field(default=None, description="Personlige kommentarer")
    
    @validator('under_takst_prosent', 'over_takst_prosent')
    def valider_prosent(cls, v):
        if v < -1 or v > 1:
            raise ValueError('Prosentavvik må være mellom -1 og 1')
        return v
    
    @property
    def laveste_pris(self) -> Decimal:
        """Beregner laveste estimerte pris"""
        return self.prisantydning * (Decimal('1') + self.under_takst_prosent)
    
    @property
    def hoyeste_pris(self) -> Decimal:
        """Beregner høyeste estimerte pris"""
        return self.prisantydning * (Decimal('1') + self.over_takst_prosent)
    
    @property
    def er_solgt(self) -> bool:
        """Sjekker om objektet er solgt"""
        return self.gikk_for is not None
    
    @property
    def er_selveier(self) -> bool:
        """Sjekker om objektet er selveier"""
        return self.eierform == Eierform.SELVEIER
    
    def beregn_totalkostnad(self, kjopspris: Optional[Decimal] = None) -> Decimal:
        """
        Beregner totalkostnad inkludert kjøpspris og oppussingsbehov
        Bruker prisantydning hvis kjøpspris ikke er oppgitt
        """
        pris = kjopspris or self.prisantydning
        return pris + self.oppussingsbehov
    
    def beregn_prisavvik_prosent(self, faktisk_pris: Decimal) -> Decimal:
        """Beregner prosentvis avvik fra prisantydning"""
        return (faktisk_pris - self.prisantydning) / self.prisantydning
    
    def er_innenfor_budsjett(self, maksbudsjett: Decimal) -> bool:
        """Sjekker om objektet er innenfor maksbudsjett"""
        return self.beregn_totalkostnad() <= maksbudsjett
    
    def __str__(self) -> str:
        status = "SOLGT" if self.er_solgt else "TILGJENGELIG"
        return f"{self.tittel} - {self.prisantydning:,.0f} NOK ({status})"
    
    class Config:
        json_encoders = {
            Decimal: str
        }