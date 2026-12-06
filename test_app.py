import unittest
from datetime import datetime, timedelta
from app import create_app, db
from app.models import User, Restaurant, NGO, FoodDonation, Reservation, Collection, Complaint
from app.services.matching import smart_match_donations
from app.services.impact import get_impact_metrics

class FoodBridgeTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.app.config['WTF_CSRF_ENABLED'] = False
        self.client = self.app.test_client()

    def test_public_routes(self):
        # 1. Landing page
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Good Food Should', response.data)
        self.assertIn(b'Meals Rescued', response.data)

        # 2. About page
        response = self.client.get('/about')
        self.assertEqual(response.status_code, 200)

        # 3. How it works
        response = self.client.get('/how-it-works')
        self.assertEqual(response.status_code, 200)

        # 4. Public donations feed
        response = self.client.get('/donations')
        self.assertEqual(response.status_code, 200)

    def test_auth_workflow(self):
        # Login with Restaurant demo account
        response = self.client.post('/auth/login', data={
            'email': 'restaurant@foodbridge.org',
            'password': 'password123'
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Kitchen Dashboard', response.data)

        # Logout
        response = self.client.get('/auth/logout', follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'logged out', response.data)

        # Login with NGO demo account
        response = self.client.post('/auth/login', data={
            'email': 'ngo@foodbridge.org',
            'password': 'password123'
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Non-Profit Rescue Hub', response.data)

        # Role-based restriction: NGO trying to access restaurant dashboard should be denied
        response = self.client.get('/restaurant/dashboard', follow_redirects=True)
        self.assertIn(b'Access denied', response.data)

        # Logout
        self.client.get('/auth/logout')

        # Login with Admin demo account
        response = self.client.post('/auth/login', data={
            'email': 'admin@foodbridge.org',
            'password': 'admin123'
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Administrative Overview', response.data)

    def test_restaurant_post_and_ngo_reserve(self):
        # 1. Login as restaurant
        self.client.post('/auth/login', data={
            'email': 'restaurant@foodbridge.org',
            'password': 'password123'
        })

        # 2. Add donation
        now = datetime.now()
        post_data = {
            'food_name': 'Test Surplus Fresh Buns',
            'category': 'Bakery & Bread',
            'description': 'Delicious hot fresh buns.',
            'quantity': 30,
            'unit': 'boxes',
            'food_type': 'Vegetarian',
            'preparation_time': now.strftime('%Y-%m-%dT%H:%M'),
            'pickup_deadline': (now + timedelta(hours=3)).strftime('%Y-%m-%dT%H:%M'),
            'expiry_time': (now + timedelta(hours=12)).strftime('%Y-%m-%dT%H:%M'),
            'address': '142 Market Street',
            'allergens': 'Gluten',
            'storage_instructions': 'Room Temperature'
        }
        res = self.client.post('/restaurant/donations/new', data=post_data, follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Test Surplus Fresh Buns', res.data)

        # Verify in DB
        with self.app.app_context():
            don = FoodDonation.query.filter_by(food_name='Test Surplus Fresh Buns').first()
            self.assertIsNotNone(don)
            self.assertEqual(don.available_quantity, 30)
            don_id = don.id

        # 3. Switch to NGO user
        self.client.get('/auth/logout')
        self.client.post('/auth/login', data={
            'email': 'ngo@foodbridge.org',
            'password': 'password123'
        })

        # Reserve 10 boxes (partial reservation)
        reserve_data = {
            'donation_id': don_id,
            'requested_quantity': 10,
            'pickup_time': 'Today in 1 hour',
            'notes': 'Volunteer car en route'
        }
        res = self.client.post('/ngo/reserve', data=reserve_data, follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Reservation submitted', res.data)

        # Verify available quantity decremented to 20
        with self.app.app_context():
            don = FoodDonation.query.get(don_id)
            self.assertEqual(don.available_quantity, 20)
            self.assertEqual(don.status, 'Partially Reserved')
            
            reservation = Reservation.query.filter_by(donation_id=don_id, ngo_id=1).first()
            self.assertIsNotNone(reservation)
            self.assertEqual(reservation.status, 'Pending')
            res_id = reservation.id

        # 4. Switch back to Restaurant to Approve Reservation
        self.client.get('/auth/logout')
        self.client.post('/auth/login', data={
            'email': 'restaurant@foodbridge.org',
            'password': 'password123'
        })

        res = self.client.post(f'/restaurant/reservations/{res_id}/action', data={'action': 'approve'}, follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'approved', res.data)

        # Check pickup OTP was generated
        with self.app.app_context():
            reservation = Reservation.query.get(res_id)
            self.assertEqual(reservation.status, 'Approved')
            self.assertIsNotNone(reservation.pickup_otp)
            otp = reservation.pickup_otp

        # 5. Complete handover collection
        res = self.client.post('/restaurant/collections/confirm', data={
            'reservation_id': res_id,
            'otp': otp,
            'collector_name': 'Sarah Jenkins',
            'notes': 'Successfully handed over'
        }, follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Collection confirmed', res.data)

        # Verify collection record
        with self.app.app_context():
            reservation = Reservation.query.get(res_id)
            self.assertEqual(reservation.status, 'Collected')
            col = Collection.query.filter_by(reservation_id=res_id).first()
            self.assertIsNotNone(col)
            self.assertEqual(col.confirmation_status, 'Confirmed')

    def test_smart_matching_service(self):
        with self.app.app_context():
            ngo = NGO.query.first()
            scored = smart_match_donations(ngo=ngo)
            self.assertIsInstance(scored, list)
            if scored:
                # First element should have high urgency or proximity
                first = scored[0]
                self.assertIn('smart_score', first)
                self.assertIn('urgency_score', first)

    def test_impact_metrics_service(self):
        with self.app.app_context():
            metrics = get_impact_metrics()
            self.assertGreater(metrics['total_meals_rescued'], 0)
            self.assertGreater(metrics['total_kg_rescued'], 0)
            self.assertIn('category_counts', metrics)
            self.assertIn('month_labels', metrics)

if __name__ == '__main__':
    unittest.main()
