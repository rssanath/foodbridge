from functools import wraps
from flask import g, flash, redirect, url_for, request
from app.models import db, ActivityLog

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if g.user is None:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('auth.login', next=request.url))
        if not g.user.is_active:
            flash('Your account has been suspended. Please contact support.', 'danger')
            return redirect(url_for('auth.logout'))
        return f(*args, **kwargs)
    return decorated_function

def role_required(allowed_roles):
    """
    allowed_roles: list of allowed role strings, e.g. ['restaurant'] or ['admin']
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if g.user is None:
                flash('Please log in first.', 'warning')
                return redirect(url_for('auth.login', next=request.url))
            
            if not g.user.is_active:
                flash('Your account has been suspended. Please contact administrator.', 'danger')
                return redirect(url_for('auth.logout'))

            if g.user.role not in allowed_roles and not g.user.is_admin:
                flash('Access denied. You do not have permission for this section.', 'danger')
                if g.user.is_restaurant:
                    return redirect(url_for('restaurant.dashboard'))
                elif g.user.is_ngo:
                    return redirect(url_for('ngo.dashboard'))
                else:
                    return redirect(url_for('main.index'))
            
            # Check verification status for restaurants and NGOs
            if g.user.role in ['restaurant', 'ngo'] and g.user.verification_status != 'approved':
                if g.user.verification_status == 'pending':
                    flash('Your account registration is currently Pending Admin Verification. Some features are restricted until approved.', 'info')
                elif g.user.verification_status == 'rejected':
                    flash(f'Your verification was rejected. Reason: {g.user.verification_notes or "Did not meet criteria"}.', 'danger')

            return f(*args, **kwargs)
        return decorated_function
    return decorator

def verified_only(f):
    """Enforces that account must be approved before performing sensitive actions like creating listings or reserving"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if g.user is None:
            return redirect(url_for('auth.login'))
        if g.user.verification_status != 'approved' and not g.user.is_admin:
            flash('Your account must be approved by an administrator before performing this action.', 'warning')
            if g.user.is_restaurant:
                return redirect(url_for('restaurant.dashboard'))
            elif g.user.is_ngo:
                return redirect(url_for('ngo.dashboard'))
            return redirect(url_for('main.index'))
        return f(*args, **kwargs)
    return decorated_function

def log_activity(user_id, activity_type, description):
    try:
        activity = ActivityLog(user_id=user_id, activity_type=activity_type, description=description)
        db.session.add(activity)
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        print(f"Failed to log activity: {e}")
