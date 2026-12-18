from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.templatetags.static import static
from django.utils import timezone
from django.utils.text import slugify


class Category(models.Model):
    """Event category with an icon and URL slug."""

    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=95, unique=True, blank=True)
    icon = models.CharField(
        max_length=50,
        default='bi-calendar-event',
        help_text='Bootstrap Icons class name (e.g., bi-music-note-beamed)',
    )
    description = models.TextField(blank=True)

    class Meta:
        verbose_name_plural = 'Categories'
        ordering = ['name']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return self.name


class Event(models.Model):
    """Core event entity managed by organizers and admins."""

    STATUS_PUBLISHED = 'published'
    STATUS_DRAFT = 'draft'
    STATUS_CANCELLED = 'cancelled'

    STATUS_CHOICES = [
        (STATUS_PUBLISHED, 'Published'),
        (STATUS_DRAFT, 'Draft'),
        (STATUS_CANCELLED, 'Cancelled'),
    ]

    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=230, unique=True, blank=True)
    description = models.TextField()
    image = models.ImageField(upload_to='events/', blank=True, null=True)
    date = models.DateField()
    time = models.TimeField()
    venue = models.CharField(max_length=200)
    city = models.CharField(max_length=100, default='San Francisco')
    ticket_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0.00,
        validators=[MinValueValidator(0)],
    )
    total_tickets = models.PositiveIntegerField(
        default=100,
        validators=[MinValueValidator(1)],
    )
    available_tickets = models.PositiveIntegerField(default=100)
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name='events',
    )
    organizer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='organized_events',
    )
    is_featured = models.BooleanField(default=False)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_PUBLISHED,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['date', 'time']

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.title) or 'event'
            slug = base_slug
            counter = 1
            while Event.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f'{base_slug}-{counter}'
                counter += 1
            self.slug = slug
        if self.pk is None and self.available_tickets is None:
            self.available_tickets = self.total_tickets
        super().save(*args, **kwargs)

    @property
    def is_sold_out(self) -> bool:
        return self.available_tickets <= 0

    @property
    def is_upcoming(self) -> bool:
        return self.date >= timezone.localdate()

    @property
    def tickets_sold(self) -> int:
        return max(0, self.total_tickets - self.available_tickets)

    @property
    def occupancy_percent(self) -> int:
        if self.total_tickets == 0:
            return 0
        return min(100, round((self.tickets_sold / self.total_tickets) * 100))

    @property
    def is_free(self) -> bool:
        return self.ticket_price == 0

    @property
    def get_cover_image_url(self) -> str:
        """Return uploaded ImageField URL or a relevant category-based default photograph."""
        if self.image:
            return self.image.url

        category_slug = self.category.slug if self.category_id else ''
        known_slugs = {
            'technology',
            'music-concerts',
            'design-art',
            'business-startups',
            'health-wellness',
            'food-drink',
            'education-workshops',
            'sports-outdoors',
            'weddings',
        }
        if category_slug in known_slugs:
            return static(f'images/categories/{category_slug}.jpg')

        text = f'{category_slug} {self.title}'.lower()
        keyword_map = [
            (('wedding', 'bridal', 'marriage'), 'weddings'),
            (('yoga', 'wellness', 'meditation', 'health', 'fitness'), 'health-wellness'),
            (('music', 'concert', 'symphony', 'festival', 'dj'), 'music-concerts'),
            (('tech', 'ai', 'cloud', 'software', 'coding', 'developer'), 'technology'),
            (('business', 'startup', 'founder', 'pitch', 'networking'), 'business-startups'),
            (('sport', 'marathon', 'run', 'race', 'outdoor'), 'sports-outdoors'),
            (('food', 'drink', 'coffee', 'culinary', 'pastry'), 'food-drink'),
            (('design', 'art', 'creative', 'exhibition'), 'design-art'),
            (('education', 'workshop', 'seminar', 'hackathon', 'class'), 'education-workshops'),
        ]
        for keywords, target in keyword_map:
            if any(kw in text for kw in keywords):
                return static(f'images/categories/{target}.jpg')

        return static('images/categories/technology.jpg')

    def __str__(self) -> str:
        return self.title
