from django.urls import path
from . import views

urlpatterns = [

    path("", views.login_page, name="admin_login"),
    path("dashboard/", views.dashboard, name="admin_dashboard"),
    path("restaurants/", views.restaurants, name="admin_restaurants"),

    path("restaurants/add/",views.add_restaurant,name="restaurant_add",),

    path("restaurant/<str:restaurant_id>/edit/",views.edit_restaurant,name="edit_restaurant",),

    path("restaurant/<str:restaurant_id>/approve/",views.approve_restaurant_app,name="approve_restaurant",),
    path("restaurant/<str:restaurant_id>/reject/",views.reject_restaurant_app,name="reject_restaurant",),
    path("restaurant/<str:restaurant_id>/toggle-status/",views.toggle_restaurant_status_admin,name="toggle_restaurant_status_admin",),

    path("restaurant/<str:restaurant_id>/delete/", views.delete_restaurant,name="delete_restaurant",),



    path("restaurant/<str:restaurant_id>/menu/",views.restaurant_menu,name="restaurant_menu_admin",),

    path("restaurant/<str:restaurant_id>/add-food/", views.add_food, name="add_food",),

    path("food/<str:menu_id>/edit/",views.edit_food,name="edit_food", ),

    path("food/<str:menu_id>/delete/",views.delete_food,name="delete_food", ),

    path("orders/",views.orders,name="admin_orders", ),

    path("orders/<str:order_id>/",views.order_details, name="admin_order_details", ),

    path("users/",views.users, name="admin_users",),

    path("users/<str:user_id>/", views.user_details, name="admin_user_details",),
    path("logout/", views.logout, name="admin_logout"),
    path("access-denied/",views.access_denied, name="access_denied",),
    path("delivery-partners/",views.delivery_partners,name="delivery_partners",),
    path("delivery-partners/<str:partner_id>/",views.delivery_partner_details,name="delivery_partner_details",),
    path("delivery-partners/<str:partner_id>/approval/",views.delivery_partner_approval,name="delivery_partner_approval",),
    path("delivery-partners/<str:partner_id>/delete/",views.delivery_partner_delete,name="delivery_partner_delete",),
    path("coupons/", views.coupons, name="admin_coupons"),
    path("coupons/toggle/<str:coupon_id>/", views.toggle_coupon_admin, name="admin_toggle_coupon"),
    path("coupons/delete/<str:coupon_id>/", views.delete_coupon_admin, name="admin_delete_coupon"),
]