import os
import random
from datetime import datetime, timedelta, timezone
from werkzeug.utils import secure_filename
from flask import render_template, request, flash, redirect, url_for, g, current_app
from app.restaurant import bp
from app.models import db, FoodDonation, Reservation, Collection, Restaurant
from app.auth.decorators import login_required, role_required, verified_only, log_activity
from app.services.impact import get_impact_metrics, convert_to_meals_and_kg

# Curated high-res food images for realistic display
FOOD_IMAGE_PRESETS = {
    'Cooked Meals': 'https://images.unsplash.com/photo-1546069901-ba9599a7e63c?auto=format&fit=crop&w=800&q=80',
    'Bakery & Bread': 'https://images.unsplash.com/photo-1509440159596-0249088772ff?auto=format&fit=crop&w=800&q=80',
    'Packaged Goods': 'https://images.unsplash.com/photo-1584308666744-24d5c474f2ae?auto=format&fit=crop&w=800&q=80',
    'Produce & Veggies': 'https://images.unsplash.com/photo-1610348725531-843dff563e2c?auto=format&fit=crop&w=800&q=80',
    'Dairy & Eggs': 'https://images.unsplash.com/photo-1550583724-b2692b85b150?auto=format&fit=crop&w=800&q=80',
    'Beverages': 'https://images.unsplash.com/photo-1513558161293-cdaf765ed2fd?auto=format&fit=crop&w=800&q=80'
}

def get_restaurant_or_404():
    restaurant = g.user.restaurant_profile
    if not restaurant:
        # Create minimal restaurant profile if missing
        restaurant = Restaurant(
            user_id=g.user.id,
            restaurant_name=g.user.name,
            address="Main City Street",
            location="Downtown",
            contact_person=g.user.name
        )
        db.session.add(restaurant)
        db.session.commit()
    return restaurant

@bp.route('/dashboard')
@login_required
@role_required(['restaurant'])
def dashboard():
    restaurant = get_restaurant_or_404()
    
    # Calculate stats
    total_listings = FoodDonation.query.filter_by(restaurant_id=restaurant.id).count()
    available_donations = FoodDonation.query.filter(
        FoodDonation.restaurant_id == restaurant.id,
        FoodDonation.status.in_(['Available', 'Partially Reserved']),
        FoodDonation.available_quantity > 0
    ).count()
    
    reserved_donations = FoodDonation.query.filter(
        FoodDonation.restaurant_id == restaurant.id,
        FoodDonation.status == 'Fully Reserved'
    ).count()
    
    completed_collections = Collection.query.join(Reservation).join(FoodDonation).filter(
        FoodDonation.restaurant_id == restaurant.id,
        Collection.confirmation_status == 'Confirmed'
    ).count()

    # Food rescued (meals & kg)
    impact = get_impact_metrics(role='restaurant', entity_id=restaurant.id)

    # Recent listings
    recent_listings = FoodDonation.query.filter_by(restaurant_id=restaurant.id).order_by(FoodDonation.created_at.desc()).limit(5).all()

    # Pending reservations requiring attention
    pending_reservations = Reservation.query.join(FoodDonation).filter(
        FoodDonation.restaurant_id == restaurant.id,
        Reservation.status == 'Pending'
    ).order_by(Reservation.created_at.desc()).all()

    return render_template(
        'restaurant/dashboard.html',
        restaurant=restaurant,
        total_listings=total_listings,
        available_donations=available_donations,
        reserved_donations=reserved_donations,
        completed_collections=completed_collections,
        impact=impact,
        recent_listings=recent_listings,
        pending_reservations=pending_reservations
    )

@bp.route('/donations/new', methods=['GET', 'POST'])
@login_required
@role_required(['restaurant'])
@verified_only
def add_donation():
    restaurant = get_restaurant_or_404()

    if request.method == 'POST':
        food_name = request.form.get('food_name', '').strip()
        category = request.form.get('category', '').strip()
        description = request.form.get('description', '').strip()
        quantity = request.form.get('quantity', type=float)
        unit = request.form.get('unit', 'plates').strip()
        food_type = request.form.get('food_type', 'Vegetarian').strip()
        
        prep_time_str = request.form.get('preparation_time', '')
        expiry_time_str = request.form.get('expiry_time', '')
        pickup_deadline_str = request.form.get('pickup_deadline', '')
        
        address = request.form.get('address', '').strip() or restaurant.address
        allergens = request.form.get('allergens', 'None').strip()
        storage = request.form.get('storage_instructions', 'Room Temperature').strip()

        # Validation
        if not food_name or not category or not description or quantity is None or quantity <= 0:
            flash('Please fill in all required fields and enter a valid quantity.', 'danger')
            return redirect(url_for('restaurant.add_donation'))

        now = datetime.now()
        # Parse dates
        try:
            prep_time = datetime.fromisoformat(prep_time_str) if prep_time_str else now
            expiry_time = datetime.fromisoformat(expiry_time_str) if expiry_time_str else (now + timedelta(hours=12))
            pickup_deadline = datetime.fromisoformat(pickup_deadline_str) if pickup_deadline_str else (now + timedelta(hours=4))
        except ValueError:
            flash('Invalid date or time format provided.', 'danger')
            return redirect(url_for('restaurant.add_donation'))

        if pickup_deadline <= now:
            flash('Pickup deadline must be set in the future.', 'danger')
            return redirect(url_for('restaurant.add_donation'))

        # Handle image upload or preset
        image_url = None
        if 'food_image' in request.files:
            file = request.files['food_image']
            if file and file.filename != '':
                ext = file.filename.rsplit('.', 1)[-1].lower()
                if ext in current_app.config['ALLOWED_EXTENSIONS']:
                    filename = f"food_{restaurant.id}_{int(datetime.now().timestamp())}_{secure_filename(file.filename)}"
                    filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
                    file.save(filepath)
                    image_url = f"/static/uploads/{filename}"

        if not image_url:
            custom_url = request.form.get('image_url_custom', '').strip()
            if custom_url:
                image_url = custom_url
            else:
                image_url = FOOD_IMAGE_PRESETS.get(category, FOOD_IMAGE_PRESETS['Cooked Meals'])

        donation = FoodDonation(
            restaurant_id=restaurant.id,
            food_name=food_name,
            category=category,
            description=description,
            quantity=quantity,
            available_quantity=quantity,
            unit=unit,
            food_type=food_type,
            preparation_time=prep_time,
            expiry_time=expiry_time,
            pickup_deadline=pickup_deadline,
            address=address,
            allergens=allergens,
            storage_instructions=storage,
            image_url=image_url,
            status='Available'
        )

        db.session.add(donation)
        db.session.commit()

        log_activity(g.user.id, 'DONATION_CREATED', f"New donation posted: {quantity} {unit} of '{food_name}'")
        flash(f"Successfully posted '{food_name}'! NGOs can now discover and reserve it.", 'success')
        return redirect(url_for('restaurant.listings'))

    now_iso = datetime.now().strftime('%Y-%m-%dT%H:%M')
    default_deadline_iso = (datetime.now() + timedelta(hours=4)).strftime('%Y-%m-%dT%H:%M')
    default_expiry_iso = (datetime.now() + timedelta(hours=10)).strftime('%Y-%m-%dT%H:%M')

    return render_template(
        'restaurant/add_donation.html',
        restaurant=restaurant,
        now_iso=now_iso,
        default_deadline_iso=default_deadline_iso,
        default_expiry_iso=default_expiry_iso
    )

@bp.route('/donations')
@login_required
@role_required(['restaurant'])
def listings():
    restaurant = get_restaurant_or_404()
    status_filter = request.args.get('status', 'All')

    query = FoodDonation.query.filter_by(restaurant_id=restaurant.id)
    if status_filter != 'All':
        query = query.filter_by(status=status_filter)

    donations = query.order_by(FoodDonation.created_at.desc()).all()

    return render_template(
        'restaurant/listings.html',
        restaurant=restaurant,
        donations=donations,
        status_filter=status_filter
    )

@bp.route('/donations/<int:id>/edit', methods=['GET', 'POST'])
@login_required
@role_required(['restaurant'])
def edit_donation(id):
    restaurant = get_restaurant_or_404()
    donation = FoodDonation.query.filter_by(id=id, restaurant_id=restaurant.id).first_or_404()

    if donation.status == 'Collected':
        flash('This donation has already been collected and cannot be edited.', 'warning')
        return redirect(url_for('restaurant.listings'))

    if request.method == 'POST':
        donation.food_name = request.form.get('food_name', donation.food_name).strip()
        donation.category = request.form.get('category', donation.category).strip()
        donation.description = request.form.get('description', donation.description).strip()
        
        new_quantity = request.form.get('quantity', type=float)
        if new_quantity and new_quantity > 0:
            reserved_diff = donation.quantity - donation.available_quantity
            if new_quantity < reserved_diff:
                flash(f'Cannot decrease total quantity below already reserved amount ({reserved_diff} {donation.unit}).', 'danger')
                return redirect(url_for('restaurant.edit_donation', id=id))
            donation.available_quantity = new_quantity - reserved_diff
            donation.quantity = new_quantity
            if donation.available_quantity == 0 and donation.status == 'Available':
                donation.status = 'Fully Reserved'
            elif donation.available_quantity > 0 and donation.status == 'Fully Reserved':
                donation.status = 'Partially Reserved'

        donation.unit = request.form.get('unit', donation.unit).strip()
        donation.food_type = request.form.get('food_type', donation.food_type).strip()
        donation.address = request.form.get('address', donation.address).strip()
        donation.allergens = request.form.get('allergens', donation.allergens).strip()
        donation.storage_instructions = request.form.get('storage_instructions', donation.storage_instructions).strip()

        deadline_str = request.form.get('pickup_deadline')
        if deadline_str:
            try:
                donation.pickup_deadline = datetime.fromisoformat(deadline_str)
            except ValueError:
                pass

        db.session.commit()
        log_activity(g.user.id, 'DONATION_UPDATED', f"Updated donation #{donation.id}: {donation.food_name}")
        flash('Donation listing updated successfully.', 'success')
        return redirect(url_for('restaurant.listings'))

    return render_template('restaurant/edit_donation.html', donation=donation)

@bp.route('/donations/<int:id>/cancel', methods=['POST'])
@login_required
@role_required(['restaurant'])
def cancel_donation(id):
    restaurant = get_restaurant_or_404()
    donation = FoodDonation.query.filter_by(id=id, restaurant_id=restaurant.id).first_or_404()

    if donation.status == 'Collected':
        flash('Cannot cancel a donation that has already been collected.', 'danger')
        return redirect(url_for('restaurant.listings'))

    donation.status = 'Cancelled'
    donation.available_quantity = 0

    # Also reject any pending reservations
    for res in donation.reservations.filter_by(status='Pending').all():
        res.status = 'Rejected'
        res.rejection_reason = 'Donation cancelled by restaurant'

    db.session.commit()
    log_activity(g.user.id, 'DONATION_CANCELLED', f"Cancelled donation #{donation.id}: {donation.food_name}")
    flash(f"Donation #{donation.id} has been cancelled.", 'info')
    return redirect(url_for('restaurant.listings'))

@bp.route('/reservations')
@login_required
@role_required(['restaurant'])
def reservations():
    restaurant = get_restaurant_or_404()
    status_filter = request.args.get('status', 'All')

    query = Reservation.query.join(FoodDonation).filter(FoodDonation.restaurant_id == restaurant.id)
    if status_filter != 'All':
        query = query.filter(Reservation.status == status_filter)

    reservations_list = query.order_by(Reservation.created_at.desc()).all()

    return render_template(
        'restaurant/reservations.html',
        restaurant=restaurant,
        reservations=reservations_list,
        status_filter=status_filter
    )

@bp.route('/reservations/<int:id>/action', methods=['POST'])
@login_required
@role_required(['restaurant'])
def reservation_action(id):
    restaurant = get_restaurant_or_404()
    reservation = Reservation.query.join(FoodDonation).filter(
        Reservation.id == id,
        FoodDonation.restaurant_id == restaurant.id
    ).first_or_404()

    action = request.form.get('action')  # 'approve' or 'reject'
    reason = request.form.get('reason', '').strip()

    if action == 'approve':
        if reservation.status != 'Pending':
            flash('This reservation has already been handled.', 'warning')
            return redirect(url_for('restaurant.reservations'))

        reservation.status = 'Approved'
        # Generate 6-digit pickup OTP
        reservation.pickup_otp = str(random.randint(100000, 999999))
        db.session.commit()

        log_activity(g.user.id, 'RESERVATION_APPROVED', f"Approved reservation #{reservation.id} for NGO '{reservation.ngo.ngo_name}'")
        flash(f"Reservation #{reservation.id} approved! Pickup OTP generated: {reservation.pickup_otp}", 'success')

    elif action == 'reject':
        if reservation.status != 'Pending':
            flash('This reservation is not in pending state.', 'warning')
            return redirect(url_for('restaurant.reservations'))

        reservation.status = 'Rejected'
        reservation.rejection_reason = reason or 'Declined by restaurant'
        
        # Return the reserved quantity back to available quantity!
        donation = reservation.donation
        donation.available_quantity += reservation.requested_quantity
        if donation.available_quantity > 0:
            donation.status = 'Available' if donation.available_quantity == donation.quantity else 'Partially Reserved'

        db.session.commit()
        log_activity(g.user.id, 'RESERVATION_REJECTED', f"Rejected reservation #{reservation.id}")
        flash(f"Reservation #{reservation.id} rejected and quantity restored to listing.", 'info')

    return redirect(url_for('restaurant.reservations'))

@bp.route('/collections')
@login_required
@role_required(['restaurant'])
def collections():
    restaurant = get_restaurant_or_404()
    collections_list = Collection.query.join(Reservation).join(FoodDonation).filter(
        FoodDonation.restaurant_id == restaurant.id
    ).order_by(Collection.collected_at.desc()).all()

    # Also list approved reservations ready for collection handover
    ready_for_pickup = Reservation.query.join(FoodDonation).filter(
        FoodDonation.restaurant_id == restaurant.id,
        Reservation.status == 'Approved'
    ).all()

    return render_template(
        'restaurant/collections.html',
        restaurant=restaurant,
        collections=collections_list,
        ready_for_pickup=ready_for_pickup
    )

@bp.route('/collections/confirm', methods=['POST'])
@login_required
@role_required(['restaurant'])
def confirm_collection():
    restaurant = get_restaurant_or_404()
    reservation_id = request.form.get('reservation_id', type=int)
    entered_otp = request.form.get('otp', '').strip()
    collector_name = request.form.get('collector_name', '').strip()
    notes = request.form.get('notes', '').strip()

    reservation = Reservation.query.join(FoodDonation).filter(
        Reservation.id == reservation_id,
        FoodDonation.restaurant_id == restaurant.id
    ).first_or_404()

    if reservation.status != 'Approved':
        flash('Reservation must be in Approved state to complete collection.', 'danger')
        return redirect(url_for('restaurant.collections'))

    # If an OTP was assigned, check it
    if reservation.pickup_otp and entered_otp and reservation.pickup_otp != entered_otp:
        flash('Invalid Pickup OTP code. Please confirm with the NGO representative.', 'danger')
        return redirect(url_for('restaurant.collections'))

    # Mark reservation as collected
    reservation.status = 'Collected'

    # Create collection record
    collection = Collection.query.filter_by(reservation_id=reservation.id).first()
    if not collection:
        collection = Collection(
            reservation_id=reservation.id,
            collected_quantity=reservation.requested_quantity,
            collected_at=datetime.now(),
            confirmation_status='Confirmed',
            collector_name=collector_name or reservation.ngo.contact_person,
            notes=notes
        )
        db.session.add(collection)
    else:
        collection.confirmation_status = 'Confirmed'
        collection.collected_at = datetime.now()
        if collector_name:
            collection.collector_name = collector_name
        if notes:
            collection.notes = notes

    # Check if all donations quantity is now exhausted
    donation = reservation.donation
    if donation.available_quantity <= 0:
        # Check if all reservations for this donation are completed
        active_res = donation.reservations.filter(Reservation.status.in_(['Pending', 'Approved'])).count()
        if active_res == 0:
            donation.status = 'Collected'

    db.session.commit()
    log_activity(g.user.id, 'COLLECTION_COMPLETED', f"Confirmed collection for reservation #{reservation.id} ({reservation.requested_quantity} {donation.unit})")
    flash(f"Collection confirmed! {reservation.requested_quantity} {donation.unit} marked successfully handed over to {reservation.ngo.ngo_name}.", 'success')
    return redirect(url_for('restaurant.collections'))

@bp.route('/impact')
@login_required
@role_required(['restaurant'])
def impact():
    restaurant = get_restaurant_or_404()
    metrics = get_impact_metrics(role='restaurant', entity_id=restaurant.id)
    return render_template('restaurant/impact.html', restaurant=restaurant, impact=metrics)

@bp.route('/profile', methods=['GET', 'POST'])
@login_required
@role_required(['restaurant'])
def profile():
    restaurant = get_restaurant_or_404()

    if request.method == 'POST':
        restaurant.restaurant_name = request.form.get('restaurant_name', restaurant.restaurant_name).strip()
        restaurant.address = request.form.get('address', restaurant.address).strip()
        restaurant.location = request.form.get('location', restaurant.location).strip()
        restaurant.contact_person = request.form.get('contact_person', restaurant.contact_person).strip()
        restaurant.cuisine_type = request.form.get('cuisine_type', restaurant.cuisine_type).strip()
        restaurant.fssai_license = request.form.get('fssai_license', restaurant.fssai_license).strip()
        restaurant.description = request.form.get('description', restaurant.description).strip()
        g.user.phone = request.form.get('phone', g.user.phone).strip()

        db.session.commit()
        flash('Profile details updated successfully.', 'success')
        return redirect(url_for('restaurant.profile'))

    return render_template('restaurant/profile.html', restaurant=restaurant)
