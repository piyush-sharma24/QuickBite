import requests
from django.conf import settings
from django.shortcuts import render, redirect
from django.contrib import messages
from .decorators import delivery_login_required
from django.http import JsonResponse

BASE_URL = settings.BASE_URL

def get_headers(request):
    token = request.session.get("delivery_token")
    if not token:
        return {}

    # Seamlessly ensure delivery_photo_url is present in session for the sidebar on all pages
    if request.session.get("delivery_logged_in") and not request.session.get("delivery_photo_url"):
        try:
            res = requests.get(
                f"{BASE_URL}/delivery/profile",
                headers={"Authorization": f"Bearer {token}"},
                timeout=3
            )
            if res.status_code == 200:
                p = res.json().get("partner", {})
                sync_delivery_session(request, p)
        except Exception:
            pass

    return {"Authorization": f"Bearer {token}"}


def build_photo_url(photo_value):
    if not photo_value:
        return ""

    photo = str(photo_value).replace("\\", "/").lstrip("/")
    if photo.startswith("http"):
        return photo
    return f"{BASE_URL}/{photo}"


def sync_delivery_session(request, partner_data):
    if not partner_data:
        return

    full_name = partner_data.get("full_name")
    if full_name:
        request.session["delivery_name"] = full_name

    photo_source = partner_data.get("profile_photo_url") or partner_data.get("profile_photo")
    if photo_source:
        photo_url = build_photo_url(photo_source)
        if photo_url:
            request.session["delivery_photo_url"] = photo_url


def login_page(request):
    if request.session.get("delivery_logged_in"):
        return redirect("delivery_dashboard")

    if request.method == "POST":
        email = request.POST.get("email", "").strip()
        password = request.POST.get("password", "").strip()

        try:
            response = requests.post(
                f"{BASE_URL}/delivery/login",
                json={"email": email, "password": password},
                timeout=10,
            )
            data = response.json()

            if response.status_code == 200:
                request.session["delivery_logged_in"] = True
                request.session["delivery_token"] = data["access_token"]
                request.session["delivery_partner_id"] = data["partner_id"]
                request.session["delivery_name"] = data.get("full_name", "")
                sync_delivery_session(request, data)
                messages.success(request, f"Welcome {data.get('full_name', '')}!")
                return redirect("delivery_dashboard")

            messages.error(request, data.get("detail", "Invalid email or password."))
        except requests.exceptions.RequestException:
            messages.error(request, "Backend server unavailable.")

    return render(request, "deliverypanel/login.html")


def register_page(request):
    if request.session.get("delivery_logged_in"):
        return redirect("delivery_dashboard")

    if request.method == "POST":
        files = {}
        if request.FILES.get("license_photo"):
            f = request.FILES["license_photo"]
            files["license_photo"] = (f.name, f.read(), f.content_type)
        if request.FILES.get("profile_photo"):
            f = request.FILES["profile_photo"]
            files["profile_photo"] = (f.name, f.read(), f.content_type)

        data = {
            "full_name": request.POST.get("full_name", "").strip(),
            "email": request.POST.get("email", "").strip(),
            "phone": request.POST.get("phone", "").strip(),
            "password": request.POST.get("password", "").strip(),
            "vehicle_type": request.POST.get("vehicle_type", "Bike"),
            "vehicle_number": request.POST.get("vehicle_number", "").strip(),
        }

        try:
            response = requests.post(
                f"{BASE_URL}/delivery/register",
                data=data,
                files=files,
                timeout=15,
            )
            resp_data = response.json()

            if response.status_code == 200:
                messages.success(request, resp_data.get("message", "Account created. Please wait for admin approval."))
                return redirect("delivery_login")

            messages.error(request, resp_data.get("detail", "Registration failed."))
        except requests.exceptions.RequestException:
            messages.error(request, "Backend server unavailable.")

    return render(request, "deliverypanel/register.html")


def logout_page(request):
    request.session.flush()
    return redirect("delivery_login")


@delivery_login_required
def dashboard(request):
    token = request.session.get("delivery_token")
    headers = {"Authorization": f"Bearer {token}"}
    data = {}

    try:
        response = requests.get(
            f"{BASE_URL}/delivery/dashboard",
            headers=headers,
            timeout=10,
        )
        if response.status_code == 401:
            request.session.flush()
            messages.error(request, "Session expired. Please log in again.")
            return redirect("delivery_login")
        if response.status_code == 200:
            data = response.json()
            sync_delivery_session(request, data.get("partner") or {})
    except requests.exceptions.RequestException:
        messages.error(request, "Unable to load dashboard.")

    return render(
        request,
        "deliverypanel/dashboard.html",
        {
            "dashboard": data,
            "partner_name": (
                (data.get("partner") or {}).get("full_name")
                or request.session.get("delivery_name", "Partner")
            ),
        },
    )


@delivery_login_required
def toggle_status(request):
    if request.method != "POST":
        return JsonResponse({"success": False, "message": "POST only"}, status=405)

    token = request.session.get("delivery_token")
    headers = {"Authorization": f"Bearer {token}"}

    try:
        response = requests.patch(
            f"{BASE_URL}/delivery/status",
            headers=headers,
            timeout=10,
        )
        data = response.json()
        return JsonResponse(data, status=response.status_code)
    except requests.exceptions.RequestException:
        return JsonResponse(
            {"success": False, "message": "Backend unavailable"},
            status=502,
        )


@delivery_login_required
def available_orders(request):

    orders = []

    try:
        response = requests.get(
            f"{BASE_URL}/delivery/orders/available",
            headers=get_headers(request),
            timeout=10
        )

        if response.status_code == 401:
            request.session.flush()
            messages.error(request, "Your session has expired. Please log in again.")
            return redirect("delivery_login")

        if response.status_code == 200:
            data = response.json()
            orders = data.get("orders", [])
        else:
            messages.error(request, "Unable to load available orders.")

    except requests.exceptions.RequestException:
        messages.error(request, "Backend server unavailable.")

    return render(
        request,
        "deliverypanel/available_orders.html",
        {"orders": orders}
    )


@delivery_login_required
def accept_order(request, order_id):

    try:
        response = requests.patch(
            f"{BASE_URL}/delivery/orders/{order_id}/accept",
            headers=get_headers(request),
            timeout=10
        )

        if response.status_code == 401:
            request.session.flush()
            messages.error(request, "Your session has expired. Please log in again.")
            return redirect("delivery_login")

        if response.status_code == 200:
            messages.success(request, "Order accepted successfully.")
        else:
            try:
                detail = response.json().get("detail", "Unable to accept order.")
            except Exception:
                detail = "Unable to accept order."
            messages.error(request, detail)

    except requests.exceptions.RequestException:
        messages.error(request, "Backend server unavailable.")

    return redirect("available_orders")


@delivery_login_required
def active_orders(request):

    orders = []

    try:
        response = requests.get(
            f"{BASE_URL}/delivery/orders/active",
            headers=get_headers(request),
            timeout=10
        )

        if response.status_code == 401:
            request.session.flush()
            messages.error(request, "Your session has expired. Please log in again.")
            return redirect("delivery_login")

        if response.status_code == 200:
            data = response.json()
            orders = data.get("orders", [])
        else:
            messages.error(request, "Unable to load active orders.")

    except requests.exceptions.RequestException:
        messages.error(request, "Backend server unavailable.")

    return render(
        request,
        "deliverypanel/active_orders.html",
        {"orders": orders}
    )


@delivery_login_required
def mark_picked_up(request, order_id):

    try:
        response = requests.patch(
            f"{BASE_URL}/delivery/orders/{order_id}/picked-up",
            headers=get_headers(request),
            timeout=10
        )

        if response.status_code == 401:
            request.session.flush()
            messages.error(request, "Your session has expired. Please log in again.")
            return redirect("delivery_login")

        if response.status_code == 200:
            messages.success(request, "Order marked as Picked Up.")
        else:
            try:
                detail = response.json().get("detail", "Unable to update order.")
            except Exception:
                detail = "Unable to update order."
            messages.error(request, detail)

    except requests.exceptions.RequestException:
        messages.error(request, "Backend server unavailable.")

    return redirect("active_orders")


@delivery_login_required
def mark_out_for_delivery(request, order_id):

    try:
        response = requests.patch(
            f"{BASE_URL}/delivery/orders/{order_id}/out-for-delivery",
            headers=get_headers(request),
            timeout=10
        )

        if response.status_code == 401:
            request.session.flush()
            messages.error(request, "Your session has expired. Please log in again.")
            return redirect("delivery_login")

        if response.status_code == 200:
            messages.success(request, "Order marked as Out For Delivery. Ask the customer for their delivery code when you arrive.")
        else:
            try:
                detail = response.json().get("detail", "Unable to update order.")
            except Exception:
                detail = "Unable to update order."
            messages.error(request, detail)

    except requests.exceptions.RequestException:
        messages.error(request, "Backend server unavailable.")

    return redirect("active_orders")


@delivery_login_required
def verify_otp(request, order_id):

    if request.method != "POST":
        return redirect("active_orders")

    otp = request.POST.get("otp", "").strip()

    try:
        response = requests.post(
            f"{BASE_URL}/delivery/orders/{order_id}/verify-otp",
            json={"otp": otp},
            headers=get_headers(request),
            timeout=10
        )

        if response.status_code == 401:
            request.session.flush()
            messages.error(request, "Your session has expired. Please log in again.")
            return redirect("delivery_login")

        if response.status_code == 200:
            messages.success(request, "Delivery confirmed! Order marked as Delivered.")
        else:
            try:
                detail = response.json().get("detail", "Incorrect code.")
            except Exception:
                detail = "Incorrect code."
            messages.error(request, detail)

    except requests.exceptions.RequestException:
        messages.error(request, "Backend server unavailable.")

    return redirect("active_orders")


@delivery_login_required
def drop_order(request, order_id):
    if request.method != "POST":
        return redirect("active_orders")

    try:
        response = requests.patch(
            f"{BASE_URL}/delivery/orders/{order_id}/drop",
            headers=get_headers(request),
            timeout=10
        )
        if response.status_code == 401:
            request.session.flush()
            messages.error(request, "Your session has expired. Please log in again.")
            return redirect("delivery_login")

        if response.status_code == 200:
            messages.success(request, "Order dropped successfully.")
        else:
            detail = response.json().get("detail", "Unable to drop order.")
            messages.error(request, detail)
    except requests.exceptions.RequestException:
        messages.error(request, "Backend server unavailable.")

    return redirect("active_orders")


@delivery_login_required
def delivery_history(request):
    orders = []
    try:
        response = requests.get(
            f"{BASE_URL}/delivery/orders/history",
            headers=get_headers(request),
            timeout=10
        )
        if response.status_code == 401:
            request.session.flush()
            messages.error(request, "Your session has expired. Please log in again.")
            return redirect("delivery_login")

        if response.status_code == 200:
            data = response.json()
            orders = data.get("orders", [])
    except requests.exceptions.RequestException:
        messages.error(request, "Backend server unavailable.")

    return render(request, "deliverypanel/history.html", {"orders": orders})


@delivery_login_required
def delivery_earnings(request):
    data = {}
    try:
        response = requests.get(
            f"{BASE_URL}/delivery/earnings",
            headers=get_headers(request),
            timeout=10
        )
        if response.status_code == 401:
            request.session.flush()
            messages.error(request, "Your session has expired. Please log in again.")
            return redirect("delivery_login")

        if response.status_code == 200:
            data = response.json()
    except requests.exceptions.RequestException:
        messages.error(request, "Backend server unavailable.")

    return render(request, "deliverypanel/earnings.html", {"earnings": data})


@delivery_login_required
def delivery_profile(request):
    partner = {}
    headers = get_headers(request)

    if request.method == "POST":
        payload = {
            "full_name": request.POST.get("full_name", "").strip(),
            "phone": request.POST.get("phone", "").strip(),
            "vehicle_type": request.POST.get("vehicle_type", "Bike").strip(),
            "vehicle_number": request.POST.get("vehicle_number", "").strip(),
        }
        try:
            response = requests.put(
                f"{BASE_URL}/delivery/profile",
                json=payload,
                headers=headers,
                timeout=10
            )
            if response.status_code == 200:
                messages.success(request, "Profile updated successfully.")
                request.session["delivery_name"] = payload["full_name"]
            else:
                messages.error(request, "Failed to update profile.")
        except requests.exceptions.RequestException:
            messages.error(request, "Backend server unavailable.")

    try:
        response = requests.get(
            f"{BASE_URL}/delivery/profile",
            headers=headers,
            timeout=10
        )
        if response.status_code == 401:
            request.session.flush()
            messages.error(request, "Your session has expired. Please log in again.")
            return redirect("delivery_login")

        if response.status_code == 200:
            partner = response.json().get("partner", {})
            photo_url = build_photo_url(partner.get("profile_photo_url") or partner.get("profile_photo"))
            if photo_url:
                partner["profile_photo_url"] = photo_url
            sync_delivery_session(request, partner)
    except requests.exceptions.RequestException:
        messages.error(request, "Backend server unavailable.")

    return render(request, "deliverypanel/profile.html", {"partner": partner})



def delivery_forgot_password(request):
    if request.method == "POST":
        email = request.POST.get("email", "").strip()
        new_password = request.POST.get("new_password", "").strip()
        confirm_password = request.POST.get("confirm_password", "").strip()

        if new_password != confirm_password:
            messages.error(request, "Passwords do not match.")
            return render(request, "deliverypanel/forgot_password.html")

        try:
            response = requests.post(
                f"{BASE_URL}/delivery/forgot-password",
                json={"email": email, "new_password": new_password},
                timeout=10
            )
            if response.status_code == 200:
                messages.success(request, "Password updated successfully. Please log in.")
                return redirect("delivery_login")

            detail = response.json().get("detail", "Failed to reset password.")
            messages.error(request, detail)
        except requests.exceptions.RequestException:
            messages.error(request, "Backend server unavailable.")

    return render(request, "deliverypanel/forgot_password.html")
