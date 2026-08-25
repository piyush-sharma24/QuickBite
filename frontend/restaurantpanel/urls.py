from django.urls import path
from . import views

urlpatterns = [

    path("login/", views.login_page, name="restaurant_login"),
    path("register/", views.register_page, name="restaurant_register"),
    path("logout/", views.logout_page, name="restaurant_logout"),


    path("", views.dashboard, name="restaurant_dashboard"),
    path("dashboard/status/",views.toggle_restaurant_status,name="toggle_restaurant_status",),
    path("upload-image/", views.upload_image_proxy, name="restaurant_upload_image"),
    path("analytics/", views.restaurant_analytics, name="restaurant_analytics"),

    path("profile/", views.profile, name="restaurant_profile"),
    path("settings/", views.restaurant_settings, name="restaurant_settings"),

    path("menu/", views.menu, name="restaurant_menu"),
    path("menu/add/", views.add_menu, name="restaurant_add_menu"),
    path("menu/edit/<str:menu_id>/", views.edit_menu, name="restaurant_edit_menu"),
    path("menu/delete/<str:menu_id>/",views.delete_menu,name="restaurant_delete_menu"),

    path("orders/", views.orders, name="restaurant_orders"),
    path("orders/<str:order_id>/", views.order_details, name="restaurant_order_details"),

    path("reviews/", views.reviews, name="restaurant_reviews"),
    path("offers/", views.offers, name="restaurant_offers"),
    path("offers/toggle/<str:offer_id>/", views.toggle_offer, name="restaurant_toggle_offer"),
    path("offers/delete/<str:offer_id>/", views.delete_offer, name="restaurant_delete_offer"),
]