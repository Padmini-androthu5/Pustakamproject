# Pustakam Project - Setup & Bug Fixes Guide

## ✅ Bugs Fixed

### 1. **Duplicate Model Definitions** (CRITICAL)
**Problem**: Models were defined in both `mysite/models.py` and `books/models.py`
- This caused ImportError when root-level files tried to import models
- Django only recognizes models in registered apps (books app)

**Solution**:
- ✅ Deleted redundant `mysite/models.py`
- ✅ Updated imports in all root-level files:
  - `admin.py`: `from books.models import ...`
  - `forms.py`: `from books.models import ...`
  - `views.py`: `from books.models import ...`
  - `signals.py`: `from books.models import ...`

### 2. **Duplicate Signal Handlers** (CRITICAL)
**Problem**: Signal handlers in both `mysite/signals.py` and `books/signals.py`
- Root-level signals were not being used
- Confusion about signal execution

**Solution**:
- ✅ Deleted redundant `mysite/signals.py`
- ✅ All signals now centralized in `books/signals.py`
- ✅ Properly loaded via `books/apps.py` `ready()` method

### 3. **Cleanup**
- ✅ Removed 20+ backup/patch ZIP files
- ✅ Removed old utility and verification scripts
- ✅ Removed temporary HTML files
- ✅ Removed extracted_verification directory
- ✅ Removed report documents

---

## 📋 System Requirements

- **Python**: 3.8+
- **pip**: Python package manager
- **Database**: SQLite3 (included with Python)
- **Virtual Environment**: Recommended

---

## 🚀 Installation Steps

### 1. **Install Python** (If not already installed)

**Windows**:
- Download from [python.org](https://www.python.org/downloads/)
- ⚠️ **Important**: Check "Add Python to PATH" during installation
- Verify: `python --version`

### 2. **Set up Virtual Environment**

```bash
# Navigate to project directory
cd c:\Users\justa\Downloads\mysite_complete\mysite

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate

# On macOS/Linux:
source venv/bin/activate
```

### 3. **Install Dependencies**

```bash
pip install -r requirements.txt
```

### 4. **Set Up Environment Variables**

The `.env` file already contains necessary configurations:
- `DEBUG=False` → Set to `True` for development
- `CLOUDINARY_*` → Already configured for media storage
- `EMAIL_*` → Already configured for notifications

For development, you can change DEBUG:
```
DEBUG=True
```

### 5. **Run Migrations**

```bash
python manage.py makemigrations
python manage.py migrate
```

### 6. **Create Superuser** (Admin Account)

```bash
python manage.py createsuperuser
# Follow prompts to create admin account
```

### 7. **Collect Static Files** (For Production)

```bash
python manage.py collectstatic --noinput
```

### 8. **Run Development Server**

```bash
python manage.py runserver
```

Access the application at: `http://127.0.0.1:8000/`

Admin panel at: `http://127.0.0.1:8000/admin/`

---

## 📁 Project Structure (After Fixes)

```
mysite/
├── books/                   # Main Django app
│   ├── models.py           # ✅ All models centralized here
│   ├── views.py            # All view logic
│   ├── urls.py             # URL routing
│   ├── forms.py            # Form definitions
│   ├── admin.py            # Admin configuration
│   ├── signals.py          # ✅ All signal handlers
│   ├── backends.py         # Custom auth backend
│   ├── utils.py            # Utility functions
│   ├── context_processors.py
│   ├── apps.py
│   └── migrations/         # Database migrations
│
├── pustakam/               # Project settings
│   ├── settings.py         # Main configuration
│   ├── urls.py             # Main URL config
│   ├── wsgi.py
│   └── asgi.py
│
├── templates/              # HTML templates
├── static/                 # CSS, JS, images
├── media/                  # User uploads
├── manage.py              # Django management script
├── db.sqlite3             # Database (created after migrations)
├── requirements.txt       # Python dependencies
├── .env                   # Environment variables
└── Procfile               # Heroku deployment config
```

---

## ✨ Key Features

- **User Authentication**: Email-based login, OTP verification
- **Book Management**: Upload, browse, and request books
- **Shopping Cart**: Add books to cart, checkout
- **Seller Dashboard**: Manage uploaded books
- **Wishlist**: Save favorite books
- **Ratings & Reviews**: Community feedback
- **Wallet System**: User balance tracking
- **Dispute Resolution**: Handle transaction conflicts
- **Badge System**: Reward active users
- **Cloudinary Integration**: Cloud-based media storage

---

## 🐛 Testing the Installation

Run these commands to verify everything works:

```bash
# Check Django setup
python manage.py check

# List migrations status
python manage.py showmigrations

# Run tests
python manage.py test

# Run development server
python manage.py runserver
```

---

## 📧 Email Configuration

The project uses Django's email backend. For full functionality:

1. Ensure `EMAIL_HOST_USER` is set in `.env`
2. For Gmail, use [App Passwords](https://support.google.com/accounts/answer/185833)
3. Configure SMTP settings in `settings.py` if needed

---

## 🚀 Deployment (Production)

For Heroku deployment:

```bash
heroku login
heroku create your-app-name
git push heroku main
heroku run python manage.py migrate
heroku run python manage.py createsuperuser
```

---

## ✅ Verification Checklist

- [ ] Python installed and in PATH
- [ ] Virtual environment created and activated
- [ ] Dependencies installed (`pip install -r requirements.txt`)
- [ ] Migrations run (`python manage.py migrate`)
- [ ] Superuser created
- [ ] Development server starts without errors
- [ ] Can access admin panel at `/admin/`
- [ ] Can access home page at `/`

---

## 🔧 Common Issues & Solutions

| Issue | Solution |
|-------|----------|
| `ModuleNotFoundError: No module named 'books'` | Ensure you're in project directory and venv is activated |
| `ImportError: cannot import name 'X' from 'books.models'` | Run `python manage.py migrate` |
| Database locked | Delete `db.sqlite3` and re-run migrations |
| Static files not loading | Run `python manage.py collectstatic` |
| Email not sending | Check `.env` EMAIL credentials |

---

## 📞 Support

For issues or questions:
1. Check Django documentation: https://docs.djangoproject.com/
2. Verify all imports use `from books.models import ...`
3. Ensure `.env` file has all required variables
4. Run `python manage.py check` to identify issues

---

**Project Status**: ✅ Ready to Run

All critical bugs have been fixed. The project is now properly structured and ready for deployment.
