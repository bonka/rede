#!/usr/bin/env python3
"""
User Data Models - Professional English naming for the Rede application
"""

from dataclasses import dataclass, asdict
from datetime import date
from decimal import Decimal
from typing import List, Optional, Dict, Any
from enum import Enum


class PropertyType(Enum):
    """Property ownership types"""
    FREEHOLD = "selveier"  # Direct ownership
    COOPERATIVE = "borettslag"  # Housing cooperative
    CONDOMINIUM = "eierseksjon"  # Condominium


@dataclass
class Person:
    """Individual person's financial information"""
    name: str
    gross_annual_income: Decimal
    tax_rate_percent: Decimal
    liquid_equity: Decimal  # Cash available for purchase
    monthly_savings: Decimal
    student_loan_monthly: Decimal
    other_loans_monthly: Decimal
    loan_distribution_percent: Decimal = Decimal("50")  # For couples
    cost_distribution_percent: Decimal = Decimal("50")  # For couples
    
    @property
    def net_monthly_income(self) -> Decimal:
        """Calculate net monthly income after tax"""
        monthly_gross = self.gross_annual_income / 12
        tax_amount = monthly_gross * (self.tax_rate_percent / 100)
        return monthly_gross - tax_amount
    
    @property
    def total_monthly_obligations(self) -> Decimal:
        """Total monthly loan obligations"""
        return self.student_loan_monthly + self.other_loans_monthly


@dataclass
class CurrentProperty:
    """Current property information"""
    purchase_price: Decimal
    purchase_date: date
    current_loan_balance: Decimal
    current_interest_rate: Decimal
    appraiser_valuation: Decimal
    optimistic_percent: Decimal = Decimal("10")  # Percent above valuation
    pessimistic_percent: Decimal = Decimal("3")   # Percent below valuation
    
    @property
    def estimated_equity(self) -> Decimal:
        """Estimated equity based on appraiser valuation"""
        return self.appraiser_valuation - self.current_loan_balance
    
    @property
    def optimistic_value(self) -> Decimal:
        """Optimistic sale price"""
        return self.appraiser_valuation * (1 + self.optimistic_percent / 100)
    
    @property
    def pessimistic_value(self) -> Decimal:
        """Pessimistic sale price"""
        return self.appraiser_valuation * (1 - self.pessimistic_percent / 100)


@dataclass
class PropertyListing:
    """Property listing for potential purchase"""
    id: int
    title: str
    url: str = ""
    asking_price: Decimal = Decimal("0")
    property_type: PropertyType = PropertyType.FREEHOLD
    below_valuation_percent: Decimal = Decimal("-5")  # Expected discount
    above_valuation_percent: Decimal = Decimal("10")  # Buffer for overbidding
    renovation_cost: Decimal = Decimal("0")
    personal_score: int = 8  # 1-10 rating
    comments: str = ""
    active: bool = True


@dataclass
class LoanTerms:
    """Loan terms and conditions"""
    annual_interest_rate: Decimal
    loan_period_years: int
    current_mortgage_balance: Decimal = Decimal("0")


@dataclass
class ExpenseCategories:
    """Monthly and annual expense categories"""
    # Housing expenses (monthly)
    electricity: Decimal = Decimal("1500")
    insurance: Decimal = Decimal("1200") 
    internet_tv: Decimal = Decimal("800")
    maintenance_fees: Decimal = Decimal("4600")  # Felleskostnader
    
    # Food and dining (monthly for groceries, annual for others)
    groceries_monthly: Decimal = Decimal("10000")
    specialty_food_annual: Decimal = Decimal("20000")
    dining_out_annual: Decimal = Decimal("25000")
    coffee_cafes_annual: Decimal = Decimal("15000")
    
    # Transportation (mixed monthly/annual)
    public_transport_monthly: Decimal = Decimal("650")
    fuel_annual: Decimal = Decimal("8000")
    maintenance_repair_annual: Decimal = Decimal("5000")
    tolls_parking_annual: Decimal = Decimal("3000")
    
    # Hobbies and recreation (annual)
    hobbies_annual: Decimal = Decimal("20000")
    sports_fitness_annual: Decimal = Decimal("14000")
    entertainment_annual: Decimal = Decimal("20000")
    subscriptions_annual: Decimal = Decimal("3000")
    
    # Travel and vacation (annual)
    travel_vacation_annual: Decimal = Decimal("120000")
    
    # Personal and health (annual)
    health_wellness_annual: Decimal = Decimal("30000")
    clothing_accessories_annual: Decimal = Decimal("10000")
    gifts_celebrations_annual: Decimal = Decimal("5000")
    miscellaneous_annual: Decimal = Decimal("5000")
    
    @property
    def housing_monthly_total(self) -> Decimal:
        """Total monthly housing expenses"""
        return (self.electricity + self.insurance + 
                self.internet_tv + self.maintenance_fees)
    
    @property
    def food_monthly_total(self) -> Decimal:
        """Total monthly food and dining expenses"""
        annual_food = (self.specialty_food_annual + self.dining_out_annual + 
                      self.coffee_cafes_annual)
        return self.groceries_monthly + (annual_food / 12)
    
    @property
    def transport_monthly_total(self) -> Decimal:
        """Total monthly transportation expenses"""
        annual_transport = (self.fuel_annual + self.maintenance_repair_annual + 
                           self.tolls_parking_annual)
        return self.public_transport_monthly + (annual_transport / 12)
    
    @property
    def recreation_monthly_total(self) -> Decimal:
        """Total monthly recreation expenses"""
        annual_recreation = (self.hobbies_annual + self.sports_fitness_annual + 
                            self.entertainment_annual + self.subscriptions_annual)
        return annual_recreation / 12
    
    @property
    def travel_monthly_total(self) -> Decimal:
        """Monthly travel allocation"""
        return self.travel_vacation_annual / 12
    
    @property
    def personal_monthly_total(self) -> Decimal:
        """Total monthly personal expenses"""
        annual_personal = (self.health_wellness_annual + self.clothing_accessories_annual + 
                          self.gifts_celebrations_annual + self.miscellaneous_annual)
        return annual_personal / 12
    
    @property
    def total_monthly_expenses(self) -> Decimal:
        """Total monthly living expenses"""
        return (self.housing_monthly_total + self.food_monthly_total + 
                self.transport_monthly_total + self.recreation_monthly_total + 
                self.travel_monthly_total + self.personal_monthly_total)


@dataclass
class UserProfile:
    """Complete user profile with all financial data"""
    user_id: str  # Email or unique identifier
    created_date: date
    last_updated: date
    
    # Personal information
    people: List[Person]
    current_property: Optional[CurrentProperty] = None
    property_listings: List[PropertyListing] = None
    loan_terms: LoanTerms = None
    expense_categories: ExpenseCategories = None
    
    def __post_init__(self):
        """Initialize default values after creation"""
        if self.property_listings is None:
            self.property_listings = []
        if self.loan_terms is None:
            self.loan_terms = LoanTerms(
                annual_interest_rate=Decimal("5.28"),
                loan_period_years=30
            )
        if self.expense_categories is None:
            self.expense_categories = ExpenseCategories()
    
    @property
    def total_liquid_equity(self) -> Decimal:
        """Total liquid equity from all people"""
        return sum(person.liquid_equity for person in self.people)
    
    @property
    def total_net_monthly_income(self) -> Decimal:
        """Total net monthly income from all people"""
        return sum(person.net_monthly_income for person in self.people)
    
    @property
    def total_monthly_savings(self) -> Decimal:
        """Total monthly savings from all people"""
        return sum(person.monthly_savings for person in self.people)
    
    @property
    def total_monthly_obligations(self) -> Decimal:
        """Total monthly loan obligations from all people"""
        return sum(person.total_monthly_obligations for person in self.people)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        def decimal_to_str(obj):
            if isinstance(obj, Decimal):
                return str(obj)
            elif isinstance(obj, date):
                return obj.isoformat()
            elif isinstance(obj, PropertyType):
                return obj.value
            elif hasattr(obj, '__dict__'):
                return {k: decimal_to_str(v) for k, v in obj.__dict__.items()}
            elif isinstance(obj, list):
                return [decimal_to_str(item) for item in obj]
            elif isinstance(obj, dict):
                return {k: decimal_to_str(v) for k, v in obj.items()}
            return obj
        
        return decimal_to_str(asdict(self))
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'UserProfile':
        """Create UserProfile from dictionary (JSON deserialization)"""
        def str_to_decimal_and_date(obj):
            if isinstance(obj, dict):
                new_obj = {}
                for k, v in obj.items():
                    if k.endswith('_date') and isinstance(v, str):
                        new_obj[k] = date.fromisoformat(v)
                    elif k == 'property_type' and isinstance(v, str):
                        new_obj[k] = PropertyType(v)
                    elif isinstance(v, str) and v.replace('.', '').replace('-', '').isdigit():
                        # Try to convert string numbers to Decimal
                        try:
                            new_obj[k] = Decimal(v)
                        except:
                            new_obj[k] = v
                    elif isinstance(v, (dict, list)):
                        new_obj[k] = str_to_decimal_and_date(v)
                    else:
                        new_obj[k] = v
                return new_obj
            elif isinstance(obj, list):
                return [str_to_decimal_and_date(item) for item in obj]
            return obj
        
        processed_data = str_to_decimal_and_date(data)
        
        # Reconstruct the nested objects
        people = [Person(**person_data) for person_data in processed_data['people']]
        
        current_property = None
        if processed_data.get('current_property'):
            current_property = CurrentProperty(**processed_data['current_property'])
        
        property_listings = []
        if processed_data.get('property_listings'):
            property_listings = [PropertyListing(**listing_data) 
                               for listing_data in processed_data['property_listings']]
        
        loan_terms = None
        if processed_data.get('loan_terms'):
            loan_terms = LoanTerms(**processed_data['loan_terms'])
        
        expense_categories = None
        if processed_data.get('expense_categories'):
            expense_categories = ExpenseCategories(**processed_data['expense_categories'])
        
        return cls(
            user_id=processed_data['user_id'],
            created_date=processed_data['created_date'],
            last_updated=processed_data['last_updated'],
            people=people,
            current_property=current_property,
            property_listings=property_listings,
            loan_terms=loan_terms,
            expense_categories=expense_categories
        )