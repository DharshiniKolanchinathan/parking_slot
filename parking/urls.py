from django.urls import path
from . import views

urlpatterns = [
    path('', views.home_view, name='home'),
    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('logout/', views.logout_view, name='logout'),
    
    # Super Admin
    path('manage-areas/', views.manage_areas, name='manage_areas'),
    path('manage-admins/', views.manage_admins, name='manage_admins'),
    
    # Parking Admin
    path('slot-management/', views.slot_management, name='slot_management'),
    path('entry-exit/<int:booking_id>/', views.mark_entry_exit, name='mark_entry_exit'),
    path('reservations/', views.home_view, name='reservation_list'), # Reusing home for now
    
    # User
    path('areas/', views.area_list, name='area_list'),
    path('areas/<int:area_id>/slots/', views.slot_list, name='slot_list'),
    path('book/<int:slot_id>/', views.book_slot, name='book_slot'),
    path('cancel/<int:booking_id>/', views.cancel_booking, name='cancel_booking'),
    path('history/', views.home_view, name='booking_history'), # Reusing home for now
]
