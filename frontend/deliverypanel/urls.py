from django.urls import path
from . import views

urlpatterns = [
    path("login/", views.login_page, name="delivery_login"),
    path("register/", views.register_page, name="delivery_register"),
    path("logout/", views.logout_page, name="delivery_logout"),
    path("", views.dashboard, name="delivery_dashboard"),
    path("status/", views.toggle_status, name="delivery_toggle_status"),

    path("orders/", views.available_orders, name="available_orders"),
    path("orders/<str:order_id>/accept/", views.accept_order, name="accept_order"),

    path("my-orders/", views.active_orders, name="active_orders"),
    path("my-orders/<str:order_id>/picked-up/", views.mark_picked_up, name="mark_picked_up"),
    path("my-orders/<str:order_id>/out-for-delivery/", views.mark_out_for_delivery, name="mark_out_for_delivery"),
    path("my-orders/<str:order_id>/verify-otp/", views.verify_otp, name="verify_otp"),
    path("my-orders/<str:order_id>/drop/", views.drop_order, name="drop_order"),

    path("history/", views.delivery_history, name="delivery_history"),
    path("earnings/", views.delivery_earnings, name="delivery_earnings"),
    path("profile/", views.delivery_profile, name="delivery_profile"),
    path("forgot-password/", views.delivery_forgot_password, name="delivery_forgot_password"),
]