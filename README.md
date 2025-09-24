# 🏠 Rede - Norwegian Property Purchase Analysis Tool

[![Version](https://img.shields.io/badge/version-0.9.0-blue.svg)](RELEASE_NOTES.md)
[![Python](https://img.shields.io/badge/python-3.8+-green.svg)](https://python.org)
[![Streamlit](https://img.shields.io/badge/streamlit-1.28+-red.svg)](https://streamlit.io)
[![License](https://img.shields.io/badge/license-MIT-yellow.svg)](LICENSE)

Rede er et profesjonelt webbasert verktøy for analyse av boligkjøp i det norske markedet. Applikasjonen tilbyr omfattende finansiell analyse, sammenligning av eiendommer og detaljerte anbefalinger for boligkjøpere.

*Rede is a professional web-based tool for property purchase analysis in the Norwegian market, offering comprehensive financial analysis, property comparison, and detailed recommendations for homebuyers.*

## ✨ Features (v0.9.0)

### 🔐 Multi-User Authentication
- **Secure login system** with email/password authentication
- **Password strength validation** and secure storage (PBKDF2 hashing)
- **Session management** with 7-day token expiration
- **Account settings** with password change functionality
- **User data isolation** - each user's data is completely separate

### 🏠 Property Management
- **Multiple property tracking** with comprehensive details
- **Property scoring system** (1-10 rating scale)  
- **URL linking** to property listings for easy reference
- **Three price scenarios** per property (asking price, optimistic, pessimistic)
- **Property type support** (selveier, borettslag, eierseksjon)
- **Renovation cost tracking**

### 💰 Financial Analysis
- **Current property equity** calculation with inflation adjustment
- **Personal financial profiles** for individuals or couples
- **Comprehensive expense tracking** across 6 categories:
  - 🏠 **Housing**: Electricity, insurance, internet, maintenance fees
  - 🍽️ **Food & Dining**: Groceries, restaurants, specialty foods, cafés
  - 🚗 **Transport**: Public transport, fuel, maintenance, tolls/parking
  - 🎨 **Recreation**: Hobbies, sports, entertainment, subscriptions
  - ✈️ **Travel**: Vacation and travel expenses
  - 🧑‍💼 **Personal**: Health, clothing, gifts, miscellaneous

### 📊 Advanced Analytics
- **Multi-scenario analysis** for each property
- **Loan-to-value calculations** with risk indicators
- **Monthly cash flow analysis** per person
- **Affordability assessments** with personalized recommendations
- **Transaction cost calculations** (document fees, legal costs)
- **Risk assessment** (equity ratios, cash flow, debt ratios)

### 👥 Couple Support
- **Dual-person financial profiles** with individual income/expense tracking
- **Customizable loan distribution** between partners
- **Flexible cost sharing** with interactive sliders
- **Individual affordability** calculations and breakdowns

## 🚀 Quick Start

### Installation

1. **Clone the repository**
```bash
git clone https://github.com/yourusername/rede.git
cd rede
```

2. **Install dependencies**
```bash
pip install streamlit pandas python-dateutil
```

3. **Run the application**
```bash
streamlit run web_app_v2.py
```

4. **Access the app**
Open your browser and go to `http://localhost:8501`

### First Time Setup

1. **Create Account**: Click "Opprett konto" and register with email/password
2. **Login**: Use your credentials to access the application
3. **Enter Property Data**: Add your current property information in "Eiendeler"
4. **Add Target Properties**: Use "Boliger" to add properties you're considering
5. **Configure Finances**: Set up income, expenses, and loan terms in "Økonomi"
6. **Analyze Results**: View comprehensive analysis in "Resultater"

## 🌐 What's New in v0.9.0

### 🆕 Major Updates
- **Complete system refactor** with professional English codebase
- **Multi-user authentication** with secure login system
- **Persistent data storage** with automatic backups
- **Enhanced financial analysis** with risk indicators
- **Improved user interface** with better navigation
- **Norwegian market optimization** with proper increment steps

### 🔧 Technical Improvements
- **Modular architecture** with clean separation of concerns
- **Type hints** throughout codebase
- **Comprehensive error handling** with user-friendly messages
- **Professional data models** using Python dataclasses
- **Security enhancements** with PBKDF2 password hashing

See [RELEASE_NOTES.md](RELEASE_NOTES.md) for complete details.

## 📊 Usage Guide

### Property Analysis Workflow

1. **Current Property Setup**
   - Enter your current property's purchase price and date
   - Add the current loan balance and interest rate
   - Input the latest appraisal/market valuation
   - System calculates equity and inflation-adjusted value

2. **Target Property Management**
   - Add properties you're considering purchasing
   - Set asking prices and expected price ranges
   - Rate each property (1-10 scale) based on your preferences
   - Include renovation costs if applicable

3. **Financial Configuration**
   - Enter personal income and tax information
   - Configure monthly living expenses across all categories
   - Set loan terms (interest rate, period)
   - For couples: customize loan and cost distribution

4. **Results Analysis**
   - Compare multiple properties side-by-side
   - View detailed affordability calculations
   - Assess risk indicators and financial health
   - Get personalized recommendations

## 📁 Project Structure

```
rede/
├── web_app_v2.py                 # Main Streamlit application
├── src/                          # Source code modules
│   ├── auth/                     # Authentication system
│   ├── models/                   # Data models
│   ├── storage/                  # Data persistence
│   ├── session/                  # Session management
│   ├── ui/                       # User interface components
│   ├── beregninger/              # Financial calculations
│   └── utils/                    # Utility functions
├── data/                         # User data storage (created at runtime)
│   ├── auth/                     # Authentication data
│   ├── users/                    # User profile data
│   └── backups/                  # Automatic backups
├── RELEASE_NOTES.md             # Version 0.9.0 features and changes
├── CODE_REVIEW.md               # Code quality analysis
└── README.md                    # This file
```

## ⚙️ Configuration

### Norwegian Market Defaults
- **Property Values**: 5-15 million NOK range
- **Interest Rates**: 5.28% (current Norwegian average)
- **Loan Period**: 30 years standard
- **Property Increments**: 50,000 NOK steps
- **Income Increments**: 10,000 NOK steps

### Supported Property Types
- **Selveier** (Freehold) - 2.5% document fee
- **Borettslag** (Cooperative) - 0% document fee
- **Eierseksjon** (Condominium) - 0% document fee

## 🔒 Security & Privacy

### Data Protection
- **Local storage only**: All data stored locally in JSON files
- **User isolation**: Complete separation between user accounts
- **No cloud dependencies**: No external data transmission
- **Automatic backups**: Regular backup creation for data safety

### Authentication Security
- **PBKDF2 password hashing** with salt (100,000 iterations)
- **Secure session tokens** with automatic expiration
- **Password strength requirements** enforced
- **Session cleanup** removes expired tokens automatically

## 🔮 Roadmap

### Version 1.0 (Planned)
- [ ] **Database migration**: SQLite for better performance
- [ ] **PDF export**: Generate detailed analysis reports
- [ ] **Mobile optimization**: Responsive design improvements
- [ ] **Unit test suite**: Comprehensive test coverage
- [ ] **API endpoints**: REST API for external integrations

### Version 1.1+ (Future)
- [ ] **Multi-language support**: English interface option
- [ ] **Market data integration**: Automatic property valuations
- [ ] **Email notifications**: Property price alerts
- [ ] **Advanced analytics**: Market trend analysis
- [ ] **Cloud deployment**: Docker containerization

## 🤝 Contributing

We welcome contributions! Please read our contributing guidelines:

### Development Setup
1. Fork the repository
2. Create a feature branch: `git checkout -b feature-name`
3. Install dependencies: `pip install -r requirements.txt`
4. Make your changes with proper documentation
5. Test thoroughly with various user scenarios
6. Submit a pull request with a clear description

### Code Standards
- **Type hints**: Required for all new functions
- **Documentation**: Docstrings for all classes and methods
- **Comments**: Norwegian for UI elements, English for business logic
- **Testing**: Include tests for new functionality

## 📞 Support

### Getting Help
- **GitHub Issues**: Report bugs and feature requests
- **Documentation**: Check RELEASE_NOTES.md and CODE_REVIEW.md
- **Community**: Join discussions in GitHub Discussions

### Bug Reports
When reporting bugs, please include:
- Steps to reproduce the issue
- Expected vs actual behavior
- Browser and Python version
- Any error messages or screenshots

## 📜 Documentation

- **[RELEASE_NOTES.md](RELEASE_NOTES.md)**: Complete v0.9.0 feature documentation
- **[CODE_REVIEW.md](CODE_REVIEW.md)**: Technical analysis and code quality metrics
- **[WARP.md](WARP.md)**: Project context and development background

## 📋 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- **Norwegian Statistics Bureau (SSB)** for expense category data
- **Streamlit community** for excellent documentation and examples
- **Norwegian real estate professionals** for market insights and validation

---

**Rede v0.9.0** - Professional Norwegian Property Purchase Analysis  
Made with ❤️ for the Norwegian real estate market  
© 2025 Rede Development Team
