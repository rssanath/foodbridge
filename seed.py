import random
import sys
from datetime import datetime, timedelta, timezone
from sqlalchemy.exc import IntegrityError
from app import create_app
from app.models import db, User, Restaurant, NGO, FoodDonation, Reservation, Collection, Complaint, ActivityLog

def seed_database(drop_existing=True, app_instance=None):
    target_app = app_instance or create_app()
    with target_app.app_context():
        if drop_existing:
            print("Clearing existing database tables...")
            db.drop_all()
        db.create_all()

        if not drop_existing and User.query.first() is not None:
            print("Database already contains users; skipping demo seed.")
            return False

        print("Seeding demo users...")

        # 1. Admin User
        admin_user = User(
            name="Platform Administrator",
            email="admin@foodbridge.org",
            phone="+1 (555) 010-0001",
            role="admin",
            verification_status="approved",
            is_active=True,
            verification_notes="Root system administrative user"
        )
        admin_user.set_password("admin123")
        db.session.add(admin_user)

        # 2. Main Demo Restaurant
        rest_user_1 = User(
            name="Chef Marcus Vance",
            email="restaurant@foodbridge.org",
            phone="+1 (555) 012-3456",
            role="restaurant",
            verification_status="approved",
            is_active=True,
            verification_notes="Verified via state business registry & hygiene permit"
        )
        rest_user_1.set_password("password123")
        db.session.add(rest_user_1)
        db.session.flush()

        rest_profile_1 = Restaurant(
            user_id=rest_user_1.id,
            restaurant_name="The Green Bistro",
            address="142 Market Street, Suite 100",
            location="Downtown Central",
            contact_person="Chef Marcus Vance",
            cuisine_type="Continental & Organic Farmhouse",
            fssai_license="FSSAI-METRO-2024-8891",
            description="Award-winning sustainable bistro partnering daily to redirect premium surplus dinner batches to community shelters."
        )
        db.session.add(rest_profile_1)

        # Additional Restaurants
        rest_user_2 = User(
            name="Elena Rostova",
            email="harvest@foodbridge.org",
            phone="+1 (555) 014-9921",
            role="restaurant",
            verification_status="approved",
            is_active=True,
            verification_notes="Verified local catering kitchen"
        )
        rest_user_2.set_password("password123")
        db.session.add(rest_user_2)
        db.session.flush()

        rest_profile_2 = Restaurant(
            user_id=rest_user_2.id,
            restaurant_name="Harvest Table Kitchen",
            address="88 Willow Creek Parkway",
            location="Westside District",
            contact_person="Elena Rostova",
            cuisine_type="Farm-to-Table & Buffet",
            fssai_license="FSSAI-METRO-2024-4321",
            description="Wholesome grain bowls, roasted vegetable medleys, and fresh daily soups."
        )
        db.session.add(rest_profile_2)

        rest_user_3 = User(
            name="Sophie Martin",
            email="artisan@foodbridge.org",
            phone="+1 (555) 018-7734",
            role="restaurant",
            verification_status="approved",
            is_active=True,
            verification_notes="Verified artisan bakery"
        )
        rest_user_3.set_password("password123")
        db.session.add(rest_user_3)
        db.session.flush()

        rest_profile_3 = Restaurant(
            user_id=rest_user_3.id,
            restaurant_name="Artisan Crust Bakery",
            address="314 Baker Street",
            location="North District",
            contact_person="Sophie Martin",
            cuisine_type="Bakery & Patisserie",
            fssai_license="FSSAI-METRO-2024-1102",
            description="Daily freshly baked sourdough loaves, brioche buns, and whole wheat baguettes."
        )
        db.session.add(rest_profile_3)

        # Pending Restaurant Application (to demonstrate Admin verification workflow!)
        rest_user_pending = User(
            name="David Kim",
            email="seoulkitchen@foodbridge.org",
            phone="+1 (555) 019-8812",
            role="restaurant",
            verification_status="pending",
            is_active=True
        )
        rest_user_pending.set_password("password123")
        db.session.add(rest_user_pending)
        db.session.flush()

        rest_profile_pending = Restaurant(
            user_id=rest_user_pending.id,
            restaurant_name="Seoul Korean BBQ & Rice",
            address="502 K-Town Blvd",
            location="Eastside Plaza",
            contact_person="David Kim",
            cuisine_type="Korean & Asian Fusion",
            fssai_license="FSSAI-METRO-2026-9932",
            description="Popular family-owned Korean dining room offering bulk rice dishes and stews."
        )
        db.session.add(rest_profile_pending)

        # 3. Main Demo NGO
        ngo_user_1 = User(
            name="Sarah Jenkins",
            email="ngo@foodbridge.org",
            phone="+1 (555) 011-4455",
            role="ngo",
            verification_status="approved",
            is_active=True,
            verification_notes="Audited 501(c)(3) community charity"
        )
        ngo_user_1.set_password("password123")
        db.session.add(ngo_user_1)
        db.session.flush()

        ngo_profile_1 = NGO(
            user_id=ngo_user_1.id,
            ngo_name="Helping Hands Foundation",
            registration_number="REG-NGO-2021-99881",
            address="75 Community Center Way",
            location="Downtown Central",
            contact_person="Sarah Jenkins",
            capacity_daily_meals=250,
            organization_details="Serving hot evening meals, hygiene kits, and emergency food relief to low-income families and unhoused residents."
        )
        db.session.add(ngo_profile_1)

        # Additional NGOs
        ngo_user_2 = User(
            name="David Miller",
            email="hope@foodbridge.org",
            phone="+1 (555) 016-2233",
            role="ngo",
            verification_status="approved",
            is_active=True,
            verification_notes="Shelter registration confirmed"
        )
        ngo_user_2.set_password("password123")
        db.session.add(ngo_user_2)
        db.session.flush()

        ngo_profile_2 = NGO(
            user_id=ngo_user_2.id,
            ngo_name="Hope Community Shelter",
            registration_number="REG-NGO-2022-44102",
            address="200 West Boulevard",
            location="Westside District",
            contact_person="David Miller",
            capacity_daily_meals=180,
            organization_details="Night shelter providing warm beds, wholesome nutritious meals, and case management services."
        )
        db.session.add(ngo_profile_2)

        ngo_user_pending = User(
            name="Maya Lin",
            email="citycare@foodbridge.org",
            phone="+1 (555) 017-8899",
            role="ngo",
            verification_status="pending",
            is_active=True
        )
        ngo_user_pending.set_password("password123")
        db.session.add(ngo_user_pending)
        db.session.flush()

        ngo_profile_pending = NGO(
            user_id=ngo_user_pending.id,
            ngo_name="City Care Relief Network",
            registration_number="REG-NGO-2024-33211",
            address="12 Hope Circle",
            location="North District",
            contact_person="Maya Lin",
            capacity_daily_meals=120,
            organization_details="Rapid mobile food pantries servicing elderly residential housing towers."
        )
        db.session.add(ngo_profile_pending)

        db.session.commit()
        print("Demo users seeded successfully.")

        # 4. Food Donations across various categories & urgencies
        now = datetime.now()

        donations_data = [
            # 🔴 High Urgency (Pickup within ~2 hours)
            {
                'restaurant': rest_profile_1,
                'food_name': 'Fresh Mediterranean Penne with Herb Roasted Vegetables',
                'category': 'Cooked Meals',
                'description': 'Freshly prepared penne pasta tossed in rich basil tomato reduction with char-grilled bell peppers, zucchini, and extra virgin olive oil. Kept at safe warming temperature in sealed catering pans.',
                'quantity': 45.0,
                'available_quantity': 45.0,
                'unit': 'plates',
                'food_type': 'Vegetarian',
                'prep_hours_ago': 2.0,
                'deadline_hours_ahead': 2.0,  # High urgency!
                'expiry_hours_ahead': 6.0,
                'address': rest_profile_1.address,
                'allergens': 'Gluten (Wheat)',
                'storage': 'Hot / Keep Warm',
                'image_url': 'https://images.unsplash.com/photo-1546069901-ba9599a7e63c?auto=format&fit=crop&w=800&q=80',
                'status': 'Available'
            },
            {
                'restaurant': rest_profile_2,
                'food_name': 'Warm Brown Rice & Lentil Dal Nourish Pots',
                'category': 'Cooked Meals',
                'description': 'Protein-rich spiced yellow dal with turmeric, spinach, and cumin over brown basmati rice. Packed securely in large food-grade stainless thermal canisters.',
                'quantity': 60.0,
                'available_quantity': 60.0,
                'unit': 'portions',
                'food_type': 'Vegan',
                'prep_hours_ago': 1.5,
                'deadline_hours_ahead': 2.5,  # High urgency!
                'expiry_hours_ahead': 7.0,
                'address': rest_profile_2.address,
                'allergens': 'None',
                'storage': 'Hot / Keep Warm',
                'image_url': 'https://images.unsplash.com/photo-1585937421612-70a008356fbe?auto=format&fit=crop&w=800&q=80',
                'status': 'Available'
            },
            # 🟠 Moderate Urgency (Pickup in 4-6 hours)
            {
                'restaurant': rest_profile_3,
                'food_name': 'Artisan Sourdough & Multigrain Loaves (Evening Bake)',
                'category': 'Bakery & Bread',
                'description': 'Crisp crust, naturally fermented wild sourdough boules, seed loaves, and focaccia squares baked this morning. Sealed in bakery paper bags ready for pickup.',
                'quantity': 35.0,
                'available_quantity': 20.0,  # partially reserved!
                'unit': 'boxes',
                'food_type': 'Vegan',
                'prep_hours_ago': 5.0,
                'deadline_hours_ahead': 5.0,  # Moderate urgency
                'expiry_hours_ahead': 24.0,
                'address': rest_profile_3.address,
                'allergens': 'Gluten, Sesame',
                'storage': 'Room Temperature',
                'image_url': 'https://images.unsplash.com/photo-1509440159596-0249088772ff?auto=format&fit=crop&w=800&q=80',
                'status': 'Partially Reserved'
            },
            {
                'restaurant': rest_profile_1,
                'food_name': 'Slow-Braised Chicken with Roasted Root Vegetables',
                'category': 'Cooked Meals',
                'description': 'Tender rosemary braised chicken breast portions with honey-glazed baby carrots, parsnips, and savory thyme jus. Chilled immediately in blast chillers per safety codes.',
                'quantity': 40.0,
                'available_quantity': 40.0,
                'unit': 'plates',
                'food_type': 'Non-Vegetarian',
                'prep_hours_ago': 3.0,
                'deadline_hours_ahead': 5.5,  # Moderate urgency
                'expiry_hours_ahead': 14.0,
                'address': rest_profile_1.address,
                'allergens': 'None',
                'storage': 'Refrigerated (Keep Chilled)',
                'image_url': 'https://images.unsplash.com/photo-1532550907401-a500c9a57435?auto=format&fit=crop&w=800&q=80',
                'status': 'Available'
            },
            # 🟢 Low Urgency / Available (Pickup > 8 hours)
            {
                'restaurant': rest_profile_2,
                'food_name': 'Organic Field Greens, Crisp Cucumbers & Tomatoes',
                'category': 'Produce & Veggies',
                'description': 'Crisp hydroponic mixed greens, cherry tomatoes, and english cucumbers from local supplier surplus. Uncut, fresh, and chilled in vegetable crates.',
                'quantity': 25.0,
                'available_quantity': 25.0,
                'unit': 'kg',
                'food_type': 'Vegan',
                'prep_hours_ago': 2.0,
                'deadline_hours_ahead': 14.0,  # Low urgency
                'expiry_hours_ahead': 48.0,
                'address': rest_profile_2.address,
                'allergens': 'None',
                'storage': 'Refrigerated (Keep Chilled)',
                'image_url': 'https://images.unsplash.com/photo-1610348725531-843dff563e2c?auto=format&fit=crop&w=800&q=80',
                'status': 'Available'
            },
            {
                'restaurant': rest_profile_1,
                'food_name': 'Organic Dairy Whole Milk & Farm Eggs Cartons',
                'category': 'Dairy & Eggs',
                'description': 'Unopened pasture-raised egg crates and sealed organic whole milk gallons from hotel breakfast service. Stored constantly at 3°C.',
                'quantity': 18.0,
                'available_quantity': 18.0,
                'unit': 'boxes',
                'food_type': 'Vegetarian',
                'prep_hours_ago': 1.0,
                'deadline_hours_ahead': 18.0,  # Low urgency
                'expiry_hours_ahead': 72.0,
                'address': rest_profile_1.address,
                'allergens': 'Dairy, Eggs',
                'storage': 'Refrigerated (Keep Chilled)',
                'image_url': 'https://images.unsplash.com/photo-1550583724-b2692b85b150?auto=format&fit=crop&w=800&q=80',
                'status': 'Available'
            },
            # Past Completed / Collected Donation
            {
                'restaurant': rest_profile_1,
                'food_name': 'Vegetable Lasagna with Herb Garlic Bread',
                'category': 'Cooked Meals',
                'description': 'Hearty baked ricotta and spinach lasagna layered with san marzano marinara, accompanied by toasted garlic herb baguettes.',
                'quantity': 50.0,
                'available_quantity': 0.0,
                'unit': 'plates',
                'food_type': 'Vegetarian',
                'prep_hours_ago': 28.0,
                'deadline_hours_ahead': -20.0,
                'expiry_hours_ahead': -10.0,
                'address': rest_profile_1.address,
                'allergens': 'Dairy, Gluten',
                'storage': 'Hot / Keep Warm',
                'image_url': 'https://images.unsplash.com/photo-1551183053-bf91a1d81141?auto=format&fit=crop&w=800&q=80',
                'status': 'Collected'
            }
        ]

        created_donations = []
        for d in donations_data:
            don = FoodDonation(
                restaurant_id=d['restaurant'].id,
                food_name=d['food_name'],
                category=d['category'],
                description=d['description'],
                quantity=d['quantity'],
                available_quantity=d['available_quantity'],
                unit=d['unit'],
                food_type=d['food_type'],
                preparation_time=now - timedelta(hours=d['prep_hours_ago']),
                expiry_time=now + timedelta(hours=d['expiry_hours_ahead']),
                pickup_deadline=now + timedelta(hours=d['deadline_hours_ahead']),
                address=d['address'],
                allergens=d['allergens'],
                storage_instructions=d['storage'],
                image_url=d['image_url'],
                status=d['status'],
                created_at=now - timedelta(hours=d['prep_hours_ago'])
            )
            db.session.add(don)
            created_donations.append(don)

        db.session.flush()

        # 5. Seed Reservations at various lifecycle stages
        # Reservation 1: Pending approval from The Green Bistro
        res_pending = Reservation(
            donation_id=created_donations[0].id,
            ngo_id=ngo_profile_1.id,
            requested_quantity=20.0,
            pickup_time="Today at 5:30 PM",
            notes="Sending 2 volunteers with thermal Cambro hot boxes to pick up.",
            status="Pending"
        )
        db.session.add(res_pending)

        # Reservation 2: Approved by Artisan Crust Bakery (with OTP)
        res_approved = Reservation(
            donation_id=created_donations[2].id,
            ngo_id=ngo_profile_2.id,
            requested_quantity=15.0,
            pickup_time="Today at 6:00 PM",
            notes="Will distribute tonight at Hope Shelter dinner line.",
            status="Approved",
            pickup_otp="482910"
        )
        db.session.add(res_approved)

        # Reservation 3: Completed & Collected from Yesterday
        res_collected = Reservation(
            donation_id=created_donations[6].id,
            ngo_id=ngo_profile_1.id,
            requested_quantity=50.0,
            pickup_time="Yesterday evening",
            notes="Collected on time and served immediately.",
            status="Collected",
            pickup_otp="819203"
        )
        db.session.add(res_collected)
        db.session.flush()

        # 6. Seed Collection Record for the completed reservation
        col_record = Collection(
            reservation_id=res_collected.id,
            collected_quantity=50.0,
            collected_at=now - timedelta(hours=22),
            confirmation_status="Confirmed",
            collector_name="Sarah Jenkins (Helping Hands)",
            notes="All 50 portions verified hot, delicious, and successfully served to shelter residents."
        )
        db.session.add(col_record)

        # Additional historical collections across last 5 months for realistic Chart.js monthly trends
        past_months_data = [
            (35, 120.0, 'plates', 'Cooked Meals', rest_profile_1, ngo_profile_1),
            (65, 180.0, 'plates', 'Cooked Meals', rest_profile_2, ngo_profile_2),
            (95, 240.0, 'kg', 'Produce & Veggies', rest_profile_1, ngo_profile_1),
            (125, 210.0, 'boxes', 'Bakery & Bread', rest_profile_3, ngo_profile_2),
            (155, 300.0, 'plates', 'Cooked Meals', rest_profile_1, ngo_profile_1)
        ]

        for days_ago, qty, unit, cat, r_prof, n_prof in past_months_data:
            past_don = FoodDonation(
                restaurant_id=r_prof.id,
                food_name=f"Historical Surplus Batch ({cat})",
                category=cat,
                description="Archived seasonal surplus meal donation.",
                quantity=qty,
                available_quantity=0.0,
                unit=unit,
                food_type="Vegetarian",
                preparation_time=now - timedelta(days=days_ago, hours=4),
                expiry_time=now - timedelta(days=days_ago - 1),
                pickup_deadline=now - timedelta(days=days_ago, hours=1),
                address=r_prof.address,
                status="Collected",
                created_at=now - timedelta(days=days_ago)
            )
            db.session.add(past_don)
            db.session.flush()

            past_res = Reservation(
                donation_id=past_don.id,
                ngo_id=n_prof.id,
                requested_quantity=qty,
                pickup_time="Evening slot",
                status="Collected",
                created_at=now - timedelta(days=days_ago)
            )
            db.session.add(past_res)
            db.session.flush()

            past_col = Collection(
                reservation_id=past_res.id,
                collected_quantity=qty,
                collected_at=now - timedelta(days=days_ago),
                confirmation_status="Confirmed",
                collector_name="Volunteer Field Team"
            )
            db.session.add(past_col)

        # 7. Seed Sample Complaints / Support Tickets
        complaint_1 = Complaint(
            user_id=ngo_user_2.id,
            subject="Pickup container packaging request",
            description="Kindly request partner kitchens to separate liquids like gravy in tightly sealed tubs to prevent leakage during vehicle transit.",
            related_type="General",
            status="In Review",
            admin_notes="Noted and forwarded container guidelines to all registered kitchens."
        )
        db.session.add(complaint_1)

        complaint_2 = Complaint(
            user_id=rest_user_1.id,
            subject="Volunteer arrival punctuality acknowledgment",
            description="Helping Hands volunteers arrived exactly on time with high-grade thermal bags. Excellent coordination!",
            related_type="Collection",
            status="Resolved",
            admin_notes="Positive feedback recorded in NGO audit profile.",
            resolved_at=now - timedelta(days=2)
        )
        db.session.add(complaint_2)

        # 8. Seed Activity Logs
        activities = [
            (admin_user.id, "SYSTEM_INIT", "FoodBridge platform initialized with ESG tracking modules"),
            (rest_user_1.id, "USER_REGISTERED", "The Green Bistro registered as commercial food donor"),
            (ngo_user_1.id, "USER_REGISTERED", "Helping Hands Foundation registered as certified non-profit"),
            (admin_user.id, "USER_VERIFIED", "Approved verification for 'The Green Bistro'"),
            (admin_user.id, "USER_VERIFIED", "Approved verification for 'Helping Hands Foundation'"),
            (rest_user_1.id, "DONATION_CREATED", "Posted 45 plates of Mediterranean Penne"),
            (ngo_user_1.id, "RESERVATION_REQUESTED", "Requested 20 plates of Mediterranean Penne"),
            (rest_user_1.id, "COLLECTION_COMPLETED", "Confirmed handover of 50 plates Vegetable Lasagna to Helping Hands")
        ]

        for u_id, act_type, desc in activities:
            log = ActivityLog(
                user_id=u_id,
                activity_type=act_type,
                description=desc,
                timestamp=now - timedelta(hours=random.randint(1, 48))
            )
            db.session.add(log)

        db.session.commit()
        print("Database seeded with realistic demo data successfully!")
        return True

def seed_if_empty(app_instance=None):
    """Create tables if needed and seed demo data only when the database has no users."""
    target_app = app_instance or create_app()
    try:
        return seed_database(drop_existing=False, app_instance=target_app)
    except IntegrityError:
        with target_app.app_context():
            db.session.rollback()
        print("Database already seeded by another process; skipping.")
        return False

if __name__ == '__main__':
    if '--if-empty' in sys.argv:
        seed_if_empty()
    else:
        seed_database()
