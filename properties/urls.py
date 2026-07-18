from django.urls import path
from . import views
from . import messaging_views
from . import booking_views

app_name = 'properties'

urlpatterns = [
    path('', views.list_properties, name='list'),
    path('add/', views.add_property, name='add'),
    path('<int:pk>/', views.property_detail, name='detail'),
    path('<int:room_id>/assign/', views.assign_room, name='assign_room'),
    path('<int:room_id>/assign/students/search/', views.student_search, name='student_search'),
    path('<int:property_id>/rooms/add/', views.add_room, name='add_room'),
    path('rooms/<int:room_id>/unassign/<int:student_id>/', views.unassign_room, name='unassign_room'),

    # Watchlist
    path('watchlist/', views.view_watchlist, name='watchlist'),
    path('<int:property_id>/watchlist/add/', views.add_to_watchlist, name='add_to_watchlist'),
    path('<int:property_id>/watchlist/remove/', views.remove_from_watchlist, name='remove_from_watchlist'),

    # Notifications
    path('notifications/', views.notifications_list, name='notifications'),
    path('notifications/<int:notification_id>/read/', views.mark_notification_read, name='mark_notification_read'),
    path('notifications/mark-all-read/', views.mark_all_notifications_read, name='mark_all_notifications_read'),
    path('notifications/badge/', views.notification_badge, name='notification_badge'),
    path('notifications/debug/', views.debug_notifications, name='debug_notifications'),

    # Messaging
    path('messages/inbox/', messaging_views.inbox, name='messages_inbox'),
    path('messages/conversation/<int:conversation_id>/', messaging_views.conversation_detail, name='conversation_detail'),
    path('messages/start/', messaging_views.start_conversation, name='start_conversation'),
    path('messages/send-ajax/', messaging_views.send_message_ajax, name='send_message_ajax'),
    path('messages/unread-count/', messaging_views.get_unread_count, name='get_unread_count'),

    # Booking Requests
    path('rooms/<int:room_id>/book/', booking_views.request_booking, name='request_booking'),
    path('my-bookings/', booking_views.my_booking_requests, name='my_booking_requests'),
    path('my-bookings/<int:booking_id>/cancel/', booking_views.cancel_booking_request, name='cancel_booking_request'),
    path('landlord/bookings/', booking_views.landlord_booking_requests, name='landlord_booking_requests'),
    path('landlord/bookings/<int:booking_id>/handle/', booking_views.handle_booking_request, name='handle_booking_request'),
]
