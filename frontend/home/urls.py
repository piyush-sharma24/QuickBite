from django.urls import path
from . import views

urlpatterns = [
    # Core & Browsing
    path("", views.home, name="home"),
    path("restaurants/", views.all_restaurants, name="all_restaurants"),
    path("offers/", views.offers, name="offers"),
    path("restaurant/<str:restaurant_id>/", views.restaurant_menu, name="restaurant_menu"),
    path("search/", views.search, name="search"),
    path("categories/", views.categories, name="categories"),


    # Auth Management
    path("login/", views.login_page, name="login"),
    path("register/", views.register_page, name="register"),
    path("logout/", views.logout_page, name="logout"),
    path("forgot-password/", views.forgot_password, name="forgot_password"),

    # User Profile
    path("profile/", views.profile, name="profile"),
    path("profile/edit/", views.edit_profile, name="edit_profile"),

    # Cart Operations (Standard)
    path("cart/", views.cart, name="cart"),
    path("add-cart/", views.add_to_cart, name="add_cart"),
    path("cart/increase/<str:cart_id>/<int:quantity>/", views.increase_quantity, name="increase_quantity"),
    path("cart/decrease/<str:cart_id>/<int:quantity>/", views.decrease_quantity, name="decrease_quantity"),
    path("cart/remove/<str:cart_id>/", views.remove_cart_item, name="remove_cart_item"),

    # Cart Operations (AJAX)
    path("ajax/cart/increase/<str:cart_id>/", views.ajax_increase_quantity, name="ajax_increase"),
    path("ajax/cart/decrease/<str:cart_id>/", views.ajax_decrease_quantity, name="ajax_decrease"),
    path("ajax/cart/remove/<str:cart_id>/", views.ajax_remove_cart, name="ajax_remove"),
    path("ajax/apply-coupon/", views.ajax_apply_coupon, name="ajax_apply_coupon"),


    # Checkout & Orders
    path("checkout/", views.checkout, name="checkout"),
    path("place-order/", views.place_order, name="place_order"),
    path("orders/", views.orders, name="orders"),
    path("orders/<str:order_id>/", views.order_details, name="order_details"),
    path("orders/cancel/<str:order_id>/", views.cancel_order, name="cancel_order"),

    # Reviews
    path("review/<str:order_id>/", views.write_review, name="write_review"),
    path("review/submit/<str:order_id>/", views.submit_review, name="submit_review"),

    # Address Management
    path("addresses/", views.addresses, name="addresses"),
    path("addresses/add/", views.add_address, name="add_address"),
    path("addresses/edit/<str:address_id>/", views.edit_address, name="edit_address"),
    path("addresses/delete/<str:address_id>/", views.delete_address, name="delete_address"),
    path("addresses/default/<str:address_id>/", views.make_default_address, name="make_default_address"),
    path('change-password/', views.change_password, name='change_password'),
]
