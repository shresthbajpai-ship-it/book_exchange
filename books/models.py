import re

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class BookListing(models.Model):
    """Represents a book shared by a community member for lending or swapping."""

    CATEGORY_CHOICES = [
        ('Computer Science', 'Computer Science'),
        ('Mathematics', 'Mathematics'),
        ('Engineering', 'Engineering'),
        ('Physics & Chemistry', 'Physics & Chemistry'),
        ('Biology & Medicine', 'Biology & Medicine'),
        ('Economics & Business', 'Economics & Business'),
        ('Law & Social Sciences', 'Law & Social Sciences'),
        ('Literature & Humanities', 'Literature & Humanities'),
        ('General Academic', 'General Academic'),
    ]

    AVAILABILITY_AVAILABLE = 'Available'
    AVAILABILITY_RESERVED = 'Reserved'
    AVAILABILITY_BORROWED = 'Borrowed'
    AVAILABILITY_CHOICES = [
        (AVAILABILITY_AVAILABLE, 'Available'),
        (AVAILABILITY_RESERVED, 'Reserved'),
        (AVAILABILITY_BORROWED, 'Borrowed'),
    ]

    EXCHANGE_LENDING = 'Lending'
    EXCHANGE_SWAP = 'Swap'
    EXCHANGE_BOTH = 'Both'
    EXCHANGE_CHOICES = [
        (EXCHANGE_LENDING, 'Lending'),
        (EXCHANGE_SWAP, 'Swap'),
        (EXCHANGE_BOTH, 'Both'),
    ]

    title = models.CharField(max_length=200)
    author = models.CharField(max_length=150)
    isbn = models.CharField(
        max_length=20,
        blank=True,
        db_index=True,
        verbose_name='ISBN',
        help_text='10 or 13 digit ISBN (hyphens optional).',
    )
    edition = models.CharField(max_length=60, blank=True)
    category = models.CharField(
        max_length=60,
        choices=CATEGORY_CHOICES,
        default='Computer Science',
        db_index=True,
    )
    description = models.TextField()
    copies_count = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1), MaxValueValidator(100)],
    )
    availability_status = models.CharField(
        max_length=20,
        choices=AVAILABILITY_CHOICES,
        default=AVAILABILITY_AVAILABLE,
        db_index=True,
    )
    exchange_type = models.CharField(
        max_length=20,
        choices=EXCHANGE_CHOICES,
        default=EXCHANGE_BOTH,
    )
    cover_image = models.ImageField(
        upload_to='book_covers/',
        blank=True,
        null=True,
    )
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='book_listings',
    )
    is_featured = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.CheckConstraint(
                condition=models.Q(copies_count__gte=1),
                name='booklisting_copies_gte_1',
            ),
        ]

    def clean(self):
        super().clean()
        if self.isbn:
            normalized = re.sub(r'[-\s]', '', self.isbn)
            is_isbn10 = bool(re.fullmatch(r'\d{9}[\dXx]', normalized))
            is_isbn13 = bool(re.fullmatch(r'\d{13}', normalized))
            if not (is_isbn10 or is_isbn13):
                raise ValidationError(
                    {'isbn': 'Enter a valid 10-digit or 13-digit ISBN (e.g., 978-0-262-03384-8).'}
                )
        if self.copies_count is not None and self.copies_count < 1:
            raise ValidationError({'copies_count': 'Copies count must be at least 1.'})

    def pending_requests_count(self):
        return self.requests.filter(status=BookRequest.STATUS_PENDING).count()

    def __str__(self):
        return f'{self.title} by {self.author}'


class Profile(models.Model):
    """Extended profile automatically created for every registered user."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='profile',
    )
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    bio = models.TextField(max_length=500, blank=True)
    contact_info = models.CharField(
        max_length=200,
        blank=True,
        verbose_name='Contact Information',
        help_text='Campus room, email, or preferred handoff details.',
    )
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'{self.user.username} Profile'


class BookRequest(models.Model):
    """Tracks borrow, swap, or inquiry requests from a member to a book owner."""

    TYPE_BORROW = 'Borrow'
    TYPE_SWAP = 'Swap'
    TYPE_INQUIRY = 'Inquiry'
    REQUEST_TYPE_CHOICES = [
        (TYPE_BORROW, 'Borrow'),
        (TYPE_SWAP, 'Swap'),
        (TYPE_INQUIRY, 'Inquiry'),
    ]

    STATUS_PENDING = 'Pending'
    STATUS_APPROVED = 'Approved'
    STATUS_REJECTED = 'Rejected'
    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_APPROVED, 'Approved'),
        (STATUS_REJECTED, 'Rejected'),
    ]

    book = models.ForeignKey(
        BookListing,
        on_delete=models.CASCADE,
        related_name='requests',
    )
    requester = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='book_requests',
    )
    request_type = models.CharField(
        max_length=20,
        choices=REQUEST_TYPE_CHOICES,
        default=TYPE_BORROW,
    )
    message = models.TextField(max_length=1000)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_PENDING,
        db_index=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['book', 'requester'],
                condition=models.Q(status='Pending'),
                name='unique_pending_request_per_user_book',
            ),
        ]

    def clean(self):
        super().clean()
        if self.book_id and self.requester_id and self.book.owner_id == self.requester_id:
            raise ValidationError('You cannot submit a request for your own book listing.')
        if (
            self.book_id
            and self.requester_id
            and self.status == self.STATUS_PENDING
        ):
            existing = BookRequest.objects.filter(
                book_id=self.book_id,
                requester_id=self.requester_id,
                status=self.STATUS_PENDING,
            )
            if self.pk:
                existing = existing.exclude(pk=self.pk)
            if existing.exists():
                raise ValidationError('You already have a pending request for this book.')

    def __str__(self):
        return f'{self.request_type} request for "{self.book.title}" by {self.requester.username}'
