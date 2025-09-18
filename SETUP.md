# 🚀 Quick Setup Guide - ARS Electricity Billing System

## Prerequisites
- **Python 3.8+** installed
- **MySQL 8.0+** installed and running
- **Git** installed
- **Tesseract OCR** installed

### Install Tesseract OCR
- **Windows**: Download from [GitHub](https://github.com/UB-Mannheim/tesseract/wiki) and add to PATH
- **macOS**: `brew install tesseract`
- **Linux**: `sudo apt install tesseract-ocr`

## 📦 Installation Steps

### 1. Clone Repository
```bash
git clone https://github.com/yourusername/ars-electricity-billing.git
cd ars-electricity-billing
```

### 2. Create Virtual Environment
```bash
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Database Setup

#### Create Database
```sql
CREATE DATABASE electricity_billing_db;
```

#### Configure Database Connection
1. Copy `config.sample.json` to `config.json`
2. Update database credentials in `config.json`:
```json
{
    "host": "localhost",
    "user": "root",
    "password": "your_mysql_password",
    "database": "electricity_billing_db"
}
```

#### Import Database Schema
```bash
mysql -u root -p electricity_billing_db < database/FINAL_DATABASE_SETUP.sql
```

### 5. Create Required Directories
```bash
mkdir -p uploads
mkdir -p logs
mkdir -p files/export
```

### 6. Verify Installation
```bash
python verify_setup.py
```

### 7. Start Application
```bash
python app.py
```

Access the application at: **http://localhost:5000**

## 🔐 Default Login Credentials

### Admin Access
- **Username**: admin
- **Password**: admin123

### Test Customer
- **Consumer No**: 150800100400
- **Password**: Use the consumer number

## 🛠️ Troubleshooting

### Common Issues

1. **MySQL Connection Error**
   - Ensure MySQL service is running
   - Check credentials in `config.json`

2. **Tesseract Not Found**
   - Verify Tesseract is installed and in PATH
   - Windows: Add `C:\Program Files\Tesseract-OCR` to PATH

3. **Permission Denied on uploads/**
   - Create directory: `mkdir uploads`
   - Set permissions: `chmod 755 uploads`

4. **Import Errors**
   - Ensure virtual environment is activated
   - Run: `pip install -r requirements.txt`

## 📚 Next Steps

1. Check out the full [README.md](README.md) for detailed documentation
2. Explore the `/admin` panel for system management
3. Test the OCR functionality with sample meter images
4. Configure email settings for automated notifications

## 🆘 Need Help?

- **Issues**: Create an issue on GitHub
- **Documentation**: See [README.md](README.md)
- **Email**: support@company.com

---

⚡ **Ready to bill smarter with AI-powered OCR!** ⚡
