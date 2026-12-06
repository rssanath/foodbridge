from flask import render_template, request, flash, redirect, url_for, g
from datetime import datetime
from app.main import bp
from app.models import db, FoodDonation, Restaurant, NGO, Complaint, User
from app.services.matching import smart_match_donations
from app.services.impact import get_impact_metrics
from app.auth.decorators import login_required, log_activity

@bp.route('/')
def index():
    # Fetch impact metrics for public view
    impact = get_impact_metrics()
    
    # Fetch top available donations preview
    scored_donations = smart_match_donations(sort_by='urgency')[:6]
    preview_donations = [item['donation'] for item in scored_donations]

    return render_template(
        'index.html',
        impact=impact,
        preview_donations=preview_donations
    )

@bp.route('/about')
def about():
    impact = get_impact_metrics()
    return render_template('about.html', impact=impact)

@bp.route('/how-it-works')
def how_it_works():
    return render_template('how_it_works.html')

@bp.route('/donations')
def public_donations():
    q = request.args.get('q', '').strip()
    category = request.args.get('category', 'All')
    food_type = request.args.get('food_type', 'All')
    urgency = request.args.get('urgency', 'All')
    location = request.args.get('location', '').strip()
    sort_by = request.args.get('sort_by', 'urgency')

    matched = smart_match_donations(
        query=q,
        category=category,
        food_type=food_type,
        urgency=urgency,
        location=location,
        sort_by=sort_by
    )

    categories = ['All', 'Cooked Meals', 'Bakery & Bread', 'Packaged Goods', 'Produce & Veggies', 'Dairy & Eggs', 'Beverages']
    food_types = ['All', 'Vegetarian', 'Non-Vegetarian', 'Vegan']
    urgency_levels = ['All', 'High', 'Medium', 'Low']

    return render_template(
        'public_donations.html',
        donations=matched,
        q=q,
        category=category,
        food_type=food_type,
        urgency=urgency,
        location=location,
        sort_by=sort_by,
        categories=categories,
        food_types=food_types,
        urgency_levels=urgency_levels
    )

@bp.route('/complaints/new', methods=['GET', 'POST'])
@login_required
def file_complaint():
    if request.method == 'POST':
        subject = request.form.get('subject', '').strip()
        description = request.form.get('description', '').strip()
        related_type = request.form.get('related_type', 'General')
        related_id = request.form.get('related_id', type=int)

        if not subject or not description:
            flash('Please provide both subject and description.', 'danger')
            return redirect(url_for('main.file_complaint'))

        complaint = Complaint(
            user_id=g.user.id,
            subject=subject,
            description=description,
            related_type=related_type,
            related_id=related_id
        )
        db.session.add(complaint)
        db.session.commit()

        log_activity(g.user.id, 'COMPLAINT_FILED', f'Complaint #{complaint.id} filed: {subject[:40]}')
        flash('Your complaint or feedback has been submitted to the administration team.', 'success')
        return redirect(url_for('main.my_complaints'))

    return render_template('shared/file_complaint.html')

@bp.route('/complaints/my')
@login_required
def my_complaints():
    complaints = Complaint.query.filter_by(user_id=g.user.id).order_by(Complaint.created_at.desc()).all()
    return render_template('shared/my_complaints.html', complaints=complaints)
