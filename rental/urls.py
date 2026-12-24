from django.urls import path
from . import views

urlpatterns = [
    path("list/", views.rental_list, name="rental_list"),
    path("create/", views.rental_create, name="rental_create"),
    path("edit/<int:pk>/", views.rental_update, name="rental_update"),
    path('', views.rental_dashboard, name='rental_dashboard'),
# urls.py
    path('upload/', views.rental_bulk_upload, name='rental_bulk_upload'),
    path('upload/confirm/', views.rental_bulk_confirm, name='rental_bulk_confirm'), 
    path("api/rentals.json", views.rentals_json, name="rentals_json"),   
    # urls.py
    path('rentals/agent/quick-create/', views.agent_quick_create, name='agent_quick_create'),
    # urls.py
    path('agent/<int:agent_id>/mobile/', views.agent_mobile_lookup, name='agent_mobile_lookup'),
    path(
    'rental/<int:pk>/add-comment/',
    views.rental_add_comment,
    name='rental_add_comment'
),
]