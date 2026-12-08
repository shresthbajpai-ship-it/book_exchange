import shutil
import tempfile

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase, override_settings
from django.urls import reverse

from books.models import BookListing, BookRequest, Profile

User = get_user_model()
TEMP_MEDIA_ROOT = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=TEMP_MEDIA_ROOT)
class BookExchangeAppTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEMP_MEDIA_ROOT, ignore_errors=True)

    def setUp(self):
        self.owner = User.objects.create_user(
            username='owner_user',
            email='owner@uni.edu',
            password='StrongPassword123!',
            first_name='Alice',
            last_name='Owner',
        )
        self.requester = User.objects.create_user(
            username='requester_user',
            email='requester@uni.edu',
            password='StrongPassword123!',
            first_name='Bob',
            last_name='Reader',
        )
        self.book = BookListing.objects.create(
            title='Clean Code',
            author='Robert C. Martin',
            isbn='978-0-13-235088-4',
            edition='1st Edition',
            category='Computer Science',
            description='Handbook of agile software craftsmanship.',
            copies_count=1,
            availability_status=BookListing.AVAILABILITY_AVAILABLE,
            exchange_type=BookListing.EXCHANGE_BOTH,
            owner=self.owner,
            is_featured=True,
        )

    def test_profile_created_automatically_on_user_registration(self):
        self.assertTrue(Profile.objects.filter(user=self.owner).exists())
        self.assertTrue(Profile.objects.filter(user=self.requester).exists())

    def test_isbn_validation_rejects_invalid_and_accepts_valid(self):
        invalid = BookListing(
            title='Invalid ISBN Book',
            author='Tester',
            isbn='12345',
            category='Computer Science',
            description='Test',
            owner=self.owner,
        )
        with self.assertRaises(ValidationError):
            invalid.full_clean()

        valid = BookListing(
            title='Valid ISBN-10 Book',
            author='Tester',
            isbn='0-306-40615-2',
            category='Computer Science',
            description='Test',
            owner=self.owner,
        )
        valid.full_clean()

    def test_cannot_request_own_book_or_duplicate_pending(self):
        own_req = BookRequest(
            book=self.book,
            requester=self.owner,
            request_type=BookRequest.TYPE_BORROW,
            message='Requesting own book',
        )
        with self.assertRaises(ValidationError):
            own_req.full_clean()

        BookRequest.objects.create(
            book=self.book,
            requester=self.requester,
            request_type=BookRequest.TYPE_BORROW,
            message='First pending request',
        )
        dup_req = BookRequest(
            book=self.book,
            requester=self.requester,
            request_type=BookRequest.TYPE_SWAP,
            message='Duplicate pending request',
        )
        with self.assertRaises(ValidationError):
            dup_req.full_clean()

    def test_homepage_displays_stats_featured_and_recent_books(self):
        BookListing.objects.create(
            title='Reserved Guide',
            author='Author R',
            category='Mathematics',
            description='Reserved copy',
            availability_status=BookListing.AVAILABILITY_RESERVED,
            owner=self.owner,
        )
        BookListing.objects.create(
            title='Borrowed Guide',
            author='Author B',
            category='Engineering',
            description='Borrowed copy',
            availability_status=BookListing.AVAILABILITY_BORROWED,
            owner=self.owner,
        )
        response = self.client.get(reverse('books:home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Clean Code')
        self.assertEqual(response.context['stats']['available_count'], 1)
        self.assertEqual(response.context['stats']['reserved_count'], 1)
        self.assertEqual(response.context['stats']['borrowed_count'], 1)

    def test_catalog_search_and_filters(self):
        response = self.client.get(reverse('books:catalog'), {'q': '978-0-13-235088-4'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Clean Code')

        empty_res = self.client.get(reverse('books:catalog'), {'category': 'Mathematics'})
        self.assertEqual(empty_res.status_code, 200)
        self.assertNotContains(empty_res, 'Clean Code')

    def test_authenticated_user_crud_and_owner_permissions(self):
        self.client.login(username='owner_user', password='StrongPassword123!')
        create_resp = self.client.post(
            reverse('books:book_create'),
            {
                'title': 'Deep Learning',
                'author': 'Ian Goodfellow',
                'isbn': '978-0-262-03561-3',
                'edition': '1st',
                'category': 'Computer Science',
                'description': 'Foundational deep learning textbook.',
                'copies_count': 1,
                'availability_status': BookListing.AVAILABILITY_AVAILABLE,
                'exchange_type': BookListing.EXCHANGE_LENDING,
            },
        )
        self.assertEqual(create_resp.status_code, 302)
        created = BookListing.objects.get(title='Deep Learning')

        # Non-owner cannot edit or delete
        self.client.logout()
        self.client.login(username='requester_user', password='StrongPassword123!')
        edit_forbidden = self.client.get(reverse('books:book_edit', args=[created.pk]))
        self.assertEqual(edit_forbidden.status_code, 403)
        delete_forbidden = self.client.post(reverse('books:book_delete', args=[created.pk]))
        self.assertEqual(delete_forbidden.status_code, 403)

    def test_request_workflow_approve_updates_book_status(self):
        self.client.login(username='requester_user', password='StrongPassword123!')
        resp = self.client.post(
            reverse('books:book_detail', args=[self.book.pk]),
            {
                'request_type': BookRequest.TYPE_BORROW,
                'message': 'Need this for my software engineering module.',
            },
        )
        self.assertEqual(resp.status_code, 302)
        book_req = BookRequest.objects.get(book=self.book, requester=self.requester)
        self.assertEqual(book_req.status, BookRequest.STATUS_PENDING)

        # Owner approves request
        self.client.logout()
        self.client.login(username='owner_user', password='StrongPassword123!')
        approve_resp = self.client.post(
            reverse('books:request_respond', args=[book_req.pk]),
            {'action': 'approve'},
        )
        self.assertEqual(approve_resp.status_code, 302)

        book_req.refresh_from_db()
        self.book.refresh_from_db()
        self.assertEqual(book_req.status, BookRequest.STATUS_APPROVED)
        self.assertEqual(self.book.availability_status, BookListing.AVAILABILITY_BORROWED)

    def test_register_creates_user_and_profile_and_profile_edit(self):
        resp = self.client.post(
            reverse('books:register'),
            {
                'username': 'new_student',
                'first_name': 'Neha',
                'last_name': 'Kapoor',
                'email': 'neha@uni.edu',
                'password1': 'ComplexPass987!',
                'password2': 'ComplexPass987!',
            },
        )
        self.assertEqual(resp.status_code, 302)
        new_user = User.objects.get(username='new_student')
        self.assertTrue(Profile.objects.filter(user=new_user).exists())

        prof_resp = self.client.post(
            reverse('books:profile'),
            {
                'first_name': 'Neha',
                'last_name': 'Kapoor',
                'email': 'neha@uni.edu',
                'bio': 'Data Science graduate student',
                'contact_info': 'Library Room 101',
            },
        )
        self.assertEqual(prof_resp.status_code, 302)
        new_user.profile.refresh_from_db()
        self.assertEqual(new_user.profile.contact_info, 'Library Room 101')
