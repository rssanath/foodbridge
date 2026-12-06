import os
from app import create_app, db

app = create_app()

# Ensure database tables exist and seed demo accounts on an empty database (e.g. fresh Render deploy)
with app.app_context():
    db.create_all()
    if os.environ.get('AUTO_SEED_DEMO', '1') == '1':
        from seed import seed_if_empty
        seed_if_empty(app)

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('FLASK_DEBUG', '1') == '1'
    print(f"Starting FoodBridge application on http://127.0.0.1:{port}")
    app.run(host='0.0.0.0', port=port, debug=debug)
