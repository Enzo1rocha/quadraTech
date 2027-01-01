from django.urls import path

from .views import (
    VenueListCreateView,
    VenueDetailView,
    VenueTypeListCreateView,
    VenueTypeDetailView,
    VenueStatusListCreateView,
    VenueStatusDetailView,
)

urlpatterns = [
    path('venues/', VenueListCreateView.as_view(), name='venue-list-create'),
    path('venues/<uuid:pk>/', VenueDetailView.as_view(), name='venue-detail'),

    path('venue-types/', VenueTypeListCreateView.as_view(), name='venue-type-list-create'),
    path('venue-types/<uuid:pk>/', VenueTypeDetailView.as_view(), name='venue-type-detail'),

    path('venue-statuses/', VenueStatusListCreateView.as_view(), name='venue-status-list-create'),
    path('venue-statuses/<uuid:pk>/', VenueStatusDetailView.as_view(), name='venue-status-detail'),
]
