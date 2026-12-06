from datetime import datetime, timedelta
from app.models import FoodDonation, Reservation, Collection, Restaurant, NGO, db

def convert_to_meals_and_kg(quantity, unit):
    """
    Standard conversion of food quantities into estimated meals and kilograms.
    1 meal ~= 0.4 kg
    1 kg ~= 2.5 meals
    1 plate ~= 1 meal (0.4 kg)
    1 box ~= 4 meals (1.6 kg)
    1 serving/portion ~= 1 meal (0.4 kg)
    """
    unit = (unit or '').lower().strip()
    if 'kg' in unit or 'kilogram' in unit:
        kg = float(quantity)
        meals = kg * 2.5
    elif 'box' in unit:
        boxes = float(quantity)
        meals = boxes * 4.0
        kg = meals * 0.4
    else:  # plates, servings, portions, meals
        meals = float(quantity)
        kg = meals * 0.4
    return round(meals, 1), round(kg, 1)


def get_impact_metrics(role=None, entity_id=None):
    """
    Calculates impact stats:
    - Platform-wide if role is None or 'admin'
    - Restaurant-specific if role is 'restaurant' (entity_id = restaurant.id)
    - NGO-specific if role is 'ngo' (entity_id = ngo.id)
    """
    # Base queries
    if role == 'restaurant':
        donations = FoodDonation.query.filter_by(restaurant_id=entity_id).all()
        # Collections related to this restaurant
        collections = Collection.query.join(Reservation).join(FoodDonation).filter(
            FoodDonation.restaurant_id == entity_id,
            Collection.confirmation_status == 'Confirmed'
        ).all()
        reservations = Reservation.query.join(FoodDonation).filter(
            FoodDonation.restaurant_id == entity_id
        ).all()
    elif role == 'ngo':
        reservations = Reservation.query.filter_by(ngo_id=entity_id).all()
        collections = Collection.query.join(Reservation).filter(
            Reservation.ngo_id == entity_id,
            Collection.confirmation_status == 'Confirmed'
        ).all()
        donations = [r.donation for r in reservations]
    else:  # Admin / Platform-wide
        donations = FoodDonation.query.all()
        collections = Collection.query.filter_by(confirmation_status='Confirmed').all()
        reservations = Reservation.query.all()

    # Calculate rescued quantities
    total_meals_rescued = 0.0
    total_kg_rescued = 0.0

    for col in collections:
        unit = col.reservation.donation.unit if col.reservation and col.reservation.donation else 'meals'
        meals, kg = convert_to_meals_and_kg(col.collected_quantity, unit)
        total_meals_rescued += meals
        total_kg_rescued += kg

    # Environmental benefits
    co2_saved_kg = round(total_kg_rescued * 2.5, 1)  # 2.5 kg CO2 per kg food saved
    water_saved_liters = round(total_kg_rescued * 500, 0)  # ~500 liters water saved per kg food

    # General Counts
    total_donations_count = len(donations) if role != 'ngo' else len(set(d.id for d in donations if d))
    total_collections_count = len(collections)
    total_reservations_count = len(reservations)

    # Active/Available donations count
    active_donations_count = FoodDonation.query.filter(
        FoodDonation.status.in_(['Available', 'Partially Reserved']),
        FoodDonation.available_quantity > 0,
        FoodDonation.pickup_deadline > datetime.now()
    ).count() if role != 'restaurant' else sum(1 for d in donations if d.status in ['Available', 'Partially Reserved'] and d.available_quantity > 0 and d.pickup_deadline > datetime.now())

    # Category breakdown
    category_counts = {}
    for don in donations:
        if don:
            cat = don.category or 'Other'
            category_counts[cat] = category_counts.get(cat, 0) + 1

    # Monthly trends (last 6 months)
    now = datetime.now()
    month_labels = []
    rescued_by_month = []
    donations_by_month = []

    for i in range(5, -1, -1):
        target_month_date = now - timedelta(days=i * 30)
        label = target_month_date.strftime('%b %Y')
        month_labels.append(label)

        # Monthly rescues
        month_start = datetime(target_month_date.year, target_month_date.month, 1)
        if target_month_date.month == 12:
            month_end = datetime(target_month_date.year + 1, 1, 1)
        else:
            month_end = datetime(target_month_date.year, target_month_date.month + 1, 1)

        m_meals = 0
        for col in collections:
            col_date = col.collected_at.replace(tzinfo=None) if col.collected_at.tzinfo else col.collected_at
            if month_start <= col_date < month_end:
                u = col.reservation.donation.unit if col.reservation and col.reservation.donation else 'meals'
                meals, _ = convert_to_meals_and_kg(col.collected_quantity, u)
                m_meals += meals
        rescued_by_month.append(round(m_meals, 1))

        # Monthly donations
        m_don_count = 0
        for don in donations:
            if don:
                don_date = don.created_at.replace(tzinfo=None) if don.created_at.tzinfo else don.created_at
                if month_start <= don_date < month_end:
                    m_don_count += 1
        donations_by_month.append(m_don_count)

    # Participant counts
    total_restaurants = Restaurant.query.count()
    total_ngos = NGO.query.count()

    return {
        'total_meals_rescued': int(total_meals_rescued),
        'total_kg_rescued': round(total_kg_rescued, 1),
        'co2_saved_kg': co2_saved_kg,
        'water_saved_liters': int(water_saved_liters),
        'total_donations_count': total_donations_count,
        'total_collections_count': total_collections_count,
        'total_reservations_count': total_reservations_count,
        'active_donations_count': active_donations_count,
        'total_restaurants': total_restaurants,
        'total_ngos': total_ngos,
        'category_counts': category_counts,
        'month_labels': month_labels,
        'rescued_by_month': rescued_by_month,
        'donations_by_month': donations_by_month
    }
