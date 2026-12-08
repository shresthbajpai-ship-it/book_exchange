from django.contrib import messages
from django.contrib.auth import get_user_model, login, logout
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.db.models import Count, Q
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import (
    BookListingForm,
    BookRequestForm,
    ProfileUpdateForm,
    UserLoginForm,
    UserRegisterForm,
    UserUpdateForm,
)
from .models import BookListing, BookRequest, Profile

User = get_user_model()


def home(request):
    """Homepage with dynamic statistics, featured books, and recent additions."""
    stats = BookListing.objects.aggregate(
        total_books=Count('id'),
        available_count=Count('id', filter=Q(availability_status=BookListing.AVAILABILITY_AVAILABLE)),
        reserved_count=Count('id', filter=Q(availability_status=BookListing.AVAILABILITY_RESERVED)),
        borrowed_count=Count('id', filter=Q(availability_status=BookListing.AVAILABILITY_BORROWED)),
    )
    stats['members_count'] = User.objects.filter(is_active=True).count()
    stats['exchanges_count'] = BookRequest.objects.filter(
        status=BookRequest.STATUS_APPROVED
    ).count()

    featured_books = list(
        BookListing.objects.select_related('owner', 'owner__profile')
        .filter(is_featured=True)
        .order_by('-created_at')[:4]
    )
    if len(featured_books) < 4:
        existing_ids = [book.id for book in featured_books]
        fallback = list(
            BookListing.objects.select_related('owner', 'owner__profile')
            .filter(availability_status=BookListing.AVAILABILITY_AVAILABLE)
            .exclude(id__in=existing_ids)
            .order_by('-created_at')[: 4 - len(featured_books)]
        )
        featured_books.extend(fallback)

    recent_books = (
        BookListing.objects.select_related('owner', 'owner__profile')
        .order_by('-created_at')[:6]
    )

    category_stats = (
        BookListing.objects.values('category')
        .annotate(total=Count('id'))
        .order_by('-total', 'category')[:6]
    )

    return render(
        request,
        'books/home.html',
        {
            'stats': stats,
            'featured_books': featured_books,
            'recent_books': recent_books,
            'category_stats': category_stats,
        },
    )


def catalog(request):
    """Searchable, filterable, paginated book catalog."""
    queryset = BookListing.objects.select_related('owner', 'owner__profile')

    query = request.GET.get('q', '').strip()
    category = request.GET.get('category', '').strip()
    availability = request.GET.get('availability', '').strip()
    exchange_type = request.GET.get('exchange_type', '').strip()
    sort_by = request.GET.get('sort', 'newest').strip()

    if query:
        queryset = queryset.filter(
            Q(title__icontains=query)
            | Q(author__icontains=query)
            | Q(isbn__icontains=query)
            | Q(category__icontains=query)
            | Q(description__icontains=query)
        )

    if category:
        queryset = queryset.filter(category=category)

    if availability:
        queryset = queryset.filter(availability_status=availability)

    if exchange_type:
        queryset = queryset.filter(exchange_type=exchange_type)

    sort_map = {
        'newest': '-created_at',
        'oldest': 'created_at',
        'title': 'title',
        'author': 'author',
    }
    queryset = queryset.order_by(sort_map.get(sort_by, '-created_at'))

    paginator = Paginator(queryset, 9)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    query_params = request.GET.copy()
    query_params.pop('page', None)

    return render(
        request,
        'books/catalog.html',
        {
            'page_obj': page_obj,
            'total_results': paginator.count,
            'query': query,
            'selected_category': category,
            'selected_availability': availability,
            'selected_exchange_type': exchange_type,
            'selected_sort': sort_by,
            'categories': BookListing.CATEGORY_CHOICES,
            'availabilities': BookListing.AVAILABILITY_CHOICES,
            'exchange_types': BookListing.EXCHANGE_CHOICES,
            'querystring': query_params.urlencode(),
        },
    )


def book_detail(request, pk):
    """Displays full book details and handles exchange request submission."""
    book = get_object_or_404(
        BookListing.objects.select_related('owner', 'owner__profile'),
        pk=pk,
    )
    owner_profile, _ = Profile.objects.get_or_create(user=book.owner)

    is_owner = request.user.is_authenticated and request.user == book.owner
    existing_pending = None
    has_approved_request = False
    request_form = None

    if request.user.is_authenticated and not is_owner:
        existing_pending = BookRequest.objects.filter(
            book=book,
            requester=request.user,
            status=BookRequest.STATUS_PENDING,
        ).first()
        has_approved_request = BookRequest.objects.filter(
            book=book,
            requester=request.user,
            status=BookRequest.STATUS_APPROVED,
        ).exists()

        if request.method == 'POST':
            if existing_pending:
                messages.warning(
                    request,
                    'You already have a pending request for this book.',
                )
                return redirect('books:book_detail', pk=book.pk)

            request_form = BookRequestForm(request.POST)
            if request_form.is_valid():
                book_req = request_form.save(commit=False)
                book_req.book = book
                book_req.requester = request.user
                try:
                    book_req.full_clean()
                    book_req.save()
                    messages.success(
                        request,
                        f'Your {book_req.request_type.lower()} request has been sent to {book.owner.username}.',
                    )
                    return redirect('books:book_detail', pk=book.pk)
                except IntegrityError:
                    messages.warning(
                        request,
                        'You already have a pending request for this book.',
                    )
                    return redirect('books:book_detail', pk=book.pk)
        else:
            request_form = BookRequestForm()

    incoming_requests = []
    if is_owner:
        incoming_requests = book.requests.select_related('requester', 'requester__profile')

    related_books = (
        BookListing.objects.select_related('owner')
        .filter(category=book.category)
        .exclude(pk=book.pk)
        .order_by('-created_at')[:3]
    )

    return render(
        request,
        'books/book_detail.html',
        {
            'book': book,
            'owner_profile': owner_profile,
            'is_owner': is_owner,
            'existing_pending': existing_pending,
            'has_approved_request': has_approved_request,
            'request_form': request_form,
            'incoming_requests': incoming_requests,
            'related_books': related_books,
        },
    )


@login_required
def book_create(request):
    """Creates a new BookListing owned by the current user."""
    if request.method == 'POST':
        form = BookListingForm(request.POST, request.FILES)
        if form.is_valid():
            book = form.save(commit=False)
            book.owner = request.user
            book.save()
            messages.success(request, f'"{book.title}" has been added to the library hub.')
            return redirect('books:book_detail', pk=book.pk)
    else:
        form = BookListingForm()

    return render(
        request,
        'books/book_form.html',
        {
            'form': form,
            'page_title': 'List a New Book',
            'submit_label': 'Publish Listing',
            'is_edit': False,
        },
    )


@login_required
def book_edit(request, pk):
    """Updates an existing BookListing owned by the current user."""
    book = get_object_or_404(BookListing, pk=pk)
    if book.owner != request.user:
        return HttpResponseForbidden('You do not have permission to edit this book listing.')

    if request.method == 'POST':
        form = BookListingForm(request.POST, request.FILES, instance=book)
        if form.is_valid():
            form.save()
            messages.success(request, f'Updated listing "{book.title}".')
            return redirect('books:book_detail', pk=book.pk)
    else:
        form = BookListingForm(instance=book)

    return render(
        request,
        'books/book_form.html',
        {
            'form': form,
            'book': book,
            'page_title': f'Edit "{book.title}"',
            'submit_label': 'Save Changes',
            'is_edit': True,
        },
    )


@login_required
def book_delete(request, pk):
    """Confirms and deletes a BookListing owned by the current user."""
    book = get_object_or_404(BookListing, pk=pk)
    if book.owner != request.user:
        return HttpResponseForbidden('You do not have permission to delete this book listing.')

    if request.method == 'POST':
        title = book.title
        book.delete()
        messages.success(request, f'Listing "{title}" has been removed.')
        return redirect('books:dashboard')

    return render(request, 'books/book_confirm_delete.html', {'book': book})


@login_required
@require_POST
def book_update_status(request, pk):
    """Allows the owner to quickly update availability_status from dashboard or detail."""
    book = get_object_or_404(BookListing, pk=pk)
    if book.owner != request.user:
        return HttpResponseForbidden('You do not have permission to update this listing.')

    new_status = request.POST.get('availability_status', '')
    valid_statuses = {choice[0] for choice in BookListing.AVAILABILITY_CHOICES}
    if new_status in valid_statuses:
        book.availability_status = new_status
        book.save(update_fields=['availability_status', 'updated_at'])
        messages.success(request, f'"{book.title}" status updated to {new_status}.')
    else:
        messages.error(request, 'Invalid availability status selected.')

    next_url = request.POST.get('next')
    if next_url and next_url.startswith('/'):
        return redirect(next_url)
    return redirect('books:dashboard')


@login_required
@require_POST
def request_respond(request, pk):
    """Allows book owner to approve or reject a pending BookRequest."""
    book_request = get_object_or_404(
        BookRequest.objects.select_related('book', 'requester'),
        pk=pk,
    )
    if book_request.book.owner != request.user:
        return HttpResponseForbidden('Only the book owner can respond to this request.')

    if book_request.status != BookRequest.STATUS_PENDING:
        messages.info(request, 'This request has already been processed.')
        return redirect('books:dashboard')

    action = request.POST.get('action', '').lower()
    with transaction.atomic():
        if action == 'approve':
            book_request.status = BookRequest.STATUS_APPROVED
            book_request.save(update_fields=['status', 'updated_at'])

            book = book_request.book
            if book_request.request_type == BookRequest.TYPE_BORROW:
                active_approved = BookRequest.objects.filter(
                    book=book,
                    status=BookRequest.STATUS_APPROVED,
                    request_type__in=[BookRequest.TYPE_BORROW, BookRequest.TYPE_SWAP],
                ).count()
                if active_approved >= book.copies_count:
                    book.availability_status = BookListing.AVAILABILITY_BORROWED
                    book.save(update_fields=['availability_status', 'updated_at'])
            elif book_request.request_type == BookRequest.TYPE_SWAP:
                book.availability_status = BookListing.AVAILABILITY_RESERVED
                book.save(update_fields=['availability_status', 'updated_at'])

            messages.success(
                request,
                f'Approved {book_request.requester.username}\'s {book_request.request_type.lower()} request for "{book.title}".',
            )
        elif action == 'reject':
            book_request.status = BookRequest.STATUS_REJECTED
            book_request.save(update_fields=['status', 'updated_at'])
            messages.info(
                request,
                f'Declined {book_request.requester.username}\'s request for "{book_request.book.title}".',
            )
        else:
            messages.error(request, 'Unknown request action.')

    next_url = request.POST.get('next')
    if next_url and next_url.startswith('/'):
        return redirect(next_url)
    return redirect('books:dashboard')


@login_required
@require_POST
def request_cancel(request, pk):
    """Allows a requester to withdraw their own pending BookRequest."""
    book_request = get_object_or_404(BookRequest.objects.select_related('book'), pk=pk)
    if book_request.requester != request.user:
        return HttpResponseForbidden('You cannot cancel someone else\'s request.')

    if book_request.status != BookRequest.STATUS_PENDING:
        messages.warning(request, 'Only pending requests can be withdrawn.')
    else:
        title = book_request.book.title
        book_request.delete()
        messages.info(request, f'Withdrew your pending request for "{title}".')

    return redirect('books:dashboard')


@login_required
def dashboard(request):
    """User dashboard showing owned books, incoming requests, and sent requests."""
    my_books = (
        BookListing.objects.filter(owner=request.user)
        .annotate(
            pending_count=Count(
                'requests',
                filter=Q(requests__status=BookRequest.STATUS_PENDING),
            )
        )
        .order_by('-created_at')
    )

    incoming_requests = (
        BookRequest.objects.select_related('book', 'requester', 'requester__profile')
        .filter(book__owner=request.user)
        .order_by('-created_at')
    )

    sent_requests = (
        BookRequest.objects.select_related('book', 'book__owner', 'book__owner__profile')
        .filter(requester=request.user)
        .order_by('-created_at')
    )

    summary = {
        'listed_total': my_books.count(),
        'available_total': my_books.filter(
            availability_status=BookListing.AVAILABILITY_AVAILABLE
        ).count(),
        'incoming_pending': incoming_requests.filter(
            status=BookRequest.STATUS_PENDING
        ).count(),
        'sent_approved': sent_requests.filter(
            status=BookRequest.STATUS_APPROVED
        ).count(),
    }

    return render(
        request,
        'books/dashboard.html',
        {
            'my_books': my_books,
            'incoming_requests': incoming_requests,
            'sent_requests': sent_requests,
            'summary': summary,
        },
    )


def register_view(request):
    """Registers a new user account and automatically creates their Profile."""
    if request.user.is_authenticated:
        return redirect('books:dashboard')

    if request.method == 'POST':
        form = UserRegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            Profile.objects.get_or_create(user=user)
            login(request, user)
            messages.success(
                request,
                f'Welcome to the Community Library Hub, {user.first_name or user.username}!',
            )
            return redirect('books:dashboard')
    else:
        form = UserRegisterForm()

    return render(request, 'books/register.html', {'form': form})


def login_view(request):
    """Logs in an existing community member."""
    if request.user.is_authenticated:
        return redirect('books:dashboard')

    if request.method == 'POST':
        form = UserLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f'Welcome back, {user.first_name or user.username}!')
            next_url = request.POST.get('next') or request.GET.get('next')
            if next_url and next_url.startswith('/'):
                return redirect(next_url)
            return redirect('books:dashboard')
    else:
        form = UserLoginForm(request)

    return render(request, 'books/login.html', {'form': form})


@require_POST
def logout_view(request):
    """Logs out the current user via POST."""
    logout(request)
    messages.info(request, 'You have been signed out.')
    return redirect('books:home')


@login_required
def profile_view(request):
    """Allows the authenticated user to view and edit their Profile."""
    profile, _ = Profile.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        user_form = UserUpdateForm(request.POST, instance=request.user)
        profile_form = ProfileUpdateForm(
            request.POST,
            request.FILES,
            instance=profile,
        )
        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            messages.success(request, 'Your profile has been updated.')
            return redirect('books:profile')
    else:
        user_form = UserUpdateForm(instance=request.user)
        profile_form = ProfileUpdateForm(instance=profile)

    my_books = BookListing.objects.filter(owner=request.user).order_by('-created_at')
    return render(
        request,
        'books/profile.html',
        {
            'user_form': user_form,
            'profile_form': profile_form,
            'profile': profile,
            'my_books': my_books,
        },
    )


def public_profile_view(request, username):
    """Displays a community member's public profile and book listings."""
    member = get_object_or_404(User, username=username, is_active=True)
    profile, _ = Profile.objects.get_or_create(user=member)
    listings = BookListing.objects.filter(owner=member).order_by('-created_at')

    return render(
        request,
        'books/public_profile.html',
        {
            'member': member,
            'profile': profile,
            'listings': listings,
        },
    )
