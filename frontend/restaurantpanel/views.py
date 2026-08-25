import requests
from django.conf import settings
from django.template.response import TemplateResponse
from django.shortcuts import render, redirect
from django.contrib import messages
from .decorators import restaurant_login_required
from django.http import HttpResponse
from django.http import JsonResponse
import json

BASE_URL = settings.BASE_URL

def register_page(request):
    if request.session.get("restaurant_logged_in"):
        return redirect("restaurant_dashboard")

    if request.method == "POST":
        files = {}
        if request.FILES.get("image"):
            f = request.FILES["image"]
            files["image"] = (f.name, f.read(), f.content_type)

        data = {
            "restaurant_name": request.POST.get("restaurant_name", "").strip(),
            "owner_name": request.POST.get("owner_name", "").strip(),
            "email": request.POST.get("email", "").strip(),
            "phone": request.POST.get("phone", "").strip(),
            "password": request.POST.get("password", "").strip(),
            "address": request.POST.get("address", "").strip(),
            "cuisine": request.POST.get("cuisine", "").strip(),
            "opening_time": request.POST.get("opening_time", "10:00 AM").strip(),
            "closing_time": request.POST.get("closing_time", "11:00 PM").strip(),
            "fssai_license": request.POST.get("fssai_license", "").strip(),
        }

        try:
            response = requests.post(
                f"{BASE_URL}/restaurant/register",
                data=data,
                files=files if files else None,
                timeout=15
            )
            resp_data = response.json()

            if response.status_code == 200:
                messages.success(
                    request,
                    resp_data.get("message", "Registration submitted successfully! Please wait for admin approval.")
                )
                return redirect("restaurant_login")

            messages.error(request, resp_data.get("detail", "Registration failed."))
        except requests.exceptions.RequestException:
            messages.error(request, "FastAPI server unavailable.")

    return render(request, "restaurantpanel/register.html")


def login_page(request):


    if request.session.get("restaurant_logged_in"):
        return redirect("restaurant_dashboard")

    if request.method == "POST":

        email = request.POST.get("email", "").strip()
        password = request.POST.get("password", "").strip()

        try:

            response = requests.post(
                f"{BASE_URL}/restaurant/login",
                json={
                    "email": email,
                    "password": password
                },
                timeout=10
            )

            data = response.json()

            if response.status_code == 200:

                request.session["restaurant_logged_in"] = True
                request.session["restaurant_token"] = data["access_token"]
                request.session["restaurant_id"] = data["restaurant_id"]
                request.session["owner_id"] = data["owner_id"]
                request.session["owner_name"] = data["owner_name"]

                messages.success(
                    request,
                    f"Welcome {data['owner_name']}!"
                )

                return redirect("restaurant_dashboard")

            messages.error(
                request,
                data.get("detail", "Invalid email or password.")
            )

        except requests.exceptions.ConnectionError:

            messages.error(
                request,
                "FastAPI server is not running."
            )

        except requests.exceptions.Timeout:

            messages.error(
                request,
                "Backend server timed out."
            )

        except Exception as e:

            messages.error(
                request,
                str(e)
            )

    return render(
        request,
        "restaurantpanel/login.html"
    )

def logout_page(request):

    request.session.flush()

    return redirect("restaurant_login")


@restaurant_login_required
def dashboard(request):

    token = request.session.get("restaurant_token")
    headers = {"Authorization": f"Bearer {token}"}
    dashboard_data = {}

    try:
        response = requests.get(
            f"{BASE_URL}/restaurant/dashboard",
            headers=headers,
            timeout=10,
        )

        if response.status_code == 401:
            request.session.flush()
            messages.error(request, "Your session has expired. Please log in again.")
            return redirect("restaurant_login")

        if response.status_code == 200:
            dashboard_data = response.json()

            for order in dashboard_data.get("recent_orders") or []:
                oid = order.get("id") or order.get("_id")
                if oid is not None:
                    order["id"] = str(oid)
                order.pop("_id", None)

            for review in dashboard_data.get("recent_reviews") or []:
                rid = review.get("id") or review.get("_id")
                if rid is not None:
                    review["id"] = str(rid)
                review.pop("_id", None)

    except requests.exceptions.RequestException:
        pass

    return render(
        request,
        "restaurantpanel/dashboard.html",
        {"dashboard": dashboard_data},
    )


@restaurant_login_required
def restaurant_settings(request):

    token = request.session.get("restaurant_token")

    headers = {
        "Authorization": f"Bearer {token}"
    }

    if request.method == "POST":

        data = {
            "auto_accept_orders": request.POST.get("auto_accept_orders") == "on",
            "vacation_mode": request.POST.get("vacation_mode") == "on",
            "minimum_order_amount": float(request.POST.get("minimum_order_amount") or 0),
            "preparation_time": int(request.POST.get("preparation_time") or 20),
            "delivery_radius": float(request.POST.get("delivery_radius") or 5),
            "notify_new_order": request.POST.get("notify_new_order") == "on",
            "notify_order_ready": request.POST.get("notify_order_ready") == "on",
            "notify_new_review": request.POST.get("notify_new_review") == "on",
        }

        try:

            response = requests.put(
                f"{BASE_URL}/restaurant/settings",
                json=data,
                headers=headers,
                timeout=10
            )

            if response.status_code == 401:
                request.session.flush()
                messages.error(request, "Your session has expired. Please log in again.")
                return redirect("restaurant_login")

            if response.status_code == 200:
                messages.success(request, "Settings updated successfully.")
                return redirect("restaurant_settings")

            messages.error(
                request,
                response.json().get("detail", "Unable to update settings.")
            )

        except requests.exceptions.RequestException:

            messages.error(
                request,
                "Backend server unavailable."
            )

    settings = {}

    try:

        response = requests.get(
            f"{BASE_URL}/restaurant/settings",
            headers=headers,
            timeout=10
        )

        if response.status_code == 401:
            request.session.flush()
            messages.error(request, "Your session has expired. Please log in again.")
            return redirect("restaurant_login")

        if response.status_code == 200:
            settings = response.json()

    except requests.exceptions.RequestException:
        pass

    return render(
        request,
        "restaurantpanel/settings.html",
        {
            "settings": settings
        }
    )


@restaurant_login_required
def toggle_restaurant_status(request):
    if request.method != "POST":
        return JsonResponse({"success": False, "message": "POST only"}, status=405)

    token = request.session.get("restaurant_token")
    restaurant_id = request.session.get("restaurant_id")

    if not token or not restaurant_id:
        return JsonResponse({"success": False, "message": "Not logged in"}, status=401)

    headers = {"Authorization": f"Bearer {token}"}

    try:
        response = requests.patch(
            f"{BASE_URL}/restaurants/{restaurant_id}/status",
            headers=headers,
            timeout=10,
        )
        try:
            data = response.json()
        except Exception:
            data = {"success": False, "message": "Invalid response from server"}

        if response.status_code == 401:
            request.session.flush()
            return JsonResponse(
                {"success": False, "message": "Session expired"},
                status=401,
            )

        return JsonResponse(data, status=response.status_code)

    except requests.exceptions.RequestException:
        return JsonResponse(
            {"success": False, "message": "Backend server unavailable"},
            status=502,
        )


@restaurant_login_required
def profile(request):

    token = request.session.get("restaurant_token")

    headers = {
        "Authorization": f"Bearer {token}"
    }

    if request.method == "POST":

        data = {
            "restaurant_name": request.POST.get("restaurant_name"),
            "address": request.POST.get("address"),
            "cuisine": request.POST.get("cuisine"),
            "phone": request.POST.get("phone"),
            "opening_time": request.POST.get("opening_time"),
            "closing_time": request.POST.get("closing_time"),
            "image": request.POST.get("image"),
            "is_open": request.POST.get("is_open") == "on",
}

        try:

            response = requests.put(
                f"{BASE_URL}/restaurant/profile",
                json=data,
                headers=headers,
                timeout=10
            )

            if response.status_code == 200:

                messages.success(
                    request,
                    "Profile updated successfully."
                )

                return redirect("restaurant_profile")

            messages.error(
                request,
                response.json().get(
                    "detail",
                    "Unable to update profile."
                )
            )

        except requests.exceptions.RequestException:

            messages.error(
                request,
                "Backend server unavailable."
            )

    profile = {}

    try:

        response = requests.get(
            f"{BASE_URL}/restaurant/profile",
            headers=headers,
            timeout=10
        )

        if response.status_code == 200:
            profile = response.json()

    except requests.exceptions.RequestException:
        pass

    return render(
        request,
        "restaurantpanel/profile.html",
        {
            "profile": profile
        }
    )

@restaurant_login_required
def menu(request):

    token = request.session.get("restaurant_token")

    headers = {
        "Authorization": f"Bearer {token}"
    }

    foods = []

    try:

        response = requests.get(
            f"{BASE_URL}/restaurant/menu",
            headers=headers,
            timeout=10
        )

        if response.status_code == 200:
            foods = response.json()
            for food in foods:
                food["id"] = food.pop("_id") 

        else:
            messages.error(request, "Unable to load menu.")

    except requests.exceptions.RequestException:

        messages.error(
            request,
            "Backend server unavailable."
        )

    return render(
        request,
        "restaurantpanel/menu.html",
        {
            "foods": foods
        }
    )


@restaurant_login_required
def add_menu(request):

    if request.method == "POST":

        token = request.session.get("restaurant_token")

        headers = {
            "Authorization": f"Bearer {token}"
        }

        data = {
            "restaurant_id": request.session["restaurant_id"],
            "food_name": request.POST["food_name"],
            "description": request.POST["description"],
            "category": request.POST["category"],
            "price": float(request.POST["price"]),
            "preparation_time": int(request.POST["preparation_time"]),
            "available": bool(request.POST.get("available")),
            "image": request.POST["image"],
        }

        try:

            response = requests.post(
                f"{BASE_URL}/menu",
                json=data,
                headers=headers,
                timeout=10
            )

            if response.status_code == 200:

                messages.success(
                    request,
                    "Food added successfully."
                )

                return redirect("restaurant_menu")

            messages.error(
                request,
                "Unable to add food."
            )

        except requests.exceptions.RequestException:

            messages.error(
                request,
                "Backend server unavailable."
            )

    return render(
        request,
        "restaurantpanel/add_menu.html"
    )

@restaurant_login_required
def edit_menu(request, menu_id):

    token = request.session.get("restaurant_token")

    headers = {
        "Authorization": f"Bearer {token}"
    }

    if request.method == "POST":

        data = {
            "restaurant_id": request.session.get("restaurant_id"),
            "food_name": request.POST.get("food_name"),
            "description": request.POST.get("description"),
            "category": request.POST.get("category"),
            "price": float(request.POST.get("price")),
            "preparation_time": int(request.POST.get("preparation_time")),
            "available": "available" in request.POST,
            "image": request.POST.get("image")
        }

        try:

            response = requests.put(
                f"{BASE_URL}/menu/{menu_id}",
                json=data,
                headers=headers,
                timeout=10
            )

            if response.status_code == 200:

                messages.success(
                    request,
                    "Food updated successfully."
                )

                return redirect("restaurant_menu")

            messages.error(
                request,
                "Unable to update food."
            )

        except requests.exceptions.RequestException:

            messages.error(
                request,
                "Backend server unavailable."
            )

    try:

        response = requests.get(
            f"{BASE_URL}/food/{menu_id}",
            headers=headers,
            timeout=10
        )

        food = response.json()

    except requests.exceptions.RequestException:
        food = {}

    return render(
        request,
        "restaurantpanel/edit_menu.html",
        {
            "food": food
        }
    )


@restaurant_login_required
def delete_menu(request, menu_id):

    token = request.session.get("restaurant_token")

    headers = {
        "Authorization": f"Bearer {token}"
    }

    try:
        requests.delete(
            f"{BASE_URL}/menu/{menu_id}",
            headers=headers,
            timeout=10
        )
        messages.success(
            request,
            "Food deleted successfully."
        )
    except requests.exceptions.RequestException:
        messages.error(
            request,
            "Backend server unavailable."
        )

    return redirect("restaurant_menu")


@restaurant_login_required
def orders(request):

    token = request.session.get("restaurant_token")

    headers = {
        "Authorization": f"Bearer {token}"
    }

    orders = []

    try:
        response = requests.get(
            f"{BASE_URL}/restaurant/orders",
            headers=headers,
            timeout=10
        )

        if response.status_code == 200:
            orders = response.json()
            for order in orders:
                order["id"] = order.get("_id", "")
        else:
            messages.error(
                request,
                "Unable to load orders."
            )

    except requests.exceptions.RequestException:
        messages.error(
            request,
            "Backend server unavailable."
        )

    return render(
        request,
        "restaurantpanel/orders.html",
        {
            "orders": orders
        }
    )


@restaurant_login_required
def order_details(request, order_id):

    token = request.session.get("restaurant_token")

    headers = {
        "Authorization": f"Bearer {token}"
    }

    if request.method == "POST":
        status = request.POST.get("status")
        cancellation_reason = request.POST.get("cancellation_reason", "").strip()

        allowed_all = ["Accepted", "Preparing", "Ready", "Cancelled"]
        if status not in allowed_all:
            messages.error(request, "Invalid status update. Delivery statuses are managed exclusively by Delivery Partners.")
            return redirect("restaurant_order_details", order_id=order_id)

        try:
            payload = {
                "status": status,
                "updated_by": "Restaurant Owner"
            }
            if status == "Cancelled":
                payload["cancelled_by"] = "Restaurant"
                payload["cancellation_reason"] = cancellation_reason or "Cancelled by Restaurant"

            response = requests.put(
                f"{BASE_URL}/orders/{order_id}",
                json=payload,
                headers=headers,
                timeout=10
            )

            if response.status_code == 200:
                data = response.json()
                if data.get("unchanged"):
                    messages.info(request, f"Order is already in '{status}' status.")
                else:
                    messages.success(
                        request,
                        f"Order marked as {status}."
                    )
            else:
                messages.error(
                    request,
                    response.json().get(
                        "detail",
                        "Unable to update order."
                    )
                )

        except requests.exceptions.RequestException:
            messages.error(
                request,
                "Backend server unavailable."
            )

        return redirect(
            "restaurant_order_details",
            order_id=order_id
        )

    try:
        response = requests.get(
            f"{BASE_URL}/order/{order_id}",
            headers=headers,
            timeout=10
        )

        if response.status_code == 200:
            order = response.json()
            order["id"] = str(order.get("id") or order.get("_id") or order_id)
        else:
            order = {}
            messages.error(
                request,
                "Order not found."
            )

    except requests.exceptions.RequestException:
        order = {}
        messages.error(
            request,
            "Backend server unavailable."
        )

    curr_status = order.get("status", "Pending")
    is_cancelled = curr_status == "Cancelled"
    is_delivered = curr_status == "Delivered"
    is_in_transit = curr_status in ["Picked Up", "Out For Delivery"]
    is_ready = curr_status == "Ready"
    is_terminal = is_cancelled or is_delivered

    # Build context-aware next actions for the kitchen UI
    allowed_actions = []
    if curr_status == "Pending":
        allowed_actions = [
            {"value": "Accepted", "label": "Accept Order", "tone": "primary", "icon": "fa-solid fa-check"},
            {"value": "Preparing", "label": "Accept & Start Cooking", "tone": "info", "icon": "fa-solid fa-fire-burner"},
            {"value": "Cancelled", "label": "Decline / Cancel Order", "tone": "danger", "icon": "fa-solid fa-ban", "is_cancel": True}
        ]
    elif curr_status == "Accepted":
        allowed_actions = [
            {"value": "Preparing", "label": "Start Cooking (Preparing)", "tone": "primary", "icon": "fa-solid fa-fire-burner"},
            {"value": "Cancelled", "label": "Cancel Order", "tone": "danger", "icon": "fa-solid fa-ban", "is_cancel": True}
        ]
    elif curr_status == "Preparing":
        allowed_actions = [
            {"value": "Ready", "label": "Mark Ready for Pickup", "tone": "success", "icon": "fa-solid fa-box-check"},
            {"value": "Cancelled", "label": "Cancel Order", "tone": "danger", "icon": "fa-solid fa-ban", "is_cancel": True}
        ]
    elif curr_status == "Ready":
        allowed_actions = [
            {"value": "Cancelled", "label": "Cancel Order (Emergency)", "tone": "danger", "icon": "fa-solid fa-ban", "is_cancel": True}
        ]

    return render(
        request,
        "restaurantpanel/orders_details.html",
        {
            "order": order,
            "curr_status": curr_status,
            "is_cancelled": is_cancelled,
            "is_delivered": is_delivered,
            "is_in_transit": is_in_transit,
            "is_ready": is_ready,
            "is_terminal": is_terminal,
            "allowed_actions": allowed_actions,
        }
    )


@restaurant_login_required
def reviews(request):

    token = request.session.get("restaurant_token")

    headers = {
        "Authorization": f"Bearer {token}"
    }

    reviews = []

    try:
        response = requests.get(
            f"{BASE_URL}/restaurant/reviews",
            headers=headers,
            timeout=10
        )

        if response.status_code == 200:
            reviews = response.json()

    except requests.exceptions.RequestException:
        pass

    return render(
        request,
        "restaurantpanel/reviews.html",
        {
            "reviews": reviews
        }
    )


@restaurant_login_required
def upload_image_proxy(request):
    if request.method != "POST":
        return JsonResponse({"detail": "POST only"}, status=405)

    token = request.session.get("restaurant_token")
    if not token:
        return JsonResponse({"detail": "Not logged in"}, status=401)

    f = request.FILES.get("file")
    if not f:
        return JsonResponse({"detail": "No file"}, status=400)

    try:
        response = requests.post(
            f"{BASE_URL}/upload/image",
            headers={"Authorization": f"Bearer {token}"},
            files={"file": (f.name, f.read(), f.content_type or "application/octet-stream")},
            timeout=30,
        )
        return JsonResponse(response.json(), status=response.status_code)
    except requests.exceptions.RequestException as e:
        return JsonResponse({"detail": str(e)}, status=502)


@restaurant_login_required
def restaurant_analytics(request):
    token = request.session.get("restaurant_token")
    headers = {"Authorization": f"Bearer {token}"}
    period = request.GET.get("period", "30d")
    if period not in ("7d", "30d", "month"):
        period = "30d"

    analytics = {}
    try:
        response = requests.get(
            f"{BASE_URL}/restaurant/analytics",
            headers=headers,
            params={"period": period},
            timeout=15,
        )
        if response.status_code == 401:
            request.session.flush()
            messages.error(request, "Your session has expired. Please log in again.")
            return redirect("restaurant_login")
        if response.status_code == 200:
            analytics = response.json()
    except requests.exceptions.RequestException:
        messages.error(request, "Unable to load analytics.")

    return render(
        request,
        "restaurantpanel/analytics.html",
        {
            "analytics": analytics,
            "period": period,
            "revenue_trend_json": json.dumps(analytics.get("revenue_trend", [])),
            "orders_trend_json": json.dumps(analytics.get("orders_trend", [])),
            "orders_by_hour_json": json.dumps(analytics.get("orders_by_hour", [])),
            "top_foods_json": json.dumps(analytics.get("top_foods", [])),
            "category_sales_json": json.dumps(analytics.get("category_sales", [])),
        }
    )


@restaurant_login_required
def offers(request):
    token = request.session.get("restaurant_token")
    restaurant_id = request.session.get("restaurant_id", "")
    headers = {"Authorization": f"Bearer {token}"}

    if request.method == "POST":
        data = {
            "restaurant_id": restaurant_id,
            "offer_name": request.POST.get("offer_name"),
            "offer_type": request.POST.get("offer_type", "percentage"),
            "discount_value": float(request.POST.get("discount_value") or 0.0),
            "min_order_amount": float(request.POST.get("min_order_amount") or 0.0),
            "max_discount_amount": float(request.POST.get("max_discount_amount") or 0.0) if request.POST.get("max_discount_amount") else None,
            "is_active": request.POST.get("is_active") == "on"
        }

        try:
            res = requests.post(f"{BASE_URL}/restaurant/offers", json=data, headers=headers, timeout=10)
            if res.status_code == 200:
                messages.success(request, "Offer created successfully!")
            else:
                messages.error(request, res.json().get("detail", "Failed to create offer."))
        except requests.exceptions.RequestException:
            messages.error(request, "Server unavailable.")
        return redirect("restaurant_offers")

    offers_list = []
    try:
        res = requests.get(f"{BASE_URL}/restaurant/offers/{restaurant_id}", headers=headers, timeout=10)
        if res.status_code == 200:
            offers_list = res.json()
    except requests.exceptions.RequestException:
        pass

    return render(request, "restaurantpanel/offers.html", {"offers": offers_list})


@restaurant_login_required
def toggle_offer(request, offer_id):
    token = request.session.get("restaurant_token")
    headers = {"Authorization": f"Bearer {token}"}
    try:
        res = requests.patch(f"{BASE_URL}/restaurant/offers/{offer_id}/toggle", headers=headers, timeout=10)
        if res.status_code == 200:
            messages.success(request, res.json().get("message", "Offer status updated!"))
        else:
            messages.error(request, "Failed to toggle offer.")
    except requests.exceptions.RequestException:
        messages.error(request, "Server unavailable.")
    return redirect("restaurant_offers")


@restaurant_login_required
def delete_offer(request, offer_id):
    token = request.session.get("restaurant_token")
    headers = {"Authorization": f"Bearer {token}"}
    try:
        res = requests.delete(f"{BASE_URL}/restaurant/offers/{offer_id}", headers=headers, timeout=10)
        if res.status_code == 200:
            messages.success(request, "Offer deleted successfully!")
        else:
            messages.error(request, "Failed to delete offer.")
    except requests.exceptions.RequestException:
        messages.error(request, "Server unavailable.")
    return redirect("restaurant_offers")
