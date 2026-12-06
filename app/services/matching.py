from datetime import datetime
from app.models import FoodDonation, Restaurant

def smart_match_donations(query=None, category=None, food_type=None, urgency=None, location=None, min_quantity=None, ngo=None, sort_by='smart'):
    """
    Smart donation matching engine.
    Ranks donations using urgency (approaching pickup deadline), location proximity, and freshness.
    """
    now = datetime.now()

    # Base query: only Available or Partially Reserved donations whose deadline hasn't passed
    donations_query = FoodDonation.query.filter(
        FoodDonation.status.in_(['Available', 'Partially Reserved']),
        FoodDonation.available_quantity > 0,
        FoodDonation.pickup_deadline > now
    )

    # Apply filters
    if query:
        search_term = f"%{query}%"
        donations_query = donations_query.join(Restaurant).filter(
            (FoodDonation.food_name.ilike(search_term)) |
            (FoodDonation.description.ilike(search_term)) |
            (FoodDonation.address.ilike(search_term)) |
            (Restaurant.restaurant_name.ilike(search_term))
        )

    if category and category != 'All':
        donations_query = donations_query.filter(FoodDonation.category == category)

    if food_type and food_type != 'All':
        donations_query = donations_query.filter(FoodDonation.food_type == food_type)

    if location and location.strip():
        loc_term = f"%{location.strip()}%"
        donations_query = donations_query.filter(
            (FoodDonation.address.ilike(loc_term))
        )

    if min_quantity:
        try:
            q_val = float(min_quantity)
            donations_query = donations_query.filter(FoodDonation.available_quantity >= q_val)
        except ValueError:
            pass

    donations = donations_query.all()

    # Filter by urgency level if specified
    if urgency and urgency != 'All':
        donations = [d for d in donations if d.urgency_level == urgency]

    # Calculate smart scores for ranking
    scored_donations = []
    ngo_location = (ngo.location.lower() if ngo and ngo.location else '')

    for donation in donations:
        deadline = donation.pickup_deadline.replace(tzinfo=None) if donation.pickup_deadline.tzinfo else donation.pickup_deadline
        hours_remaining = max(0.1, (deadline - now).total_seconds() / 3600.0)

        # 1. Urgency Score (0 - 100): More urgent = higher score
        if hours_remaining <= 3.0:
            urgency_score = 100.0 - (hours_remaining * 10)  # ~70-100
        elif hours_remaining <= 8.0:
            urgency_score = 60.0 - ((hours_remaining - 3.0) * 6)  # ~30-60
        else:
            urgency_score = max(5.0, 25.0 - (hours_remaining / 4))  # ~5-25

        # 2. Location Proximity Score (0 - 50)
        proximity_score = 10.0
        don_loc = (donation.address + ' ' + (donation.restaurant.location if donation.restaurant else '')).lower()
        if ngo_location and (ngo_location in don_loc or any(part in don_loc for part in ngo_location.split() if len(part) > 3)):
            proximity_score = 50.0

        # 3. Freshness Score (0 - 20) based on creation time
        created = donation.created_at.replace(tzinfo=None) if donation.created_at.tzinfo else donation.created_at
        hours_since_post = (now - created).total_seconds() / 3600.0
        freshness_score = max(0.0, 20.0 - min(20.0, hours_since_post))

        # Overall composite smart score
        smart_score = (urgency_score * 0.6) + (proximity_score * 0.25) + (freshness_score * 0.15)

        scored_donations.append({
            'donation': donation,
            'smart_score': smart_score,
            'hours_remaining': hours_remaining,
            'urgency_score': urgency_score,
            'is_nearby': proximity_score >= 40.0
        })

    # Sorting
    if sort_by == 'smart':
        scored_donations.sort(key=lambda x: x['smart_score'], reverse=True)
    elif sort_by == 'urgency':
        scored_donations.sort(key=lambda x: x['hours_remaining'])
    elif sort_by == 'quantity_desc':
        scored_donations.sort(key=lambda x: x['donation'].available_quantity, reverse=True)
    elif sort_by == 'newest':
        scored_donations.sort(key=lambda x: x['donation'].created_at, reverse=True)

    return scored_donations
