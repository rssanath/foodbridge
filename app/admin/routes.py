from datetime import datetime, timezone
from flask import render_template, request, flash, redirect, url_for, g
from app.admin import bp
from app.models import db, User, Restaurant, NGO, FoodDonation, Reservation, Collection, Complaint, ActivityLog
from app.auth.decorators import login_required, role_required, log_activity
from app.services.impact import get_impact_metrics

@bp.route('/dashboard')
@login_required
@role_required(['admin'])
def dashboard():
    # Platform stats
    total_users = User.query.count()
    restaurants_count = Restaurant.query.count()
    ngos_count = NGO.query.count()
    pending_verifications = User.query.filter_by(verification_status='pending').count()

    total_donations = FoodDonation.query.count()
    active_reservations = Reservation.query.filter(Reservation.status.in_(['Pending', 'Approved'])).count()
    completed_collections = Collection.query.filter_by(confirmation_status='Confirmed').count()

    impact = get_impact_metrics()

    # Recent activity logs
    recent_activities = ActivityLog.query.order_by(ActivityLog.timestamp.desc()).limit(10).all()

    # Pending verifications queue preview
    pending_users = User.query.filter_by(verification_status='pending').order_by(User.created_at.asc()).limit(5).all()

    # Open complaints
    open_complaints_count = Complaint.query.filter_by(status='Open').count()

    return render_template(
        'admin/dashboard.html',
        total_users=total_users,
        restaurants_count=restaurants_count,
        ngos_count=ngos_count,
        pending_verifications=pending_verifications,
        total_donations=total_donations,
        active_reservations=active_reservations,
        completed_collections=completed_collections,
        open_complaints_count=open_complaints_count,
        impact=impact,
        recent_activities=recent_activities,
        pending_users=pending_users
    )

@bp.route('/users')
@login_required
@role_required(['admin'])
def users():
    role_filter = request.args.get('role', 'All')
    status_filter = request.args.get('status', 'All')
    search_q = request.args.get('q', '').strip()

    query = User.query
    if role_filter != 'All':
        query = query.filter_by(role=role_filter)
    if status_filter != 'All':
        query = query.filter_by(verification_status=status_filter)
    if search_q:
        search_term = f"%{search_q}%"
        query = query.filter((User.name.ilike(search_term)) | (User.email.ilike(search_term)) | (User.phone.ilike(search_term)))

    all_users = query.order_by(User.created_at.desc()).all()

    return render_template(
        'admin/users.html',
        users=all_users,
        role_filter=role_filter,
        status_filter=status_filter,
        search_q=search_q
    )

@bp.route('/users/<int:id>/status', methods=['POST'])
@login_required
@role_required(['admin'])
def update_user_status(id):
    user = User.query.get_or_404(id)
    action = request.form.get('action')  # 'approve', 'reject', 'suspend', 'reactivate'
    notes = request.form.get('notes', '').strip()

    if action == 'approve':
        user.verification_status = 'approved'
        user.is_active = True
        user.verification_notes = notes or 'Verified and approved by admin'
        log_activity(g.user.id, 'USER_VERIFIED', f"Approved user #{user.id} ({user.email})")
        flash(f"User {user.email} approved successfully.", 'success')

    elif action == 'reject':
        user.verification_status = 'rejected'
        user.verification_notes = notes or 'Registration details could not be verified'
        log_activity(g.user.id, 'USER_REJECTED', f"Rejected user #{user.id} ({user.email})")
        flash(f"User {user.email} has been marked as rejected.", 'warning')

    elif action == 'suspend':
        user.is_active = False
        log_activity(g.user.id, 'USER_SUSPENDED', f"Suspended user #{user.id} ({user.email})")
        flash(f"User {user.email} suspended.", 'danger')

    elif action == 'reactivate':
        user.is_active = True
        log_activity(g.user.id, 'USER_REACTIVATED', f"Reactivated user #{user.id} ({user.email})")
        flash(f"User {user.email} reactivated.", 'success')

    db.session.commit()
    return redirect(request.referrer or url_for('admin.users'))

@bp.route('/verifications')
@login_required
@role_required(['admin'])
def verifications():
    pending_users = User.query.filter_by(verification_status='pending').order_by(User.created_at.asc()).all()
    recent_reviewed = User.query.filter(User.verification_status.in_(['approved', 'rejected'])).order_by(User.updated_at.desc()).limit(10).all()

    return render_template(
        'admin/verifications.html',
        pending_users=pending_users,
        recent_reviewed=recent_reviewed
    )

@bp.route('/donations')
@login_required
@role_required(['admin'])
def donations():
    category = request.args.get('category', 'All')
    status = request.args.get('status', 'All')

    query = FoodDonation.query
    if category != 'All':
        query = query.filter_by(category=category)
    if status != 'All':
        query = query.filter_by(status=status)

    donations_list = query.order_by(FoodDonation.created_at.desc()).all()

    return render_template(
        'admin/donations.html',
        donations=donations_list,
        category=category,
        status=status
    )

@bp.route('/reservations')
@login_required
@role_required(['admin'])
def reservations():
    status = request.args.get('status', 'All')
    query = Reservation.query
    if status != 'All':
        query = query.filter_by(status=status)
    
    reservations_list = query.order_by(Reservation.created_at.desc()).all()

    return render_template(
        'admin/reservations.html',
        reservations=reservations_list,
        status=status
    )

@bp.route('/collections')
@login_required
@role_required(['admin'])
def collections():
    collections_list = Collection.query.order_by(Collection.collected_at.desc()).all()
    return render_template('admin/collections.html', collections=collections_list)

@bp.route('/complaints')
@login_required
@role_required(['admin'])
def complaints():
    status_filter = request.args.get('status', 'All')
    query = Complaint.query
    if status_filter != 'All':
        query = query.filter_by(status=status_filter)

    complaints_list = query.order_by(Complaint.created_at.desc()).all()

    return render_template(
        'admin/complaints.html',
        complaints=complaints_list,
        status_filter=status_filter
    )

@bp.route('/complaints/<int:id>/update', methods=['POST'])
@login_required
@role_required(['admin'])
def update_complaint(id):
    complaint = Complaint.query.get_or_404(id)
    new_status = request.form.get('status', complaint.status)
    admin_notes = request.form.get('admin_notes', '').strip()

    complaint.status = new_status
    if admin_notes:
        complaint.admin_notes = admin_notes
    if new_status == 'Resolved':
        complaint.resolved_at = datetime.now()

    db.session.commit()
    log_activity(g.user.id, 'COMPLAINT_RESOLVED', f"Updated complaint #{complaint.id} status to '{new_status}'")
    flash(f"Complaint #{complaint.id} updated successfully.", 'success')
    return redirect(url_for('admin.complaints'))

@bp.route('/reports')
@login_required
@role_required(['admin'])
def reports():
    impact = get_impact_metrics()

    # Top contributing restaurants
    restaurants = Restaurant.query.all()
    restaurant_leaderboard = []
    for r in restaurants:
        r_impact = get_impact_metrics(role='restaurant', entity_id=r.id)
        restaurant_leaderboard.append({
            'name': r.restaurant_name,
            'location': r.location,
            'donations': r_impact['total_donations_count'],
            'meals': r_impact['total_meals_rescued'],
            'kg': r_impact['total_kg_rescued']
        })
    restaurant_leaderboard.sort(key=lambda x: x['meals'], reverse=True)

    # Top recipient NGOs
    ngos = NGO.query.all()
    ngo_leaderboard = []
    for n in ngos:
        n_impact = get_impact_metrics(role='ngo', entity_id=n.id)
        ngo_leaderboard.append({
            'name': n.ngo_name,
            'location': n.location,
            'collections': n_impact['total_collections_count'],
            'meals': n_impact['total_meals_rescued'],
            'kg': n_impact['total_kg_rescued']
        })
    ngo_leaderboard.sort(key=lambda x: x['meals'], reverse=True)

    return render_template(
        'admin/reports.html',
        impact=impact,
        restaurant_leaderboard=restaurant_leaderboard,
        ngo_leaderboard=ngo_leaderboard
    )

@bp.route('/logs')
@login_required
@role_required(['admin'])
def logs():
    logs_list = ActivityLog.query.order_by(ActivityLog.timestamp.desc()).limit(150).all()
    return render_template('admin/logs.html', logs=logs_list)
