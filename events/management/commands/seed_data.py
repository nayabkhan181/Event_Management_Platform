from datetime import date, time, timedelta
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.core.files import File
from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import User
from bookings.models import Booking
from events.models import Category, Event


class Command(BaseCommand):
    help = 'Seed the database with sample users, categories, events, and bookings.'

    def handle(self, *args, **options):
        self.stdout.write('Seeding EventFlow sample data...')

        # 1. Users
        admin_user, created = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@eventflow.local',
                'first_name': 'Elena',
                'last_name': 'Vance',
                'role': User.ROLE_ADMIN,
                'is_staff': True,
                'is_superuser': True,
            },
        )
        if created:
            admin_user.set_password('admin123')
            admin_user.save()

        organizer1, created = User.objects.get_or_create(
            username='organizer',
            defaults={
                'email': 'organizer@eventflow.local',
                'first_name': 'Marcus',
                'last_name': 'Sterling',
                'role': User.ROLE_ORGANIZER,
                'organization_name': 'Apex Live Productions',
                'bio': 'Producing flagship technology conferences and creative festivals.',
            },
        )
        if created:
            organizer1.set_password('organizer123')
            organizer1.save()

        organizer2, created = User.objects.get_or_create(
            username='studio_nova',
            defaults={
                'email': 'nova@eventflow.local',
                'first_name': 'Clara',
                'last_name': 'Chen',
                'role': User.ROLE_ORGANIZER,
                'organization_name': 'Studio Nova Collective',
                'bio': 'Curating intimate design workshops and music showcases.',
            },
        )
        if created:
            organizer2.set_password('organizer123')
            organizer2.save()

        attendee1, created = User.objects.get_or_create(
            username='attendee',
            defaults={
                'email': 'alex@eventflow.local',
                'first_name': 'Alex',
                'last_name': 'Rivera',
                'role': User.ROLE_USER,
            },
        )
        if created:
            attendee1.set_password('attendee123')
            attendee1.save()

        attendee2, created = User.objects.get_or_create(
            username='jordan_lee',
            defaults={
                'email': 'jordan@eventflow.local',
                'first_name': 'Jordan',
                'last_name': 'Lee',
                'role': User.ROLE_USER,
            },
        )
        if created:
            attendee2.set_password('attendee123')
            attendee2.save()

        # 2. Categories
        categories_data = [
            ('Technology', 'bi-cpu', 'Conferences, AI summits, and developer meetups.'),
            ('Music & Concerts', 'bi-music-note-beamed', 'Live performances, festivals, and acoustic nights.'),
            ('Design & Art', 'bi-palette', 'UX/UI workshops, exhibitions, and creative talks.'),
            ('Business & Startups', 'bi-briefcase', 'Founder pitch nights, leadership, and networking.'),
            ('Health & Wellness', 'bi-heart-pulse', 'Mindfulness retreats, yoga, and fitness expos.'),
            ('Food & Drink', 'bi-cup-hot', 'Culinary tastings, pop-up dinners, and coffee labs.'),
            ('Sports & Outdoors', 'bi-trophy', 'Marathons, cycling tours, and adventure clinics.'),
            ('Education & Workshops', 'bi-mortarboard', 'Hands-on bootcamps and masterclasses.'),
        ]
        categories = {}
        for name, icon, desc in categories_data:
            cat, _ = Category.objects.get_or_create(
                name=name,
                defaults={'icon': icon, 'description': desc},
            )
            categories[name] = cat

        # 3. Events
        today = timezone.localdate()
        events_data = [
            {
                'title': 'Global AI & Cloud Summit 2027',
                'category': categories['Technology'],
                'organizer': organizer1,
                'description': (
                    'Join 2,000+ engineers, architects, and AI researchers for two days of keynotes, '
                    'live architecture deep-dives, and hands-on workshops covering production LLMs, '
                    'distributed systems, and cloud-native security.'
                ),
                'date': today + timedelta(days=18),
                'time': time(9, 0),
                'venue': 'Moscone West Convention Center',
                'city': 'San Francisco',
                'ticket_price': Decimal('149.00'),
                'total_tickets': 250,
                'available_tickets': 242,
                'is_featured': True,
            },
            {
                'title': 'Midnight Neon Symphony Live',
                'category': categories['Music & Concerts'],
                'organizer': organizer2,
                'description': (
                    'An immersive audio-visual orchestral experience blending electronic synthscapes '
                    'with a 40-piece live string ensemble under custom projection mapping.'
                ),
                'date': today + timedelta(days=12),
                'time': time(20, 0),
                'venue': 'The Paramount Theatre',
                'city': 'Seattle',
                'ticket_price': Decimal('75.00'),
                'total_tickets': 180,
                'available_tickets': 176,
                'is_featured': True,
            },
            {
                'title': 'Product Design Systems Masterclass',
                'category': categories['Design & Art'],
                'organizer': organizer2,
                'description': (
                    'A practical full-day workshop on building accessible, multi-brand design systems '
                    'using modern tokens, Figma variables, and component governance.'
                ),
                'date': today + timedelta(days=25),
                'time': time(10, 0),
                'venue': 'SoHo Creative Loft',
                'city': 'New York',
                'ticket_price': Decimal('89.00'),
                'total_tickets': 60,
                'available_tickets': 58,
                'is_featured': True,
            },
            {
                'title': 'Founders & Venture Pitch Night',
                'category': categories['Business & Startups'],
                'organizer': organizer1,
                'description': (
                    'Watch 10 seed-stage startups pitch live to top angel investors and VCs, '
                    'followed by curated networking over refreshments.'
                ),
                'date': today + timedelta(days=9),
                'time': time(18, 30),
                'venue': 'ATX Innovation Hub',
                'city': 'Austin',
                'ticket_price': Decimal('0.00'),
                'total_tickets': 120,
                'available_tickets': 115,
                'is_featured': False,
            },
            {
                'title': 'Sunrise Waterfront Yoga & Sound Bath',
                'category': categories['Health & Wellness'],
                'organizer': organizer2,
                'description': (
                    'Start your weekend with a guided vinyasa flow overlooking the bay, followed by '
                    'a restorative crystal bowl sound bath. Mats and herbal tea provided.'
                ),
                'date': today + timedelta(days=6),
                'time': time(7, 30),
                'venue': 'Crissy Field Pavilion',
                'city': 'San Francisco',
                'ticket_price': Decimal('25.00'),
                'total_tickets': 45,
                'available_tickets': 43,
                'is_featured': False,
            },
            {
                'title': 'Artisan Coffee & Pastry Tasting Lab',
                'category': categories['Food & Drink'],
                'organizer': organizer2,
                'description': (
                    'Explore single-origin pour-overs, espresso extraction science, and seasonal '
                    'French pastries guided by award-winning roasters.'
                ),
                'date': today + timedelta(days=15),
                'time': time(14, 0),
                'venue': 'Roastery Collective',
                'city': 'Portland',
                'ticket_price': Decimal('35.00'),
                'total_tickets': 30,
                'available_tickets': 0,  # Sold out sample event
                'is_featured': False,
            },
            {
                'title': 'Open Source Python & Django Hackathon',
                'category': categories['Education & Workshops'],
                'organizer': organizer1,
                'description': (
                    'Collaborate with fellow Python developers to build open-source web tools, '
                    'learn Django best practices, and win community prizes.'
                ),
                'date': today + timedelta(days=32),
                'time': time(9, 30),
                'venue': 'Civic Tech Campus',
                'city': 'Chicago',
                'ticket_price': Decimal('0.00'),
                'total_tickets': 100,
                'available_tickets': 96,
                'is_featured': False,
            },
            {
                'title': 'Coastal Half-Marathon & 10K Run',
                'category': categories['Sports & Outdoors'],
                'organizer': organizer1,
                'description': (
                    'Scenic coastal route with chip timing, hydration stations, finisher medals, '
                    'and a post-race festival village.'
                ),
                'date': today + timedelta(days=40),
                'time': time(6, 30),
                'venue': 'Ocean Beach Promenade',
                'city': 'San Diego',
                'ticket_price': Decimal('55.00'),
                'total_tickets': 500,
                'available_tickets': 498,
                'is_featured': False,
            },
        ]

        created_events = []
        cat_img_dir = Path(settings.BASE_DIR) / 'static' / 'images' / 'categories'
        for data in events_data:
            ev, _ = Event.objects.get_or_create(
                title=data['title'],
                defaults=data,
            )
            if not ev.image:
                src_img = cat_img_dir / f'{ev.category.slug}.jpg'
                if src_img.exists():
                    with src_img.open('rb') as f:
                        ev.image.save(f'{ev.slug}.jpg', File(f), save=True)
            created_events.append(ev)

        # 4. Sample Bookings (only if none exist yet)
        if Booking.objects.count() == 0:
            sample_bookings = [
                (attendee1, created_events[0], 2, Booking.STATUS_CONFIRMED),
                (attendee1, created_events[1], 2, Booking.STATUS_CONFIRMED),
                (attendee1, created_events[3], 1, Booking.STATUS_CONFIRMED),
                (attendee2, created_events[0], 3, Booking.STATUS_CONFIRMED),
                (attendee2, created_events[2], 2, Booking.STATUS_CONFIRMED),
                (attendee2, created_events[4], 2, Booking.STATUS_CONFIRMED),
                (attendee1, created_events[7], 2, Booking.STATUS_CANCELLED),
            ]
            for usr, ev, qty, st in sample_bookings:
                Booking.objects.create(
                    user=usr,
                    event=ev,
                    quantity=qty,
                    total_price=ev.ticket_price * qty,
                    status=st,
                    attendee_name=usr.get_display_name(),
                    attendee_email=usr.email,
                    cancelled_at=timezone.now() if st == Booking.STATUS_CANCELLED else None,
                )

        self.stdout.write(self.style.SUCCESS('Sample data seeded successfully!'))
        self.stdout.write('Demo accounts:')
        self.stdout.write('  Admin:     admin / admin123')
        self.stdout.write('  Organizer: organizer / organizer123')
        self.stdout.write('  Attendee:  attendee / attendee123')
