from flask import render_template, request, flash, redirect, url_for, session, g
from app.auth import bp
from app.models import db, User, Restaurant, NGO
from app.auth.decorators import log_activity

@bp.route('/register', methods=['GET', 'POST'])
def register():
    if g.user is not None:
        if g.user.is_restaurant:
            return redirect(url_for('restaurant.dashboard'))
        elif g.user.is_ngo:
            return redirect(url_for('ngo.dashboard'))
        elif g.user.is_admin:
            return redirect(url_for('admin.dashboard'))
        return redirect(url_for('main.index'))

    if request.method == 'POST':
        role = request.form.get('role', '').strip().lower()
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()
        phone = request.form.get('phone', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')

        # Basic validations
        if role not in ['restaurant', 'ngo']:
            flash('Invalid role selected. Please choose Restaurant or NGO.', 'danger')
            return redirect(url_for('auth.register'))

        if not name or not email or not phone or not password:
            flash('All core fields are required.', 'danger')
            return redirect(url_for('auth.register'))

        if password != confirm_password:
            flash('Passwords do not match.', 'danger')
            return redirect(url_for('auth.register'))

        if len(password) < 6:
            flash('Password must be at least 6 characters long.', 'danger')
            return redirect(url_for('auth.register'))

        # Check existing email
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            flash('An account with this email already exists. Please log in.', 'danger')
            return redirect(url_for('auth.login'))

        # Create user
        user = User(
            name=name,
            email=email,
            phone=phone,
            role=role,
            verification_status='pending',
            is_active=True
        )
        user.set_password(password)
        db.session.add(user)
        db.session.flush()  # get user.id

        # Role-specific fields
        if role == 'restaurant':
            restaurant_name = request.form.get('restaurant_name', '').strip() or name
            address = request.form.get('address', '').strip()
            location = request.form.get('location', '').strip()
            contact_person = request.form.get('contact_person', '').strip() or name
            cuisine_type = request.form.get('cuisine_type', 'Multi-Cuisine').strip()
            fssai_license = request.form.get('fssai_license', '').strip()
            description = request.form.get('description', '').strip()

            if not address or not location:
                db.session.rollback()
                flash('Restaurant address and city/area location are required.', 'danger')
                return redirect(url_for('auth.register'))

            restaurant = Restaurant(
                user_id=user.id,
                restaurant_name=restaurant_name,
                address=address,
                location=location,
                contact_person=contact_person,
                cuisine_type=cuisine_type,
                fssai_license=fssai_license,
                description=description
            )
            db.session.add(restaurant)

        elif role == 'ngo':
            ngo_name = request.form.get('ngo_name', '').strip() or name
            registration_number = request.form.get('registration_number', '').strip()
            address = request.form.get('address', '').strip()
            location = request.form.get('location', '').strip()
            contact_person = request.form.get('contact_person', '').strip() or name
            capacity = request.form.get('capacity_daily_meals', 100, type=int)
            organization_details = request.form.get('organization_details', '').strip()

            if not registration_number or not address or not location:
                db.session.rollback()
                flash('NGO registration number, address, and city/area are required.', 'danger')
                return redirect(url_for('auth.register'))

            ngo = NGO(
                user_id=user.id,
                ngo_name=ngo_name,
                registration_number=registration_number,
                address=address,
                location=location,
                contact_person=contact_person,
                capacity_daily_meals=capacity,
                organization_details=organization_details
            )
            db.session.add(ngo)

        db.session.commit()
        log_activity(user.id, 'USER_REGISTERED', f"New {role.upper()} registration: {user.name} ({user.email})")

        flash('Registration successful! Your account is submitted for verification. You can log in now.', 'success')
        return redirect(url_for('auth.login'))

    initial_role = request.args.get('role', 'restaurant')
    return render_template('auth/register.html', initial_role=initial_role)

@bp.route('/login', methods=['GET', 'POST'])
def login():
    if g.user is not None:
        if g.user.is_restaurant:
            return redirect(url_for('restaurant.dashboard'))
        elif g.user.is_ngo:
            return redirect(url_for('ngo.dashboard'))
        elif g.user.is_admin:
            return redirect(url_for('admin.dashboard'))
        return redirect(url_for('main.index'))

    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')

        user = User.query.filter_by(email=email).first()

        if user is None or not user.check_password(password):
            flash('Invalid email or password. Please check your credentials.', 'danger')
            return redirect(url_for('auth.login'))

        if not user.is_active:
            flash('Your account is currently suspended. Please contact the administrator.', 'danger')
            return redirect(url_for('auth.login'))

        # Log user in
        session.clear()
        session['user_id'] = user.id
        session.permanent = True

        log_activity(user.id, 'USER_LOGIN', f"User logged in: {user.email}")
        flash(f'Welcome back, {user.name}!', 'success')

        next_page = request.args.get('next')
        if next_page and not next_page.startswith('/auth/logout'):
            return redirect(next_page)

        if user.is_admin:
            return redirect(url_for('admin.dashboard'))
        elif user.is_restaurant:
            return redirect(url_for('restaurant.dashboard'))
        elif user.is_ngo:
            return redirect(url_for('ngo.dashboard'))
        return redirect(url_for('main.index'))

    return render_template('auth/login.html')

@bp.route('/logout')
def logout():
    user_id = session.get('user_id')
    if user_id:
        log_activity(user_id, 'USER_LOGOUT', "User logged out")
    session.clear()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('main.index'))
