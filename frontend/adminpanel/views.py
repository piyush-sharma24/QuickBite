from django.shortcuts import render, redirect
from django.conf import settings
from django.templatetags.static import static
from .decorators import admin_login_required
import requests
from django.http import HttpResponse
from django.contrib import messages


BASE_URL = settings.BASE_URL

def get_headers(request):

    token = request.session.get("admin_token")

    return {
        "Authorization": f"Bearer {token}"
    }


def login_page(request):

  
    if request.session.get("admin_logged_in"):
        return redirect("admin_dashboard")

    error = ""

    if request.method == "POST":

        username = request.POST.get("username")

        password = request.POST.get("password")

        response = requests.post(
            f"{BASE_URL}/admin/login",
            json={
                "username": username,
                "password": password
            }
        )

        data = response.json()

        if response.status_code == 200:

             request.session["admin_logged_in"] = True

             request.session["admin_username"] = data["username"]

             request.session["admin_role"] = data["role"]

             request.session["admin_token"] = data["access_token"]

             return redirect("admin_dashboard")

        else:

            return redirect("access_denied")

    return render(
        request,
        "adminpanel/login.html",
        {
            "error": error
        }
    )

def access_denied(request):

    return render(
        request,
        "adminpanel/access_denied.html"
    )

def logout(request):

    request.session.flush()

    return redirect("admin_login")



@admin_login_required
def dashboard(request):

    dashboard = requests.get(
        f"{BASE_URL}/admin/dashboard",
        headers=get_headers(request)
    ).json()

    top_restaurants = requests.get(
        f"{BASE_URL}/admin/top-restaurants",
        headers=get_headers(request)
    ).json()

    top_foods = requests.get(
        f"{BASE_URL}/admin/top-foods",
        headers=get_headers(request)
    ).json()

    latest_orders = requests.get(
        f"{BASE_URL}/admin/latest-orders",
        headers=get_headers(request)
    ).json()

    recent_users = requests.get(
        f"{BASE_URL}/admin/recent-users",
        headers=get_headers(request)
    ).json()

    recent_logins = requests.get(
        f"{BASE_URL}/admin/recent-logins",
        headers=get_headers(request)
    ).json()

    monthly_revenue = requests.get(
        f"{BASE_URL}/admin/monthly-revenue",
        headers=get_headers(request)
    ).json()

    monthly_orders = requests.get(
        f"{BASE_URL}/admin/monthly-orders",
        headers=get_headers(request)
    ).json()

    top_categories = requests.get(
        f"{BASE_URL}/admin/top-categories",
        headers=get_headers(request)
    ).json()

    context = {
        "dashboard": dashboard,
        "top_restaurants": top_restaurants,
        "top_foods": top_foods,
        "latest_orders": latest_orders,
        "recent_users": recent_users,
        "recent_logins": recent_logins,
        "monthly_revenue": monthly_revenue,
        "monthly_orders": monthly_orders,
        "top_categories": top_categories,
    }

    return render(
        request,
        "adminpanel/dashboard.html",
        context
    )
@admin_login_required
def restaurants(request):

    response = requests.get(
        f"{BASE_URL}/restaurants",
        headers=get_headers(request)
    )
    all_restaurants = response.json() if response.status_code == 200 else []

    approved_restaurants = []
    pending_restaurants = []

    for r in all_restaurants:
        r["id"] = str(r.get("_id", ""))
        r["name"] = r.get("restaurant_name") or r.get("name", "Restaurant")
        img = r.get("image", "")
        if img.startswith("http://") or img.startswith("https://"):
            r["image_url"] = img
        elif img.startswith("uploads/"):
            r["image_url"] = f"{BASE_URL}/{img}"
        elif img:
            r["image_url"] = static(f"images/{img}")
        else:
            r["image_url"] = static("images/default_restaurant.jpg")

        if r.get("approval_status") == "pending":
            pending_restaurants.append(r)
        else:
            approved_restaurants.append(r)

    # Also fetch from backend pending endpoint if needed
    try:
        p_res = requests.get(f"{BASE_URL}/admin/restaurants/pending", headers=get_headers(request))
        if p_res.status_code == 200:
            extra_pending = p_res.json()
            existing_ids = {r["id"] for r in pending_restaurants}
            for r in extra_pending:
                r_id = str(r.get("_id", ""))
                if r_id not in existing_ids:
                    r["id"] = r_id
                    r["name"] = r.get("restaurant_name") or r.get("name", "Restaurant")
                    img = r.get("image", "")
                    if img.startswith("uploads/"):
                        r["image_url"] = f"{BASE_URL}/{img}"
                    elif img:
                        r["image_url"] = static(f"images/{img}")
                    else:
                        r["image_url"] = static("images/default_restaurant.jpg")
                    pending_restaurants.append(r)
    except Exception:
        pass

    return render(
        request,
        "adminpanel/restaurants.html",
        {
            "restaurants": approved_restaurants,
            "pending_restaurants": pending_restaurants,
        }
    )

@admin_login_required
def approve_restaurant_app(request, restaurant_id):
    res = requests.patch(
        f"{BASE_URL}/admin/restaurants/{restaurant_id}/approve",
        headers=get_headers(request)
    )
    if res.status_code == 200:
        messages.success(request, "Restaurant application approved!")
    else:
        messages.error(request, "Failed to approve restaurant.")
    return redirect("admin_restaurants")

@admin_login_required
def reject_restaurant_app(request, restaurant_id):
    res = requests.patch(
        f"{BASE_URL}/admin/restaurants/{restaurant_id}/reject",
        headers=get_headers(request)
    )
    if res.status_code == 200:
        messages.success(request, "Restaurant application rejected.")
    else:
        messages.error(request, "Failed to reject restaurant.")
    return redirect("admin_restaurants")

@admin_login_required
def toggle_restaurant_status_admin(request, restaurant_id):
    res = requests.patch(
        f"{BASE_URL}/restaurants/{restaurant_id}/status",
        headers=get_headers(request)
    )
    if res.status_code == 200:
        data = res.json()
        messages.success(request, data.get("message", "Restaurant status updated successfully!"))
    else:
        messages.error(request, "Failed to update restaurant status.")
    return redirect("admin_restaurants")



@admin_login_required
def add_restaurant(request):


    if request.method == "POST":

        data = {
            "restaurant_name": request.POST.get("name", "").strip(),
            "address": request.POST.get("address", "").strip(),
            "cuisine": request.POST.get("cuisine", "").strip(),
            "opening_time": request.POST.get("opening_time", "10:00 AM").strip(),
            "closing_time": request.POST.get("closing_time", "11:00 PM").strip(),
            "image": request.POST.get("image_url", "default_restaurant.jpg").strip(),
            "owner_name": request.POST.get("owner_name", "").strip(),
            "email": request.POST.get("owner_email", "").strip(),
            "phone": request.POST.get("owner_phone", "9876543210").strip(),
            "password": request.POST.get("owner_password", "").strip(),
            "is_open": True
        }

        res = requests.post(
            f"{BASE_URL}/restaurants",
            json=data,
            headers=get_headers(request)
        )

        resp_data = res.json() if res.status_code in [200, 201] else {}
        if res.status_code in [200, 201] and resp_data.get("success", True):
            messages.success(
                request,
                f"Restaurant and Owner Account ({resp_data.get('owner_email')}) created successfully!"
            )
            return redirect("admin_restaurants")
        else:
            messages.error(
                request,
                resp_data.get("detail") or resp_data.get("message") or "Failed to create restaurant."
            )

    return render(
        request,
        "adminpanel/add_restaurant.html"
    )


@admin_login_required
def edit_restaurant(request, restaurant_id):

    response = requests.get(
        f"{BASE_URL}/restaurants/{restaurant_id}",
        headers=get_headers(request)
    )

    if response.status_code != 200:
        messages.error(request, "Restaurant not found.")
        return redirect("admin_restaurants")

    restaurant = response.json()
    restaurant["id"] = str(restaurant.get("_id", restaurant_id))
    restaurant["name"] = restaurant.get("restaurant_name") or restaurant.get("name", "")
    restaurant["image_url"] = restaurant.get("image") or restaurant.get("image_url", "")

    if request.method == "POST":

        data = {
            "restaurant_name": request.POST.get("name", "").strip(),
            "address": request.POST.get("address", "").strip(),
            "cuisine": request.POST.get("cuisine", "").strip(),
            "phone": request.POST.get("phone", restaurant.get("phone", "9876543210")).strip(),
            "opening_time": request.POST.get("opening_time", "").strip(),
            "closing_time": request.POST.get("closing_time", "").strip(),
            "image": request.POST.get("image_url", "").strip(),
            "is_open": restaurant.get("is_open", True),
        }

        requests.put(
            f"{BASE_URL}/restaurants/{restaurant_id}",
            json=data,
            headers=get_headers(request)
        )

        return redirect("admin_restaurants")

    return render(
        request,
        "adminpanel/edit_restaurant.html",
        {
            "restaurant": restaurant
        }
    )




@admin_login_required
def delete_restaurant(request, restaurant_id):

    requests.delete(
        f"{BASE_URL}/restaurants/{restaurant_id}",
        headers=get_headers(request)
    )

    return redirect("admin_restaurants")




@admin_login_required
def restaurant_menu(request, restaurant_id):

    response = requests.get(
        f"{BASE_URL}/menu/{restaurant_id}",
        headers=get_headers(request)
    )

    if response.status_code == 200:
        menu = response.json()

        for item in menu:
            item["id"] = item["_id"]
    else:
        menu = []

    return render(
        request,
        "adminpanel/restaurant_menu.html",
        {
            "menu": menu,
            "restaurant_id": restaurant_id
        }
    )

@admin_login_required
def add_food(request, restaurant_id):

    if request.method == "POST":

        data = {
                "restaurant_id": restaurant_id,
                 "food_name": request.POST["food_name"],
                "description": request.POST["description"],
                "category": request.POST["category"],
                "price": float(request.POST["price"]),
                "preparation_time": int(request.POST["preparation_time"]),
                "available": "available" in request.POST,
                 "image": request.POST["image"],
}

        requests.post(
            f"{BASE_URL}/menu",
            json=data,
            headers=get_headers(request)
        )

        return redirect(
            "restaurant_menu_admin",
            restaurant_id=restaurant_id
        )

    return render(
        request,
        "adminpanel/add_food.html",
        {
            "restaurant_id": restaurant_id
        }
    )
@admin_login_required
def edit_food(request, menu_id):

    response = requests.get(
        f"{BASE_URL}/food/{menu_id}",
        headers=get_headers(request)
    )

    if response.status_code != 200:
        return redirect("admin_restaurants")

    food = response.json()

    if request.method == "POST":

        data = {
            "restaurant_id": food["restaurant_id"],
            "food_name": request.POST["food_name"],
            "description": request.POST["description"],
            "category": request.POST["category"],
            "price": float(request.POST["price"]),
            "preparation_time": int(request.POST["preparation_time"]),
            "available": "available" in request.POST,
            "image": request.POST["image"]
        }

        requests.put(
            f"{BASE_URL}/menu/{menu_id}",
            json=data,
            headers=get_headers(request)
        )

        return redirect(
            "restaurant_menu_admin",
            restaurant_id=food["restaurant_id"]
        )

    return render(
        request,
        "adminpanel/edit_food.html",
        {
            "food": food
        }
    )

@admin_login_required
def delete_food(request, menu_id):

  
    response = requests.get(
        f"{BASE_URL}/food/{menu_id}",
        headers=get_headers(request)
    )

    if response.status_code != 200:
        return redirect("admin_restaurants")

    food = response.json()

    
    requests.delete(
        f"{BASE_URL}/menu/{menu_id}",
        headers=get_headers(request)
    )

    return redirect(
        "restaurant_menu_admin",
        restaurant_id=food["restaurant_id"]
    )
@admin_login_required
def orders(request):

    status = request.GET.get("status")

    url = f"{BASE_URL}/admin/all-orders"

    if status:
        url += f"?status={status}"

    response = requests.get(url,
    headers=get_headers(request)
)

    if response.status_code == 200:
        orders = response.json()

        pending = 0
        preparing = 0
        delivered = 0
        cancelled = 0

        for order in orders:

            if "_id" in order:
                order["id"] = order["_id"]

            if order["status"] == "Pending":
                pending += 1

            elif order["status"] == "Preparing":
                preparing += 1

            elif order["status"] == "Delivered":
                delivered += 1

            elif order["status"] == "Cancelled":
                cancelled += 1

    else:
        orders = []
        pending = preparing = delivered = cancelled = 0

    return render(
        request,
        "adminpanel/orders.html",
        {
            "orders": orders,
            "selected_status": status,

            "pending_count": pending,
            "preparing_count": preparing,
            "delivered_count": delivered,
            "cancelled_count": cancelled,
        }
    )


@admin_login_required
def order_details(request, order_id):

    if request.method == "POST":

        data = {
            "status": request.POST["status"]
        }

        requests.put(
            f"{BASE_URL}/orders/{order_id}",
            json=data,
             headers=get_headers(request)
        )

    response = requests.get(
        f"{BASE_URL}/order/{order_id}",
          headers=get_headers(request)
    )

    if response.status_code == 200:

        order = response.json()

        if "_id" in order:
            order["id"] = order["_id"]

    else:

        order = {}

    return render(
        request,
        "adminpanel/order_details.html",
        {
            "order": order
        }
    )
@admin_login_required
def users(request):

    response = requests.get(
    f"{BASE_URL}/admin/all-users",
    headers=get_headers(request)
)

    if response.status_code == 200:
        users = response.json()
    else:
        users = []

    return render(
        request,
        "adminpanel/users.html",
        {
            "users": users
        }
    )
@admin_login_required
def user_details(request, user_id):

    response = requests.get(
        f"{BASE_URL}/admin/user-details/{user_id}",
        headers=get_headers(request)
)

    data = response.json()

    return render(
        request,
        "adminpanel/user_details.html",
        data
    )

print("ADMINPANEL VIEWS LOADED")

@admin_login_required
def delivery_partners(request):
    status = request.GET.get("status", "")
    params = {}
    if status in ("pending", "approved", "rejected"):
        params["status"] = status

    partners = []
    try:
        response = requests.get(
            f"{BASE_URL}/admin/delivery-partners",
            headers=get_headers(request),
            params=params,
            timeout=15,
        )
        if response.status_code == 401:
            request.session.flush()
            messages.error(request, "Session expired.")
            return redirect("admin_login")
        if response.status_code == 200:
            partners = response.json().get("partners", [])
        else:
            messages.error(request, "Unable to load delivery partners.")
    except requests.exceptions.RequestException:
        messages.error(request, "Backend unavailable.")

    return render(
        request,
        "adminpanel/delivery_partners.html",
        {
            "partners": partners,
            "status_filter": status,
            "fastapi_base": "http://127.0.0.1:8000",
        },
    )


@admin_login_required
def delivery_partner_details(request, partner_id):
    try:
        response = requests.get(
            f"{BASE_URL}/admin/delivery-partners/{partner_id}",
            headers=get_headers(request),
            timeout=10,
        )
        if response.status_code == 401:
            request.session.flush()
            return redirect("admin_login")
        if response.status_code != 200:
            return render(
                request,
                "adminpanel/delivery_partner_details.html",
                {"error": "Delivery partner not found."},
            )
        data = response.json()
        partner = data.get("partner") or data
        partner.pop("password", None)

        # Normalize photo URLs to eliminate slash errors
        if partner.get("profile_photo"):
            photo_path = partner["profile_photo"].lstrip("/")
            partner["full_profile_photo"] = f"{BASE_URL}/{photo_path}"

        if partner.get("license_photo"):
            license_path = partner["license_photo"].lstrip("/")
            partner["full_license_photo"] = f"{BASE_URL}/{license_path}"

    except requests.exceptions.RequestException:
        return render(
            request,
            "adminpanel/delivery_partner_details.html",
            {"error": "Backend unavailable."},
        )

    return render(
        request,
        "adminpanel/delivery_partner_details.html",
        {"partner": partner, "partner_id": partner_id, "fastapi_base": BASE_URL},
    )

@admin_login_required
def delivery_partner_approval(request, partner_id):
    if request.method != "POST":
        return redirect("delivery_partner_details", partner_id=partner_id)

    status = request.POST.get("status")
    note = request.POST.get("note", "")

    try:
        response = requests.patch(
            f"{BASE_URL}/admin/delivery-partners/{partner_id}/approval",
            json={"status": status, "note": note},  # must be "note", not approval_note
            headers=get_headers(request),
            timeout=10,
        )
        if response.status_code == 200:
            messages.success(request, f"Delivery partner {status} successfully.")
        else:
            try:
                detail = response.json().get("detail", "Unable to update approval status.")
            except Exception:
                detail = f"Unable to update (HTTP {response.status_code})."
            messages.error(request, detail)
    except requests.exceptions.RequestException:
        messages.error(request, "Backend server unavailable.")

    return redirect("delivery_partner_details", partner_id=partner_id)

@admin_login_required
def delivery_partner_delete(request, partner_id):
    if request.method != "POST":
        return redirect("delivery_partners")

    try:
        response = requests.delete(
            f"{BASE_URL}/admin/delivery-partners/{partner_id}",
            headers=get_headers(request),
            timeout=10,
        )
        if response.status_code == 200:
            messages.success(request, "Delivery partner deleted successfully.")
        else:
            messages.error(request, "Unable to delete delivery partner.")
    except requests.exceptions.RequestException:
        messages.error(request, "Backend server unavailable.")

    return redirect("delivery_partners")


@admin_login_required
def coupons(request):
    if request.method == "POST":
        data = {
            "coupon_code": request.POST.get("coupon_code"),
            "description": request.POST.get("description", ""),
            "discount_type": request.POST.get("discount_type", "percentage"),
            "discount_value": float(request.POST.get("discount_value") or 0.0),
            "min_order_amount": float(request.POST.get("min_order_amount") or 0.0),
            "max_discount_amount": float(request.POST.get("max_discount_amount") or 0.0) if request.POST.get("max_discount_amount") else None,
            "max_usage_limit": int(request.POST.get("max_usage_limit") or 1000),
            "per_user_limit": int(request.POST.get("per_user_limit") or 1),
            "first_order_only": request.POST.get("first_order_only") == "on",
            "is_active": request.POST.get("is_active") == "on"
        }
        try:
            res = requests.post(f"{BASE_URL}/admin/coupons", json=data, headers=get_headers(request), timeout=10)
            if res.status_code == 200:
                messages.success(request, f"Coupon '{data['coupon_code']}' created successfully!")
            else:
                messages.error(request, res.json().get("detail", "Failed to create coupon."))
        except requests.exceptions.RequestException:
            messages.error(request, "Server unavailable.")
        return redirect("admin_coupons")

    coupons_list = []
    try:
        res = requests.get(f"{BASE_URL}/admin/coupons", headers=get_headers(request), timeout=10)
        if res.status_code == 200:
            coupons_list = res.json()
    except requests.exceptions.RequestException:
        pass

    return render(request, "adminpanel/coupons.html", {"coupons": coupons_list})


@admin_login_required
def toggle_coupon_admin(request, coupon_id):
    try:
        res = requests.patch(f"{BASE_URL}/admin/coupons/{coupon_id}/toggle", headers=get_headers(request), timeout=10)
        if res.status_code == 200:
            messages.success(request, res.json().get("message", "Coupon status updated!"))
        else:
            messages.error(request, "Failed to toggle coupon status.")
    except requests.exceptions.RequestException:
        messages.error(request, "Server unavailable.")
    return redirect("admin_coupons")


@admin_login_required
def delete_coupon_admin(request, coupon_id):
    try:
        res = requests.delete(f"{BASE_URL}/admin/coupons/{coupon_id}", headers=get_headers(request), timeout=10)
        if res.status_code == 200:
            messages.success(request, "Coupon deleted successfully!")
        else:
            messages.error(request, "Failed to delete coupon.")
    except requests.exceptions.RequestException:
        messages.error(request, "Server unavailable.")
    return redirect("admin_coupons")
