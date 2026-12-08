from django.contrib import admin

from .models import BookListing, BookRequest, Profile


@admin.register(BookListing)
class BookListingAdmin(admin.ModelAdmin):
    list_display = (
        'title',
        'author',
        'isbn',
        'category',
        'availability_status',
        'exchange_type',
        'copies_count',
        'owner',
        'is_featured',
        'created_at',
    )
    list_filter = ('availability_status', 'exchange_type', 'category', 'is_featured')
    search_fields = ('title', 'author', 'isbn', 'description', 'owner__username')
    list_editable = ('availability_status', 'is_featured')


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'contact_info', 'updated_at')
    search_fields = ('user__username', 'user__email', 'bio', 'contact_info')


@admin.register(BookRequest)
class BookRequestAdmin(admin.ModelAdmin):
    list_display = ('book', 'requester', 'request_type', 'status', 'created_at')
    list_filter = ('status', 'request_type')
    search_fields = ('book__title', 'requester__username', 'message')
