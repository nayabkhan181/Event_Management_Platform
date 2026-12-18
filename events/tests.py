from datetime import time, timedelta
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.captcha import CAPTCHA_SESSION_KEY
from accounts.models import User
from bookings.models import Booking
from events.models import Category, Event


class EventPlatformWorkflowTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username='testadmin',
            email='admin@test.com',
            password='Password123!',
            role=User.ROLE_ADMIN,
        )
        self.organizer = User.objects.create_user(
            username='testorg',
            email='org@test.com',
            password='Password123!',
            role=User.ROLE_ORGANIZER,
            organization_name='Test Org',
        )
        self.other_organizer = User.objects.create_user(
            username='otherorg',
            email='otherorg@test.com',
            password='Password123!',
            role=User.ROLE_ORGANIZER,
        )
        self.attendee = User.objects.create_user(
            username='testuser',
            email='user@test.com',
            password='Password123!',
            role=User.ROLE_USER,
            first_name='Sam',
            last_name='Taylor',
        )
        self.category = Category.objects.create(name='Technology', icon='bi-cpu')
        self.event = Event.objects.create(
            title='Django Summit',
            description='A conference for Django developers.',
            date=timezone.localdate() + timedelta(days=10),
            time=time(10, 0),
            venue='Main Hall',
            city='San Francisco',
            ticket_price=Decimal('50.00'),
            total_tickets=5,
            available_tickets=5,
            category=self.category,
            organizer=self.organizer,
            is_featured=True,
        )
        self.sold_out_event = Event.objects.create(
            title='Sold Out Workshop',
            description='No tickets left.',
            date=timezone.localdate() + timedelta(days=12),
            time=time(14, 0),
            venue='Room B',
            city='Seattle',
            ticket_price=Decimal('20.00'),
            total_tickets=10,
            available_tickets=0,
            category=self.category,
            organizer=self.organizer,
        )

    def _get_captcha_code(self):
        resp = self.client.get(reverse('accounts:captcha_image'))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp['Content-Type'], 'image/png')
        return self.client.session[CAPTCHA_SESSION_KEY]

    def test_root_is_login_and_public_pages_render(self):
        root_resp = self.client.get(reverse('root'))
        self.assertEqual(root_resp.status_code, 200)
        self.assertContains(root_resp, 'CAPTCHA Verification')
        self.assertEqual(self.client.get(reverse('events:home')).status_code, 200)
        self.assertEqual(self.client.get(reverse('events:list')).status_code, 200)
        self.assertEqual(
            self.client.get(reverse('events:detail', args=[self.event.slug])).status_code,
            200,
        )

    def test_search_and_filter_events(self):
        resp = self.client.get(reverse('events:list'), {'q': 'Django'})
        self.assertContains(resp, 'Django Summit')
        self.assertNotContains(resp, 'Sold Out Workshop')

    def test_login_requires_valid_captcha(self):
        # Missing CAPTCHA rejected
        self._get_captcha_code()
        resp = self.client.post(
            reverse('accounts:login'),
            {'identifier': 'testuser', 'password': 'Password123!', 'captcha': ''},
        )
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(resp.wsgi_request.user.is_authenticated)

        # Wrong CAPTCHA rejected
        self._get_captcha_code()
        resp = self.client.post(
            reverse('accounts:login'),
            {'identifier': 'testuser', 'password': 'Password123!', 'captcha': 'WRONG1'},
        )
        self.assertFalse(resp.wsgi_request.user.is_authenticated)

        # Valid CAPTCHA + email login succeeds
        code = self._get_captcha_code()
        resp = self.client.post(
            reverse('accounts:login'),
            {'identifier': 'user@test.com', 'password': 'Password123!', 'captcha': code},
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.wsgi_request.user.is_authenticated)

    def test_registration_requires_valid_captcha(self):
        # Wrong CAPTCHA rejected
        self._get_captcha_code()
        resp = self.client.post(
            reverse('accounts:register'),
            {
                'full_name': 'New User',
                'email': 'newuser@test.com',
                'username': 'newuser',
                'role': User.ROLE_USER,
                'organization_name': '',
                'password1': 'StrongPass99!',
                'password2': 'StrongPass99!',
                'captcha': 'BAD999',
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(User.objects.filter(username='newuser').exists())

        # Valid CAPTCHA succeeds
        code = self._get_captcha_code()
        resp = self.client.post(
            reverse('accounts:register'),
            {
                'full_name': 'New User',
                'email': 'newuser@test.com',
                'username': 'newuser',
                'role': User.ROLE_USER,
                'organization_name': '',
                'password1': 'StrongPass99!',
                'password2': 'StrongPass99!',
                'captcha': code,
            },
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        created_user = User.objects.get(username='newuser')
        self.assertEqual(created_user.first_name, 'New')
        self.assertEqual(created_user.last_name, 'User')

    def test_role_based_access_control(self):
        # Unauthenticated redirected for all protected dashboard routes
        for url_name in (
            'dashboard:admin',
            'dashboard:organizer',
            'dashboard:user',
            'dashboard:attendees',
            'dashboard:reports',
            'dashboard:admin_events',
            'dashboard:admin_bookings',
            'dashboard:admin_users',
            'dashboard:admin_categories',
        ):
            self.assertEqual(self.client.get(reverse(url_name)).status_code, 302)

        # Attendee cannot access admin, organizer, or reports/attendees routes
        self.client.force_login(self.attendee)
        self.assertEqual(self.client.get(reverse('dashboard:user')).status_code, 200)
        self.assertEqual(self.client.get(reverse('dashboard:admin')).status_code, 302)
        self.assertEqual(self.client.get(reverse('dashboard:organizer')).status_code, 302)
        self.assertEqual(self.client.get(reverse('dashboard:attendees')).status_code, 302)
        self.assertEqual(self.client.get(reverse('dashboard:reports')).status_code, 302)
        self.assertEqual(self.client.get(reverse('events:create')).status_code, 302)

        # Organizer can access organizer, attendees, reports, but not admin-only pages
        self.client.force_login(self.other_organizer)
        self.assertEqual(self.client.get(reverse('dashboard:organizer')).status_code, 200)
        self.assertEqual(self.client.get(reverse('dashboard:attendees')).status_code, 200)
        self.assertEqual(self.client.get(reverse('dashboard:reports')).status_code, 200)
        self.assertEqual(self.client.get(reverse('dashboard:admin')).status_code, 302)
        self.assertEqual(
            self.client.get(reverse('events:edit', args=[self.event.slug])).status_code,
            302,
        )

        # Admin can access all admin pages
        self.client.force_login(self.admin)
        for url_name in (
            'dashboard:admin',
            'dashboard:admin_users',
            'dashboard:admin_events',
            'dashboard:admin_bookings',
            'dashboard:admin_categories',
            'dashboard:attendees',
            'dashboard:reports',
        ):
            self.assertEqual(self.client.get(reverse(url_name)).status_code, 200)

    def test_organizer_event_crud_and_publish_toggle(self):
        self.client.force_login(self.organizer)
        create_resp = self.client.post(
            reverse('events:create'),
            {
                'title': 'New Tech Meetup',
                'category': self.category.pk,
                'description': 'Monthly meetup',
                'date': (timezone.localdate() + timedelta(days=20)).isoformat(),
                'time': '18:00',
                'venue': 'Tech Hub',
                'city': 'Austin',
                'ticket_price': '0.00',
                'total_tickets': 50,
                'status': Event.STATUS_PUBLISHED,
            },
            follow=True,
        )
        self.assertEqual(create_resp.status_code, 200)
        created = Event.objects.get(title='New Tech Meetup')
        self.assertEqual(created.available_tickets, 50)

        # Unpublish & re-publish toggle
        self.client.post(reverse('dashboard:event_toggle_publish', args=[created.slug]))
        created.refresh_from_db()
        self.assertEqual(created.status, Event.STATUS_DRAFT)

        self.client.post(reverse('dashboard:event_toggle_publish', args=[created.slug]))
        created.refresh_from_db()
        self.assertEqual(created.status, Event.STATUS_PUBLISHED)

        # Delete event
        self.client.post(reverse('events:delete', args=[created.slug]))
        self.assertFalse(Event.objects.filter(pk=created.pk).exists())

    def test_booking_approve_cancel_and_sold_out_prevention(self):
        self.client.force_login(self.attendee)

        # Book 2 tickets on Django Summit (5 available -> 3 left)
        resp = self.client.post(
            reverse('bookings:book_event', args=[self.event.slug]),
            {
                'quantity': 2,
                'attendee_name': 'Sam Taylor',
                'attendee_email': 'user@test.com',
                'notes': '',
            },
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        self.event.refresh_from_db()
        self.assertEqual(self.event.available_tickets, 3)

        booking = Booking.objects.get(user=self.attendee, event=self.event)
        self.assertTrue(booking.booking_id.startswith('EVT-'))
        self.assertEqual(booking.total_price, Decimal('100.00'))

        # Attempt to book more than remaining (4 > 3)
        self.client.post(
            reverse('bookings:book_event', args=[self.event.slug]),
            {
                'quantity': 4,
                'attendee_name': 'Sam Taylor',
                'attendee_email': 'user@test.com',
            },
        )
        self.event.refresh_from_db()
        self.assertEqual(self.event.available_tickets, 3)

        # Attempt to book sold out event
        self.client.post(
            reverse('bookings:book_event', args=[self.sold_out_event.slug]),
            {
                'quantity': 1,
                'attendee_name': 'Sam Taylor',
                'attendee_email': 'user@test.com',
            },
        )
        self.assertFalse(
            Booking.objects.filter(user=self.attendee, event=self.sold_out_event).exists()
        )

        # Cancel booking -> restores tickets to 5
        self.client.post(reverse('bookings:cancel', args=[booking.booking_id]))
        booking.refresh_from_db()
        self.event.refresh_from_db()
        self.assertEqual(booking.status, Booking.STATUS_CANCELLED)
        self.assertEqual(self.event.available_tickets, 5)

        # Admin approves cancelled booking -> reserves tickets back to 3
        self.client.force_login(self.admin)
        self.client.post(reverse('bookings:approve', args=[booking.booking_id]))
        booking.refresh_from_db()
        self.event.refresh_from_db()
        self.assertEqual(booking.status, Booking.STATUS_CONFIRMED)
        self.assertEqual(self.event.available_tickets, 3)

    def test_public_portal_hidden_and_theme_toggle_present(self):
        # Public Event Portal URL still works
        home_resp = self.client.get(reverse('events:home'))
        self.assertEqual(home_resp.status_code, 200)
        self.assertContains(home_resp, 'ef-theme-toggle')

        # Admin, Organizer, and Attendee dashboards hide "Public Event Portal" and include theme toggle
        for usr, url_name in (
            (self.admin, 'dashboard:admin'),
            (self.organizer, 'dashboard:organizer'),
            (self.attendee, 'dashboard:user'),
        ):
            self.client.force_login(usr)
            resp = self.client.get(reverse(url_name))
            self.assertEqual(resp.status_code, 200)
            self.assertNotContains(resp, 'Public Event Portal')
            self.assertContains(resp, 'ef-theme-toggle')
            self.assertContains(resp, 'ef_theme')
