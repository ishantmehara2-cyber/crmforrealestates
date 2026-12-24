from django.urls import path
from . import views

urlpatterns = [
    path("", views.portal_home, name="portal_home"),
    path("properties/", views.public_property_list, name="public_property_list"),
    path("properties/<slug:website_slug>/", views.public_property_detail, name="public_property_detail"),
    path("about/", views.about_page, name="about"),
    path("contact/", views.contact_page, name="contact"),
    path("services/", views.services_page, name="services"),
    path("privacy-policy/", views.privacy_policy, name="privacy_policy"),
]