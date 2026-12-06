from datetime import datetime, timezone
from flask import render_template, request, flash, redirect, url_for, g
from app.ngo import bp
from app.models import db, FoodDonation, Reservation, Collection, NGO
from app.auth.decorators import login_required, role_required, verified_only, log_activity
from app.services.matching import smart_match_donations
from app.services.impact import get_impact_metrics

def get_ngo_or_404():
    ngo = g.user.ngo_profile
    if not ngo:
        ngo = NGO(
            user_id=g.user.id,
            ngo_name=g.user.name,
            registration_number="REG-PENDING",
            address="City Center",
            location="Downtown",
            contact_person=g.user.name
        )
        db.session.add(ngo)
        db.session.commit()
    return ngo

@bp.route('/dashboard')
@login_required
@role_required(['ngo'])
def dashboard():
    ngo = get_ngo_or_404()

    # Calculate stats
    available_donations_count = FoodDonation.query.filter(
        FoodDonation.status.in_(['Available', 'Partially Reserved']),
        FoodDonation.available_quantity > 0,
        FoodDonation.pickup_deadline > datetime.now()
    ).count()

    my_reservations_count = Reservation.query.filter_by(ngo_id=ngo.id).count()

    pending_collections_count = Reservation.query.filter_by(
        ngo_id=ngo.id,
        status='Approved'
    ).count()

    completed_collections_count = Collection.query.join(Reservation).filter(
        Reservation.ngo_id == ngo.id,
        Collection.confirmation_status == 'Confirmed'
    ).count()

    impact = get_impact_metrics(role='ngo', entity_id=ngo.id)

    # Top urgent / smart matched recommendations for this NGO
    recommendations = smart_match_donations(ngo=ngo, sort_by='smart')[:4]

    # Active reservations that need pickup
    active_pickups = Reservation.query.filter_by(
        ngo_id=ngo.id,
        status='Approved'
    ).order_by(Reservation.created_at.desc()).all()

    return render_template(
        'ngo/dashboard.html',
        ngo=ngo,
        available_donations_count=available_donations_count,
        my_reservations_count=my_reservations_count,
        pending_collections_count=pending_collections_count,
        completed_collections_count=completed_collections_count,
        impact=impact,
        recommendations=recommendations,
        active_pickups=active_pickups
    )

@bp.route('/browse')
@login_required
@role_required(['ngo'])
def browse():
    ngo = get_ngo_or_404()

    query = request.args.get('q', '').strip()
    category = request.args.get('category', 'All')
    food_type = request.args.get('food_type', 'All')
    urgency = request.args.get('urgency', 'All')
    location = request.args.get('location', '').strip()
    min_quantity = request.args.get('min_quantity')
    sort_by = request.args.get('sort_by', 'smart')

    scored_donations = smart_match_donations(
        query=query,
        category=category,
        food_type=food_type,
        urgency=urgency,
        location=location,
        min_quantity=min_quantity,
        ngo=ngo,
        sort_by=sort_by
    )

    categories = ['All', 'Cooked Meals', 'Bakery & Bread', 'Packaged Goods', 'Produce & Veggies', 'Dairy & Eggs', 'Beverages']
    food_types = ['All', 'Vegetarian', 'Non-Vegetarian', 'Vegan']
    urgency_levels = ['All', 'High', 'Medium', 'Low']

    return render_template(
        'ngo/browse.html',
        ngo=ngo,
        scored_donations=scored_donations,
        q=query,
        category=category,
        food_type=food_type,
        urgency=urgency,
        location=location,
        min_quantity=min_quantity,
        sort_by=sort_by,
        categories=categories,
        food_types=food_types,
        urgency_levels=urgency_levels
    )

@bp.route('/donations/<int:id>')
@login_required
@role_required(['ngo'])
def donation_detail(id):
    ngo = get_ngo_or_404()
    donation = FoodDonation.query.get_or_404(id)

    # Check existing active reservation by this NGO for this donation
    existing_reservation = Reservation.query.filter_by(
        donation_id=donation.id,
        ngo_id=ngo.id
    ).filter(Reservation.status.in_(['Pending', 'Approved'])).first()

    return render_template(
        'ngo/donation_detail.html',
        ngo=ngo,
        donation=donation,
        existing_reservation=existing_reservation
    )

@bp.route('/reserve', methods=['POST'])
@login_required
@role_required(['ngo'])
@verified_only
def reserve():
    ngo = get_ngo_or_404()
    donation_id = request.form.get('donation_id', type=int)
    requested_qty = request.form.get('requested_quantity', type=float)
    pickup_time = request.form.get('pickup_time', '').strip()
    notes = request.form.get('notes', '').strip()

    if not donation_id or requested_qty is None or requested_qty <= 0:
        flash('Please specify a valid requested quantity.', 'danger')
        return redirect(url_for('ngo.browse'))

    # Lock donation record for consistency
    donation = FoodDonation.query.with_for_update().get_or_404(donation_id)

    # Check if deadline passed
    now = datetime.now()
    deadline = donation.pickup_deadline.replace(tzinfo=None) if donation.pickup_deadline.tzinfo else donation.pickup_deadline
    if deadline <= now or donation.status in ['Collected', 'Cancelled', 'Expired']:
        flash('This food donation is no longer available for reservation.', 'danger')
        return redirect(url_for('ngo.browse'))

    if requested_qty > donation.available_quantity:
        flash(f'Requested quantity ({requested_qty} {donation.unit}) exceeds available amount ({donation.available_quantity} {donation.unit}).', 'danger')
        return redirect(url_for('ngo.donation_detail', id=donation_id))

    # Update donation available quantity and status
    donation.available_quantity -= requested_qty
    if donation.available_quantity == 0:
        donation.status = 'Fully Reserved'
    else:
        donation.status = 'Partially Reserved'

    # Create reservation
    reservation = Reservation(
        donation_id=donation.id,
        ngo_id=ngo.id,
        requested_quantity=requested_qty,
        pickup_time=pickup_time or 'Within 2 hours',
        notes=notes,
        status='Pending'
    )
    db.session.add(reservation)
    db.session.commit()

    log_activity(g.user.id, 'RESERVATION_REQUESTED', f"Reserved {requested_qty} {donation.unit} of '{donation.food_name}' from {donation.restaurant.restaurant_name}")
    flash(f"Reservation submitted for {requested_qty} {donation.unit} of '{donation.food_name}'! Awaiting restaurant confirmation.", 'success')
    return redirect(url_for('ngo.reservations'))

@bp.route('/reservations')
@login_required
@role_required(['ngo'])
def reservations():
    ngo = get_ngo_or_404()
    status_filter = request.args.get('status', 'All')

    query = Reservation.query.filter_by(ngo_id=ngo.id)
    if status_filter != 'All':
        query = query.filter_by(status=status_filter)

    reservations_list = query.order_by(Reservation.created_at.desc()).all()

    return render_template(
        'ngo/reservations.html',
        ngo=ngo,
        reservations=reservations_list,
        status_filter=status_filter
    )

@bp.route('/reservations/<int:id>/cancel', methods=['POST'])
@login_required
@role_required(['ngo'])
def cancel_reservation(id):
    ngo = get_ngo_or_404()
    reservation = Reservation.query.filter_by(id=id, ngo_id=ngo.id).first_or_404()

    if reservation.status not in ['Pending', 'Approved']:
        flash('Cannot cancel a reservation that is already processed or collected.', 'danger')
        return redirect(url_for('ngo.reservations'))

    donation = reservation.donation
    reservation.status = 'Cancelled'
    reservation.rejection_reason = 'Cancelled by NGO'

    # Return reserved quantity back to available quantity
    donation.available_quantity += reservation.requested_quantity
    if donation.available_quantity > 0:
        donation.status = 'Available' if donation.available_quantity == donation.quantity else 'Partially Reserved'

    db.session.commit()
    log_activity(g.user.id, 'RESERVATION_CANCELLED', f"Cancelled reservation #{reservation.id}")
    flash(f"Reservation #{reservation.id} cancelled. Quantity restored to listing.", 'info')
    return redirect(url_for('ngo.reservations'))

@bp.route('/collections')
@login_required
@role_required(['ngo'])
def collections():
    ngo = get_ngo_or_404()

    collections_list = Collection.query.join(Reservation).filter(
        Reservation.ngo_id == ngo.id
    ).order_by(Collection.collected_at.desc()).all()

    active_pickups = Reservation.query.filter_by(
        ngo_id=ngo.id,
        status='Approved'
    ).order_by(Reservation.created_at.desc()).all()

    return render_template(
        'ngo/collections.html',
        ngo=ngo,
        collections=collections_list,
        active_pickups=active_pickups
    )

@bp.route('/collections/request-pickup/<int:reservation_id>', methods=['POST'])
@login_required
@role_required(['ngo'])
def request_pickup_confirmation(reservation_id):
    ngo = get_ngo_or_404()
    reservation = Reservation.query.filter_by(id=reservation_id, ngo_id=ngo.id).first_or_404()

    if reservation.status != 'Approved':
        flash('Reservation must be approved to submit pickup status.', 'warning')
        return redirect(url_for('ngo.collections'))

    collector_name = request.form.get('collector_name', '').strip() or ngo.contact_person
    notes = request.form.get('notes', '').strip()

    # Record or update collection as pending restaurant final confirmation
    collection = Collection.query.filter_by(reservation_id=reservation.id).first()
    if not collection:
        collection = Collection(
            reservation_id=reservation.id,
            collected_quantity=reservation.requested_quantity,
            collected_at=datetime.now(),
            confirmation_status='Requested',
            collector_name=collector_name,
            notes=notes
        )
        db.session.add(collection)
    else:
        collection.confirmation_status = 'Requested'
        collection.collector_name = collector_name
        collection.notes = notes

    db.session.commit()
    log_activity(g.user.id, 'COLLECTION_PICKUP_REQUESTED', f"NGO reported pickup for reservation #{reservation.id}, awaiting restaurant acknowledgment")
    flash('Pickup completion requested! The restaurant has been notified to confirm handover.', 'info')
    return redirect(url_for('ngo.collections'))

@bp.route('/impact')
@login_required
@role_required(['ngo'])
def impact():
    ngo = get_ngo_or_404()
    metrics = get_impact_metrics(role='ngo', entity_id=ngo.id)
    return render_template('ngo/impact.html', ngo=ngo, impact=metrics)

@bp.route('/profile', methods=['GET', 'POST'])
@login_required
@role_required(['ngo'])
def profile():
    ngo = get_ngo_or_404()

    if request.method == 'POST':
        ngo.ngo_name = request.form.get('ngo_name', ngo.ngo_name).strip()
        ngo.registration_number = request.form.get('registration_number', ngo.registration_number).strip()
        ngo.address = request.form.get('address', ngo.address).strip()
        ngo.location = request.form.get('location', ngo.location).strip()
        ngo.contact_person = request.form.get('contact_person', ngo.contact_person).strip()
        ngo.capacity_daily_meals = request.form.get('capacity_daily_meals', ngo.capacity_daily_meals, type=int)
        ngo.organization_details = request.form.get('organization_details', ngo.organization_details).strip()
        g.user.phone = request.form.get('phone', g.user.phone).strip()

        db.session.commit()
        flash('NGO profile updated successfully.', 'success')
        return redirect(url_for('ngo.profile'))

    return render_template('ngo/profile.html', ngo=ngo)
