from django.urls import path

from apps.reservations.api.views import (
    ReservationListCreateView,
    ReservationCalendarView,
    CancelReservationView,
    BulkReservationCreateView,
    CancelSeriesView,
    MyCalendarIcsView, 
    CalendarTokenManageView,  
    PublicCalendarIcsView, 
    EarlyReturnConfirmView
)

urlpatterns = [
    path('', ReservationListCreateView.as_view(), name='reservation-list-create'),
    path('calendar/', ReservationCalendarView.as_view()),
    path('me/calendar.ics', MyCalendarIcsView.as_view(), name='reservation-my-ics'),
    path('me/calendar-token/', CalendarTokenManageView.as_view(), name='reservation-calendar-token'),
    path('calendar/<str:token>.ics', PublicCalendarIcsView.as_view(), name='reservation-public-ics'),
    path('bulk/', BulkReservationCreateView.as_view(), name='reservation-bulk'),
    path('cancel-series/', CancelSeriesView.as_view(), name='reservation-cancel-series'),
    path('<uuid:pk>/return/', EarlyReturnConfirmView.as_view(), name='reservation-return'),
    path('<uuid:pk>/cancel/', CancelReservationView.as_view()),
]
