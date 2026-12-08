from django.urls import path

from . import views

app_name = 'books'

urlpatterns = [
    path('', views.home, name='home'),
    path('books/', views.catalog, name='catalog'),
    path('books/new/', views.book_create, name='book_create'),
    path('books/<int:pk>/', views.book_detail, name='book_detail'),
    path('books/<int:pk>/edit/', views.book_edit, name='book_edit'),
    path('books/<int:pk>/delete/', views.book_delete, name='book_delete'),
    path('books/<int:pk>/status/', views.book_update_status, name='book_update_status'),
    path('requests/<int:pk>/respond/', views.request_respond, name='request_respond'),
    path('requests/<int:pk>/cancel/', views.request_cancel, name='request_cancel'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('accounts/register/', views.register_view, name='register'),
    path('accounts/login/', views.login_view, name='login'),
    path('accounts/logout/', views.logout_view, name='logout'),
    path('profile/', views.profile_view, name='profile'),
    path('members/<str:username>/', views.public_profile_view, name='public_profile'),
]
