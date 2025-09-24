#!/usr/bin/env python3
"""
Data Manager - JSON-based persistence system for user data
Supports multiple users and prepares for email-based authentication
"""

import json
import os
from pathlib import Path
from typing import Optional, Dict, List
from datetime import date
from decimal import Decimal

from src.models.user_data import UserProfile, Person, CurrentProperty, LoanTerms, ExpenseCategories


class DataManager:
    """Manages user data persistence using JSON files"""
    
    def __init__(self, data_directory: str = "data/users"):
        """Initialize data manager with storage directory"""
        self.data_dir = Path(data_directory)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        # Create subdirectories
        self.users_dir = self.data_dir / "profiles"
        self.users_dir.mkdir(exist_ok=True)
        
        # User registry file
        self.user_registry_file = self.data_dir / "user_registry.json"
        
    def _get_user_file_path(self, user_id: str) -> Path:
        """Get the file path for a user's data"""
        # Sanitize user_id for filename (replace @ and . with _)
        safe_user_id = user_id.replace("@", "_at_").replace(".", "_")
        return self.users_dir / f"{safe_user_id}.json"
    
    def _load_user_registry(self) -> Dict[str, Dict]:
        """Load the user registry (metadata about users)"""
        if not self.user_registry_file.exists():
            return {}
        
        try:
            with open(self.user_registry_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError) as e:
            print(f"Warning: Could not load user registry: {e}")
            return {}
    
    def _save_user_registry(self, registry: Dict[str, Dict]) -> bool:
        """Save the user registry"""
        try:
            with open(self.user_registry_file, 'w', encoding='utf-8') as f:
                json.dump(registry, f, indent=2, ensure_ascii=False)
            return True
        except IOError as e:
            print(f"Error saving user registry: {e}")
            return False
    
    def create_default_user_profile(self, user_id: str = "default_user") -> UserProfile:
        """Create a default user profile with sample data"""
        # Default persons (Bjørn and Karen from original app)
        person1 = Person(
            name="Bjørn",
            gross_annual_income=Decimal("1200000"),
            tax_rate_percent=Decimal("36.0"),
            liquid_equity=Decimal("2000000"),
            monthly_savings=Decimal("3000"),
            student_loan_monthly=Decimal("1800"),
            other_loans_monthly=Decimal("0"),
            loan_distribution_percent=Decimal("50"),
            cost_distribution_percent=Decimal("54")
        )
        
        person2 = Person(
            name="Karen",
            gross_annual_income=Decimal("750000"),
            tax_rate_percent=Decimal("30.0"),
            liquid_equity=Decimal("500000"),
            monthly_savings=Decimal("2000"),
            student_loan_monthly=Decimal("2000"),
            other_loans_monthly=Decimal("0"),
            loan_distribution_percent=Decimal("50"),
            cost_distribution_percent=Decimal("46")
        )
        
        # Default current property
        current_property = CurrentProperty(
            purchase_price=Decimal("6500000"),
            purchase_date=date(2018, 3, 15),
            current_loan_balance=Decimal("4390105"),
            current_interest_rate=Decimal("5.13"),
            appraiser_valuation=Decimal("9300000"),
            optimistic_percent=Decimal("10"),
            pessimistic_percent=Decimal("3")
        )
        
        # Default loan terms
        loan_terms = LoanTerms(
            annual_interest_rate=Decimal("5.28"),
            loan_period_years=30,
            current_mortgage_balance=Decimal("4390105")
        )
        
        # Default expense categories (using existing values)
        expense_categories = ExpenseCategories()
        
        return UserProfile(
            user_id=user_id,
            created_date=date.today(),
            last_updated=date.today(),
            people=[person1, person2],
            current_property=current_property,
            property_listings=[],
            loan_terms=loan_terms,
            expense_categories=expense_categories
        )
    
    def user_exists(self, user_id: str) -> bool:
        """Check if a user exists"""
        user_file = self._get_user_file_path(user_id)
        return user_file.exists()
    
    def list_users(self) -> List[str]:
        """List all registered users"""
        registry = self._load_user_registry()
        return list(registry.keys())
    
    def save_user_profile(self, profile: UserProfile) -> bool:
        """Save a user profile to disk"""
        try:
            # Update last_updated timestamp
            profile.last_updated = date.today()
            
            # Save the profile data
            user_file = self._get_user_file_path(profile.user_id)
            with open(user_file, 'w', encoding='utf-8') as f:
                json.dump(profile.to_dict(), f, indent=2, ensure_ascii=False)
            
            # Update user registry
            registry = self._load_user_registry()
            registry[profile.user_id] = {
                'created_date': profile.created_date.isoformat(),
                'last_updated': profile.last_updated.isoformat(),
                'people_count': len(profile.people),
                'has_current_property': profile.current_property is not None,
                'property_listings_count': len(profile.property_listings)
            }
            
            self._save_user_registry(registry)
            
            return True
            
        except (IOError, json.JSONEncodeError) as e:
            print(f"Error saving user profile {profile.user_id}: {e}")
            return False
    
    def load_user_profile(self, user_id: str) -> Optional[UserProfile]:
        """Load a user profile from disk"""
        user_file = self._get_user_file_path(user_id)
        
        if not user_file.exists():
            return None
        
        try:
            with open(user_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            return UserProfile.from_dict(data)
            
        except (IOError, json.JSONDecodeError) as e:
            print(f"Error loading user profile {user_id}: {e}")
            return None
    
    def delete_user_profile(self, user_id: str) -> bool:
        """Delete a user profile"""
        user_file = self._get_user_file_path(user_id)
        
        try:
            if user_file.exists():
                user_file.unlink()
            
            # Remove from registry
            registry = self._load_user_registry()
            if user_id in registry:
                del registry[user_id]
                self._save_user_registry(registry)
            
            return True
            
        except IOError as e:
            print(f"Error deleting user profile {user_id}: {e}")
            return False
    
    def get_or_create_user_profile(self, user_id: str) -> UserProfile:
        """Get existing user profile or create a new one"""
        profile = self.load_user_profile(user_id)
        
        if profile is None:
            profile = self.create_default_user_profile(user_id)
            self.save_user_profile(profile)
        
        return profile
    
    def backup_user_data(self, user_id: str, backup_dir: str = "data/backups") -> bool:
        """Create a backup of user data"""
        backup_path = Path(backup_dir)
        backup_path.mkdir(parents=True, exist_ok=True)
        
        profile = self.load_user_profile(user_id)
        if profile is None:
            return False
        
        try:
            timestamp = date.today().isoformat()
            safe_user_id = user_id.replace("@", "_at_").replace(".", "_")
            backup_file = backup_path / f"{safe_user_id}_{timestamp}.json"
            
            with open(backup_file, 'w', encoding='utf-8') as f:
                json.dump(profile.to_dict(), f, indent=2, ensure_ascii=False)
            
            return True
            
        except IOError as e:
            print(f"Error creating backup for {user_id}: {e}")
            return False
    
    def migrate_legacy_data(self, legacy_file_path: str, user_id: str) -> bool:
        """Migrate data from the old user_settings.json format"""
        try:
            with open(legacy_file_path, 'r', encoding='utf-8') as f:
                legacy_data = json.load(f)
            
            # Create profile with legacy data mapping
            profile = self._convert_legacy_to_profile(legacy_data, user_id)
            
            return self.save_user_profile(profile)
            
        except (IOError, json.JSONDecodeError) as e:
            print(f"Error migrating legacy data: {e}")
            return False
    
    def _convert_legacy_to_profile(self, legacy_data: Dict, user_id: str) -> UserProfile:
        """Convert legacy session state data to new UserProfile format"""
        # This method maps old Norwegian variable names to new English ones
        
        # Extract person data
        people = []
        
        # Person 1 (always exists)
        person1 = Person(
            name=legacy_data.get("navn_0", "Person 1"),
            gross_annual_income=Decimal(str(legacy_data.get("brutto_0", 1200000))),
            tax_rate_percent=Decimal(str(legacy_data.get("skatt_0", 36.0))),
            liquid_equity=Decimal(str(legacy_data.get("egenkapital_0", 2000000))),
            monthly_savings=Decimal(str(legacy_data.get("sparing_0", 3000))),
            student_loan_monthly=Decimal(str(legacy_data.get("studielan_0", 1800))),
            other_loans_monthly=Decimal(str(legacy_data.get("andre_lan_0", 0)))
        )
        people.append(person1)
        
        # Person 2 (if exists)
        if legacy_data.get("navn_1"):
            person2 = Person(
                name=legacy_data.get("navn_1", "Person 2"),
                gross_annual_income=Decimal(str(legacy_data.get("brutto_1", 750000))),
                tax_rate_percent=Decimal(str(legacy_data.get("skatt_1", 30.0))),
                liquid_equity=Decimal(str(legacy_data.get("egenkapital_1", 500000))),
                monthly_savings=Decimal(str(legacy_data.get("sparing_1", 2000))),
                student_loan_monthly=Decimal(str(legacy_data.get("studielan_1", 2000))),
                other_loans_monthly=Decimal(str(legacy_data.get("andre_lan_1", 0)))
            )
            people.append(person2)
        
        # Current property
        current_property = None
        if legacy_data.get("kjopspris_navaerende"):
            purchase_date = legacy_data.get("kjopsdato")
            if isinstance(purchase_date, str):
                purchase_date = date.fromisoformat(purchase_date)
            elif not isinstance(purchase_date, date):
                purchase_date = date(2018, 3, 15)  # Default
                
            current_property = CurrentProperty(
                purchase_price=Decimal(str(legacy_data.get("kjopspris_navaerende", 6500000))),
                purchase_date=purchase_date,
                current_loan_balance=Decimal(str(legacy_data.get("navaerende_huslan_okonomi", 4390105))),
                current_interest_rate=Decimal(str(legacy_data.get("navaerende_rente", 5.13))),
                appraiser_valuation=Decimal(str(legacy_data.get("meglers_verdivurdering", 9300000))),
                optimistic_percent=Decimal(str(legacy_data.get("optimistisk_prosent", 10))),
                pessimistic_percent=Decimal(str(legacy_data.get("pessimistisk_prosent", 3)))
            )
        
        # Loan terms
        loan_terms = LoanTerms(
            annual_interest_rate=Decimal(str(legacy_data.get("aarlig_rente", 5.28))),
            loan_period_years=int(legacy_data.get("laaneperiode_aar", 30)),
            current_mortgage_balance=Decimal(str(legacy_data.get("navaerende_huslan_okonomi", 4390105)))
        )
        
        # Expense categories
        expense_categories = ExpenseCategories(
            electricity=Decimal(str(legacy_data.get("strom", 1500))),
            insurance=Decimal(str(legacy_data.get("forsikringer", 1200))),
            internet_tv=Decimal(str(legacy_data.get("internett_tv", 800))),
            maintenance_fees=Decimal(str(legacy_data.get("felleskostnader", 4600))),
            groceries_monthly=Decimal(str(legacy_data.get("dagligvarer", 10000))),
            specialty_food_annual=Decimal(str(legacy_data.get("delikatesser", 20000))),
            dining_out_annual=Decimal(str(legacy_data.get("uteliv", 25000))),
            coffee_cafes_annual=Decimal(str(legacy_data.get("kaffe_cafe", 15000))),
            public_transport_monthly=Decimal(str(legacy_data.get("transport", 650))),
            fuel_annual=Decimal(str(legacy_data.get("drivstoff", 8000))),
            maintenance_repair_annual=Decimal(str(legacy_data.get("service_reparasjon", 5000))),
            tolls_parking_annual=Decimal(str(legacy_data.get("bompenger", 3000))),
            hobbies_annual=Decimal(str(legacy_data.get("hobby_fritid", 20000))),
            sports_fitness_annual=Decimal(str(legacy_data.get("sport_trening", 14000))),
            entertainment_annual=Decimal(str(legacy_data.get("underholdning", 20000))),
            subscriptions_annual=Decimal(str(legacy_data.get("abonnementer", 3000))),
            travel_vacation_annual=Decimal(str(legacy_data.get("reise_ferie", 120000))),
            health_wellness_annual=Decimal(str(legacy_data.get("helse_velvare", 30000))),
            clothing_accessories_annual=Decimal(str(legacy_data.get("klaer_tilbehor", 10000))),
            gifts_celebrations_annual=Decimal(str(legacy_data.get("gaver_feiringer", 5000))),
            miscellaneous_annual=Decimal(str(legacy_data.get("andre_utgifter", 5000)))
        )
        
        # Property listings (convert objekter if exists)
        property_listings = []
        if legacy_data.get("objekter"):
            for obj in legacy_data["objekter"]:
                # Map old property listing format to new format
                from src.models.user_data import PropertyListing, PropertyType
                
                property_type = PropertyType.FREEHOLD
                if obj.get("eierform") == "borettslag":
                    property_type = PropertyType.COOPERATIVE
                elif obj.get("eierform") == "eierseksjon":
                    property_type = PropertyType.CONDOMINIUM
                
                listing = PropertyListing(
                    id=obj.get("id", 0),
                    title=obj.get("tittel", ""),
                    url=obj.get("url", ""),
                    asking_price=Decimal(str(obj.get("prisantydning", 0))),
                    property_type=property_type,
                    below_valuation_percent=Decimal(str(obj.get("under_takst", -5))),
                    above_valuation_percent=Decimal(str(obj.get("over_takst", 10))),
                    renovation_cost=Decimal(str(obj.get("oppussing", 0))),
                    personal_score=int(obj.get("score", 8)),
                    comments=obj.get("kommentar", ""),
                    active=obj.get("aktiv", True)
                )
                property_listings.append(listing)
        
        return UserProfile(
            user_id=user_id,
            created_date=date.today(),
            last_updated=date.today(),
            people=people,
            current_property=current_property,
            property_listings=property_listings,
            loan_terms=loan_terms,
            expense_categories=expense_categories
        )