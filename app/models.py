from datetime import datetime, timezone
from werkzeug.security import generate_password_hash, check_password_hash
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    phone = db.Column(db.String(25), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # 'restaurant', 'ngo', 'admin'
    verification_status = db.Column(db.String(20), default='pending')  # 'pending', 'approved', 'rejected'
    is_active = db.Column(db.Boolean, default=True)
    verification_notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    restaurant_profile = db.relationship('Restaurant', backref='user', uselist=False, cascade='all, delete-orphan')
    ngo_profile = db.relationship('NGO', backref='user', uselist=False, cascade='all, delete-orphan')
    complaints = db.relationship('Complaint', backref='user', lazy='dynamic')
    activity_logs = db.relationship('ActivityLog', backref='user', lazy='dynamic')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def is_admin(self):
        return self.role == 'admin'

    @property
    def is_restaurant(self):
        return self.role == 'restaurant'

    @property
    def is_ngo(self):
        return self.role == 'ngo'

    @property
    def is_approved(self):
        return self.verification_status == 'approved' or self.role == 'admin'

    def __repr__(self):
        return f'<User {self.email} ({self.role})>'


class Restaurant(db.Model):
    __tablename__ = 'restaurants'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), unique=True, nullable=False)
    restaurant_name = db.Column(db.String(150), nullable=False)
    address = db.Column(db.String(255), nullable=False)
    location = db.Column(db.String(100), nullable=False)  # Area / City
    contact_person = db.Column(db.String(120), nullable=False)
    cuisine_type = db.Column(db.String(80), default='Multi-Cuisine')
    fssai_license = db.Column(db.String(50), nullable=True)
    description = db.Column(db.Text, nullable=True)

    donations = db.relationship('FoodDonation', backref='restaurant', lazy='dynamic', cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Restaurant {self.restaurant_name}>'


class NGO(db.Model):
    __tablename__ = 'ngos'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), unique=True, nullable=False)
    ngo_name = db.Column(db.String(150), nullable=False)
    registration_number = db.Column(db.String(80), nullable=False)
    address = db.Column(db.String(255), nullable=False)
    location = db.Column(db.String(100), nullable=False)  # Area / City
    contact_person = db.Column(db.String(120), nullable=False)
    capacity_daily_meals = db.Column(db.Integer, default=100)
    organization_details = db.Column(db.Text, nullable=True)

    reservations = db.relationship('Reservation', backref='ngo', lazy='dynamic', cascade='all, delete-orphan')

    def __repr__(self):
        return f'<NGO {self.ngo_name}>'


class FoodDonation(db.Model):
    __tablename__ = 'food_donations'
    
    id = db.Column(db.Integer, primary_key=True)
    restaurant_id = db.Column(db.Integer, db.ForeignKey('restaurants.id'), nullable=False)
    food_name = db.Column(db.String(150), nullable=False)
    category = db.Column(db.String(60), nullable=False)  # 'Cooked Meals', 'Bakery & Bread', 'Packaged Goods', 'Produce & Veggies', 'Dairy & Eggs', 'Beverages'
    description = db.Column(db.Text, nullable=False)
    quantity = db.Column(db.Float, nullable=False)
    available_quantity = db.Column(db.Float, nullable=False)
    unit = db.Column(db.String(30), nullable=False)  # 'plates', 'servings', 'kg', 'boxes'
    food_type = db.Column(db.String(30), nullable=False)  # 'Vegetarian', 'Non-Vegetarian', 'Vegan'
    preparation_time = db.Column(db.DateTime, nullable=False)
    expiry_time = db.Column(db.DateTime, nullable=False)
    pickup_deadline = db.Column(db.DateTime, nullable=False)
    address = db.Column(db.String(255), nullable=False)
    allergens = db.Column(db.String(150), default='None')
    storage_instructions = db.Column(db.String(100), default='Room Temperature')
    image_url = db.Column(db.String(255), nullable=True)
    status = db.Column(db.String(30), default='Available')  # 'Available', 'Partially Reserved', 'Fully Reserved', 'Collected', 'Expired', 'Cancelled'
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    reservations = db.relationship('Reservation', backref='donation', lazy='dynamic', cascade='all, delete-orphan')

    @property
    def urgency_level(self):
        """Calculates urgency level based on hours left until pickup_deadline"""
        if self.status in ['Collected', 'Cancelled', 'Expired']:
            return 'Completed'
        
        now = datetime.now()
        # Handle naive vs aware
        deadline = self.pickup_deadline.replace(tzinfo=None) if self.pickup_deadline.tzinfo else self.pickup_deadline
        
        diff = deadline - now
        total_hours = diff.total_seconds() / 3600.0

        if total_hours <= 0:
            return 'Expired'
        elif total_hours <= 3.0:
            return 'High'
        elif total_hours <= 8.0:
            return 'Medium'
        else:
            return 'Low'

    @property
    def urgency_badge_info(self):
        level = self.urgency_level
        if level == 'High':
            return {'label': 'Urgent (< 3 hrs)', 'badge_class': 'badge-urgent', 'icon': 'bi-exclamation-triangle-fill', 'color': '#dc2626'}
        elif level == 'Medium':
            return {'label': 'Moderate (< 8 hrs)', 'badge_class': 'badge-moderate', 'icon': 'bi-clock-fill', 'color': '#d97706'}
        elif level == 'Low':
            return {'label': 'Available (> 8 hrs)', 'badge_class': 'badge-available', 'icon': 'bi-check-circle-fill', 'color': '#16a34a'}
        elif level == 'Expired':
            return {'label': 'Expired', 'badge_class': 'badge-secondary', 'icon': 'bi-x-circle-fill', 'color': '#6b7280'}
        else:
            return {'label': self.status, 'badge_class': 'badge-info', 'icon': 'bi-info-circle-fill', 'color': '#0284c7'}

    @property
    def time_remaining_str(self):
        now = datetime.now()
        deadline = self.pickup_deadline.replace(tzinfo=None) if self.pickup_deadline.tzinfo else self.pickup_deadline
        diff = deadline - now
        total_seconds = int(diff.total_seconds())

        if total_seconds <= 0:
            return 'Passed deadline'
        
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60
        if hours > 24:
            days = hours // 24
            return f"{days}d {hours % 24}h remaining"
        elif hours > 0:
            return f"{hours}h {minutes}m remaining"
        else:
            return f"{minutes}m remaining"

    def __repr__(self):
        return f'<FoodDonation {self.food_name} ({self.status})>'


class Reservation(db.Model):
    __tablename__ = 'reservations'
    
    id = db.Column(db.Integer, primary_key=True)
    donation_id = db.Column(db.Integer, db.ForeignKey('food_donations.id'), nullable=False)
    ngo_id = db.Column(db.Integer, db.ForeignKey('ngos.id'), nullable=False)
    requested_quantity = db.Column(db.Float, nullable=False)
    pickup_time = db.Column(db.String(100), nullable=True)  # Proposed pickup window/time
    notes = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(30), default='Pending')  # 'Pending', 'Approved', 'Rejected', 'Collected', 'Cancelled'
    rejection_reason = db.Column(db.String(255), nullable=True)
    pickup_otp = db.Column(db.String(6), nullable=True)  # Verification code for pickup handover
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    collection = db.relationship('Collection', backref='reservation', uselist=False, cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Reservation #{self.id} for Donation {self.donation_id} ({self.status})>'


class Collection(db.Model):
    __tablename__ = 'collections'
    
    id = db.Column(db.Integer, primary_key=True)
    reservation_id = db.Column(db.Integer, db.ForeignKey('reservations.id'), unique=True, nullable=False)
    collected_quantity = db.Column(db.Float, nullable=False)
    collected_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    confirmation_status = db.Column(db.String(30), default='Confirmed')  # 'Requested', 'Confirmed', 'Disputed'
    collector_name = db.Column(db.String(120), nullable=True)
    notes = db.Column(db.Text, nullable=True)

    def __repr__(self):
        return f'<Collection #{self.id} ({self.collected_quantity})>'


class Complaint(db.Model):
    __tablename__ = 'complaints'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    subject = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=False)
    related_type = db.Column(db.String(50), default='General')  # 'Donation', 'Reservation', 'Collection', 'General'
    related_id = db.Column(db.Integer, nullable=True)
    status = db.Column(db.String(30), default='Open')  # 'Open', 'In Review', 'Resolved', 'Dismissed'
    admin_notes = db.Column(db.Text, nullable=True)
    resolved_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def __repr__(self):
        return f'<Complaint #{self.id} ({self.status})>'


class ActivityLog(db.Model):
    __tablename__ = 'activity_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    activity_type = db.Column(db.String(60), nullable=False)
    description = db.Column(db.String(255), nullable=False)
    timestamp = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def __repr__(self):
        return f'<ActivityLog {self.activity_type}>'
