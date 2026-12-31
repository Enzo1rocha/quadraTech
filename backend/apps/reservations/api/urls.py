from django.urls import path

from apps.reservations.api.views import (
    ReservationListCreateView,
    ReservationCalendarView,
    CancelReservationView,
    BulkReservationCreateView,
    CancelSeriesView,
)

urlpatterns = [
    path('', ReservationListCreateView.as_view(), name='reservation-list-create'),
    path('bulk/', BulkReservationCreateView.as_view(), name='reservation-bulk'),
    path('calendar/', ReservationCalendarView.as_view()),
    path('cancel-series/', CancelSeriesView.as_view(), name='reservation-cancel-series'),
    path('<uuid:pk>/cancel/', CancelReservationView.as_view()),
]
