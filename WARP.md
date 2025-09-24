# WARP.md

This file provides guidance to WARP (warp.dev) when working with code in this repository.

## About Rede

Rede is a Norwegian housing purchase analysis service that replicates and modernizes the functionality of an Excel spreadsheet called "Boligjakt 3.1". It provides comprehensive financial analysis for real estate purchases in Norway, with all interfaces in Norwegian and amounts handled in NOK currency.

## Commands

### Development and Testing
```bash
# Install dependencies
pip install -r requirements.txt

# Run the main CLI application
python main.py

# Run specific CLI commands
python main.py start          # Start interactive analysis
python main.py objekter       # List available properties
python main.py analyser [id]  # Analyze specific property
python main.py web           # Start Streamlit web interface
python main.py eksporter file.json --format json  # Export analysis

# Run tests
pytest tester/

# Run single test file
pytest tester/test_modeller.py

# Code formatting (if black is installed)
black src/ tester/

# Linting (if flake8 is installed)
flake8 src/ tester/
```

### System Validation
The application has built-in system requirements checking via `src.utils.validering.sjekk_systemkrav()` which validates Python version and required packages.

## Architecture

### Core Models (src/modeller/)
- **Person**: Handles individual financial data with income, taxes, equity, and expense distribution keys
- **Boligobjekt**: Property objects with pricing, ownership type, renovation needs, and personal scoring
- Uses Pydantic for validation with Norwegian-specific business rules

### Financial Calculations (src/beregninger/)
- **finans.py**: Implements Excel-equivalent PMT functions for loan calculations
- Precise decimal arithmetic throughout to match Excel financial calculations
- Supports compound interest, remaining loan balance calculations, and loan-to-value ratios
- Document tax calculation (2.5% for freehold properties, 0% for leasehold)

### User Interfaces (src/grensesnitt/)
- **cli.py**: Rich-based CLI with Typer framework, Norwegian language interface
- **web.py**: Streamlit-based web interface (referenced but not implemented in visible files)

### Utilities (src/utils/)
- **validering.py**: Norwegian-specific validation (NOK amounts, percentage validation, system checks)
- Norwegian number formatting with proper thousand separators and decimal commas

### Data Layer
- JSON-based data storage in `data/` directory
- Example data includes Norwegian person names, property addresses, and realistic NOK amounts
- Supports multiple people with expense distribution keys for shared purchases

## Key Features

### Financial Modeling
- **PMT Functions**: Excel-accurate loan payment calculations
- **Scenario Analysis**: Compare multiple purchase scenarios (price estimate, market variations, stress tests)
- **Cost Distribution**: Flexible sharing of costs between multiple persons
- **Risk Analysis**: Stress testing with higher interest rates and prices

### Norwegian Localization
- All interfaces in Norwegian language
- NOK currency formatting with Norwegian conventions (spaces as thousand separators, comma as decimal)
- Norwegian property law considerations (selveier vs ikke-selveier, document tax)
- Realistic Norwegian salary and property price ranges

### Property Analysis
- Price range estimation (under/over appraisal percentages)
- Personal scoring system (1-10 scale)
- Renovation cost tracking
- Transaction cost calculations including Norwegian-specific fees

## Testing

The project uses pytest for testing:
- Test files are in `tester/` directory
- Tests cover core models with Norwegian-specific scenarios
- Financial calculation tests validate against expected Norwegian loan scenarios
- Uses Decimal arithmetic throughout for financial precision

## Data Format

### Property Objects
Properties are stored with Norwegian-specific fields like `eierform` (ownership type), `prisantydning` (price indication), and support for Norwegian addresses and property URLs.

### Person Data
Includes Norwegian tax calculations, distribution keys for shared expenses, and typical Norwegian financial scenarios (student loans, etc.).

## Development Notes

- The codebase emphasizes financial accuracy with Decimal arithmetic throughout
- Norwegian business logic is embedded in validation functions
- CLI interface uses Rich for beautiful terminal output with Norwegian text
- Property scoring and analysis is designed around Norwegian real estate practices
- All monetary calculations are designed to match Excel financial functions exactly

## Error Handling

The application includes robust validation:
- System requirements checking on startup
- Norwegian-specific input validation (tax percentages, loan amounts in NOK)
- Graceful error messages in Norwegian language
- Input sanitization for Norwegian number formats