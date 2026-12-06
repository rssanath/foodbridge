# FoodBridge — Smart Surplus Food Redistribution Platform

**FoodBridge** is a modern, responsive, full-stack web application connecting commercial restaurants, caterers, and food businesses with verified non-profits (NGOs), soup kitchens, and community shelters to eliminate food waste and nourish underprivileged communities.

---

## 🌟 Demo Credentials

FoodBridge comes pre-seeded with realistic demonstration accounts. You can also use the **"One-Click Demo Login"** buttons on the login page:

| Role | Email | Password | Organization | Status |
| :--- | :--- | :--- | :--- | :--- |
| **Restaurant** | `restaurant@foodbridge.org` | `password123` | The Green Bistro | Verified |
| **NGO** | `ngo@foodbridge.org` | `password123` | Helping Hands Foundation | Verified |
| **Admin** | `admin@foodbridge.org` | `admin123` | Platform Administrator | Super Admin |
| *Restaurant (Pending)* | `seoulkitchen@foodbridge.org` | `password123` | Seoul Korean BBQ | Pending Review |
| *NGO (Pending)* | `citycare@foodbridge.org` | `password123` | City Care Relief | Pending Review |

---

## 🚀 Key Features

### 1. Public Landing Page & Discovery Feed
- **Hero Section:** "Good Food Should Never Go to Waste" with quick action CTA buttons for food donors and charities.
- **Dynamic Impact Statistics:** Rescued meals, kilograms diverted from landfills, CO₂ emissions prevented, and water conserved—calculated dynamically from verified collections.
- **Urgency-First Public Feed:** Real-time surplus listings with countdown timers, dietary badges (Veg, Non-Veg, Vegan), and pickup windows.
- **3-Step How It Works:** Clear visual guide illustrating kitchen listings, urgency matching, and secure OTP handovers.

### 2. Authentication & Governance
- Role-based registration for **Restaurants** (food donors) and **NGOs** (food recipients).
- Dedicated profile fields (FSSAI license, charity registration ID, meal capacities, physical addresses).
- **Administrative Verification Queue:** Newly registered entities require admin verification before full listing or reservation capabilities unlock.
- Password hashing with PBKDF2/Werkzeug, protected session management, and custom decorators (`@login_required`, `@role_required`, `@verified_only`).

### 3. Restaurant Portal
- **Dashboard:** Real-time statistics (total listings, available surplus, reserved batches, completed collections, meals rescued).
- **Add Food Donation:** Categorized listings (Cooked Meals, Bakery, Packaged Goods, Produce, Dairy, Beverages) with preparation times, pickup deadlines, consumption cutoffs, allergen declarations, and storage requirements.
- **My Listings:** Interactive management with status filtering (`Available`, `Partially Reserved`, `Fully Reserved`, `Collected`, `Cancelled`).
- **Reservation Approval:** Accept or decline NGO reservation requests; approving instantly generates a 6-digit **Pickup OTP**.
- **Collection Handover:** Verify NGO volunteers on arrival via OTP code, log collector name and notes, and finalize donation status.
- **Impact & ESG:** Automated environmental calculations with monthly rescued meal charts.

### 4. NGO Portal
- **Dashboard:** Active pickup alerts, recommended nearby surplus batches, and distribution metrics.
- **Smart Donation Discovery:** Advanced urgency-based matching algorithm that ranks donations by time-remaining until expiry, geographic proximity to the NGO's hub, and batch size.
- **Multi-Factor Filters:** Filter by category, dietary classification (Vegetarian, Vegan, Non-Veg), location, urgency (🔴 Urgent < 3 hrs, 🟠 Moderate < 8 hrs, 🟢 Available > 8 hrs), and minimum quantity.
- **Partial Reservation System:** Non-profits can claim the exact portion quantity needed without monopolizing large surplus batches.
- **Chain-of-Custody Tracking:** Visual stepper timeline (Listed ➔ Reserved ➔ Handover & OTP ➔ Confirmed) with volunteer handover reporting.
- **Impact & Distribution Reports:** Monthly delivery trends and community meals served.

### 5. Administrator Control Center
- **System Governance:** Platform overview of all users, pending verifications, donations, and collections.
- **Verification Review Queue:** Detailed inspection of business licenses, NGO registration documents, and verification notes.
- **User Management:** Search, filter by role/status, approve, reject, or suspend/reactivate accounts.
- **Logistics Oversight:** Real-time monitoring of all active surplus batches, reservations, and handovers.
- **Complaint & Dispute System:** End-to-end ticketing system for food safety disputes, temperature alerts, and delivery feedback with status workflows (`Open`, `In Review`, `Resolved`, `Dismissed`).
- **Visual Analytics:** Interactive Chart.js graphs displaying 6-month meal rescue trends, surplus category distributions, and partner participation leaderboards.
- **Audit Logs:** Full system activity stream tracking events across all actors.

---

## 🛠️ Technology Stack

- **Backend:** Python 3.11+, Flask
- **ORM / Database:** Flask-SQLAlchemy (SQLite for development, seamless zero-code switch to PostgreSQL via `DATABASE_URL`)
- **Authentication:** Werkzeug security password hashing & secure Flask session management
- **Frontend:** HTML5, CSS3, JavaScript (ES6)
- **UI Framework & Styling:** Bootstrap 5.3.3, Bootstrap Icons, Custom Design System with forest green branding (`#16423c`)
- **Data Visualizations:** Chart.js 4.4.1

---

## 📋 Project Structure

```
FoodBridge/
├── app/
│   ├── __init__.py             # Flask application factory, context processors & filters
│   ├── models.py               # SQLAlchemy models (User, Restaurant, NGO, FoodDonation, Reservation, etc.)
│   ├── auth/                   # Authentication blueprint (Login, Register, Logout, RBAC)
│   │   ├── __init__.py
│   │   ├── routes.py
│   │   └── decorators.py       # RBAC & verification decorators
│   ├── main/                   # Public landing page, about, donations feed & support
│   │   ├── __init__.py
│   │   └── routes.py
│   ├── restaurant/             # Restaurant portal blueprint (listings, reservations, handover)
│   │   ├── __init__.py
│   │   └── routes.py
│   ├── ngo/                    # NGO portal blueprint (smart browse, reservations, tracking)
│   │   ├── __init__.py
│   │   └── routes.py
│   ├── admin/                  # Administrative governance blueprint
│   │   ├── __init__.py
│   │   └── routes.py
│   ├── services/
│   │   ├── matching.py         # Smart urgency & proximity ranking engine
│   │   └── impact.py           # ESG, meal conversion & environmental metric calculators
│   ├── static/
│   │   ├── css/style.css       # Custom FoodBridge design system
│   │   └── js/main.js          # Auto-dismiss alerts, 1-click demo helpers, form interactions
│   └── templates/              # Jinja2 template hierarchy
│       ├── base.html
│       ├── index.html
│       ├── about.html
│       ├── how_it_works.html
│       ├── public_donations.html
│       ├── auth/
│       ├── restaurant/
│       ├── ngo/
│       ├── admin/
│       └── shared/
├── config.py                   # Environment & database configuration
├── run.py                      # Application entry point
├── seed.py                     # Realistic demonstration database seeder
├── test_app.py                 # Automated unit and integration test suite
├── requirements.txt            # Python dependencies
├── .env.example                # Sample environment configuration
└── README.md                   # Documentation
```

---

## 💻 Local Setup & Installation

### 1. Clone or Open the Repository
```bash
cd FoodBridge
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Initialize & Seed Demo Database
```bash
python seed.py
```
This populates the database with restaurants, NGOs, active donations with urgency countdowns, reservations, and collections.

### 4. Run the Application
```bash
python run.py
```
Open your browser and navigate to:
**[http://127.0.0.1:5000](http://127.0.0.1:5000)**

---

## 🐘 PostgreSQL Configuration (Optional)

By default, FoodBridge runs locally on SQLite without needing external database servers installed. To run with **PostgreSQL**:

1. Install PostgreSQL and create a database:
   ```sql
   CREATE DATABASE foodbridge_db;
   ```
2. Set your environment variable:
   ```bash
   # Windows PowerShell
   $env:DATABASE_URL="postgresql://username:password@localhost:5432/foodbridge_db"

   # Linux / macOS
   export DATABASE_URL="postgresql://username:password@localhost:5432/foodbridge_db"
   ```
3. Run `python seed.py` and `python run.py`. The application automatically detects `DATABASE_URL` and connects via SQLAlchemy.

---

## 🧪 Running Automated Tests

A comprehensive integration test suite verifies public routes, role-based access restrictions, donation creation, partial reservation quantities, OTP generation, and collection handovers:

```bash
python test_app.py
```

---

## ☁️ Deploying on Render

This repository includes [render.yaml](render.yaml) and [Procfile](Procfile) for zero-config deployment on Render:

1. Push the repository to GitHub.
2. In Render, choose **New → Blueprint** and select the GitHub repository (Render provisions the web service and PostgreSQL database from `render.yaml`, or you can create a Web Service manually with build command `pip install -r requirements.txt` and start command `python seed.py --if-empty && gunicorn run:app --bind 0.0.0.0:$PORT`).
3. Database tables and demo accounts are automatically initialized on an empty database on first boot. Set `AUTO_SEED_DEMO=0` in Render environment variables if you want to disable auto-seeding demo data.

---

## 📄 License
Released under the MIT License. Built with passion to end hunger and eliminate commercial food waste.
