from io import BytesIO
import textwrap

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from PIL import Image, ImageDraw, ImageFont

from books.models import BookListing, BookRequest, Profile

User = get_user_model()


def generate_cover_image(title: str, author: str, category: str, accent_rgb: tuple[int, int, int]) -> ContentFile:
    """Generates a clean academic book cover PNG in memory using Pillow."""
    width, height = 480, 320
    img = Image.new('RGB', (width, height), color=accent_rgb)
    draw = ImageDraw.Draw(img)

    # Subtle decorative panels
    draw.rectangle([0, 0, 26, height], fill=(20, 83, 45))
    draw.rectangle([26, 0, width, 48], fill=(22, 101, 52))
    draw.rectangle([42, height - 52, width - 30, height - 28], fill=(220, 252, 231))

    font_default = ImageFont.load_default()
    draw.text((44, 18), category.upper(), fill=(220, 252, 231), font=font_default)

    wrapped = textwrap.wrap(title, width=28)[:4]
    y = 85
    for line in wrapped:
        draw.text((44, y), line, fill=(255, 255, 255), font=font_default)
        y += 24

    draw.text((44, height - 44), f'Author: {author}', fill=(22, 101, 52), font=font_default)

    buffer = BytesIO()
    img.save(buffer, format='PNG')
    safe_name = ''.join(ch if ch.isalnum() else '_' for ch in title.lower())[:30]
    return ContentFile(buffer.getvalue(), name=f'{safe_name}.png')


class Command(BaseCommand):
    help = 'Seeds sample academic members, profiles, book listings, and book requests.'

    def handle(self, *args, **options):
        users_spec = [
            {
                'username': 'ananya_cs',
                'first_name': 'Ananya',
                'last_name': 'Sharma',
                'email': 'ananya@university.edu',
                'bio': 'M.Sc. Computer Science student specializing in algorithms and distributed systems.',
                'contact_info': 'CS Department Lab 302 / ananya@university.edu',
            },
            {
                'username': 'rohan_math',
                'first_name': 'Rohan',
                'last_name': 'Verma',
                'email': 'rohan@university.edu',
                'bio': 'Postgraduate Mathematics scholar sharing linear algebra and probability references.',
                'contact_info': 'Math Block Room 114 / rohan@university.edu',
            },
            {
                'username': 'meera_eng',
                'first_name': 'Meera',
                'last_name': 'Nair',
                'email': 'meera@university.edu',
                'bio': 'Electrical Engineering graduate teaching assistant open to textbook swaps.',
                'contact_info': 'ECE Building Desk 9 / meera@university.edu',
            },
        ]

        members = {}
        for spec in users_spec:
            user, created = User.objects.get_or_create(
                username=spec['username'],
                defaults={
                    'first_name': spec['first_name'],
                    'last_name': spec['last_name'],
                    'email': spec['email'],
                },
            )
            if created:
                user.set_password('LibraryPass123!')
                user.save()
            profile, _ = Profile.objects.get_or_create(user=user)
            profile.bio = spec['bio']
            profile.contact_info = spec['contact_info']
            profile.save()
            members[spec['username']] = user

        books_spec = [
            {
                'title': 'Introduction to Algorithms',
                'author': 'Thomas H. Cormen',
                'isbn': '978-0-262-04630-5',
                'edition': '4th Edition',
                'category': 'Computer Science',
                'description': 'Clean hardcover copy with minimal pencil annotations. Ideal for DAA and graduate algorithms courses.',
                'copies_count': 2,
                'availability_status': BookListing.AVAILABILITY_AVAILABLE,
                'exchange_type': BookListing.EXCHANGE_BOTH,
                'owner': members['ananya_cs'],
                'is_featured': True,
                'color': (21, 128, 61),
            },
            {
                'title': 'Linear Algebra Done Right',
                'author': 'Sheldon Axler',
                'isbn': '978-3-319-11079-0',
                'edition': '3rd Edition',
                'category': 'Mathematics',
                'description': 'Excellent condition paperback. Available for semester lending or swap with topology texts.',
                'copies_count': 1,
                'availability_status': BookListing.AVAILABILITY_AVAILABLE,
                'exchange_type': BookListing.EXCHANGE_SWAP,
                'owner': members['rohan_math'],
                'is_featured': True,
                'color': (22, 101, 52),
            },
            {
                'title': 'Designing Data-Intensive Applications',
                'author': 'Martin Kleppmann',
                'isbn': '978-1-449-37332-0',
                'edition': '1st Edition',
                'category': 'Computer Science',
                'description': 'Essential reference for distributed databases, consensus, and stream processing.',
                'copies_count': 1,
                'availability_status': BookListing.AVAILABILITY_RESERVED,
                'exchange_type': BookListing.EXCHANGE_LENDING,
                'owner': members['ananya_cs'],
                'is_featured': True,
                'color': (15, 118, 110),
            },
            {
                'title': 'Signals and Systems',
                'author': 'Alan V. Oppenheim',
                'isbn': '978-0-138-14757-0',
                'edition': '2nd Edition',
                'category': 'Engineering',
                'description': 'Classic textbook covering continuous and discrete-time signal analysis.',
                'copies_count': 1,
                'availability_status': BookListing.AVAILABILITY_AVAILABLE,
                'exchange_type': BookListing.EXCHANGE_BOTH,
                'owner': members['meera_eng'],
                'is_featured': True,
                'color': (4, 120, 87),
            },
            {
                'title': 'Probability and Statistics for Engineering',
                'author': 'Jay L. Devore',
                'isbn': '978-1-305-25180-9',
                'edition': '9th Edition',
                'category': 'Mathematics',
                'description': 'Well-maintained reference used for hypothesis testing and stochastic modeling.',
                'copies_count': 1,
                'availability_status': BookListing.AVAILABILITY_BORROWED,
                'exchange_type': BookListing.EXCHANGE_LENDING,
                'owner': members['rohan_math'],
                'is_featured': False,
                'color': (21, 128, 61),
            },
            {
                'title': 'Principles of Microeconomics',
                'author': 'N. Gregory Mankiw',
                'isbn': '978-0-357-03832-1',
                'edition': '9th Edition',
                'category': 'Economics & Business',
                'description': 'Like-new copy available for short-term borrowing or swap for quantitative finance books.',
                'copies_count': 1,
                'availability_status': BookListing.AVAILABILITY_AVAILABLE,
                'exchange_type': BookListing.EXCHANGE_BOTH,
                'owner': members['meera_eng'],
                'is_featured': False,
                'color': (5, 150, 105),
            },
            {
                'title': 'Operating System Concepts',
                'author': 'Abraham Silberschatz',
                'isbn': '978-1-119-80036-1',
                'edition': '10th Edition',
                'category': 'Computer Science',
                'description': 'Comprehensive textbook on process scheduling, memory management, and file systems.',
                'copies_count': 2,
                'availability_status': BookListing.AVAILABILITY_AVAILABLE,
                'exchange_type': BookListing.EXCHANGE_LENDING,
                'owner': members['ananya_cs'],
                'is_featured': False,
                'color': (22, 101, 52),
            },
            {
                'title': 'Molecular Biology of the Cell',
                'author': 'Bruce Alberts',
                'isbn': '978-0-815-34432-2',
                'edition': '6th Edition',
                'category': 'Biology & Medicine',
                'description': 'Detailed graduate-level cell biology reference with intact diagrams and index.',
                'copies_count': 1,
                'availability_status': BookListing.AVAILABILITY_AVAILABLE,
                'exchange_type': BookListing.EXCHANGE_SWAP,
                'owner': members['meera_eng'],
                'is_featured': False,
                'color': (20, 83, 45),
            },
        ]

        created_books = {}
        for spec in books_spec:
            book, created = BookListing.objects.get_or_create(
                title=spec['title'],
                owner=spec['owner'],
                defaults={
                    'author': spec['author'],
                    'isbn': spec['isbn'],
                    'edition': spec['edition'],
                    'category': spec['category'],
                    'description': spec['description'],
                    'copies_count': spec['copies_count'],
                    'availability_status': spec['availability_status'],
                    'exchange_type': spec['exchange_type'],
                    'is_featured': spec['is_featured'],
                },
            )
            if created or not book.cover_image:
                cover = generate_cover_image(
                    spec['title'],
                    spec['author'],
                    spec['category'],
                    spec['color'],
                )
                book.cover_image.save(cover.name, cover, save=True)
            created_books[spec['title']] = book

        # Seed sample BookRequests (idempotent)
        sample_requests = [
            {
                'book': created_books['Introduction to Algorithms'],
                'requester': members['rohan_math'],
                'request_type': BookRequest.TYPE_BORROW,
                'message': 'Hi Ananya, could I borrow CLRS for 3 weeks for my algorithms seminar?',
                'status': BookRequest.STATUS_PENDING,
            },
            {
                'book': created_books['Designing Data-Intensive Applications'],
                'requester': members['meera_eng'],
                'request_type': BookRequest.TYPE_SWAP,
                'message': 'Interested in swapping for Signals and Systems during this midterm break!',
                'status': BookRequest.STATUS_APPROVED,
            },
            {
                'book': created_books['Linear Algebra Done Right'],
                'requester': members['ananya_cs'],
                'request_type': BookRequest.TYPE_INQUIRY,
                'message': 'Does this edition include the end-of-chapter proof hints?',
                'status': BookRequest.STATUS_PENDING,
            },
        ]

        for req_spec in sample_requests:
            if not BookRequest.objects.filter(
                book=req_spec['book'],
                requester=req_spec['requester'],
            ).exists():
                BookRequest.objects.create(**req_spec)

        self.stdout.write(self.style.SUCCESS('Successfully seeded Community Library & Book Exchange Hub data.'))
