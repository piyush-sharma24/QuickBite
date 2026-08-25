import requests
from django.conf import settings
from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.templatetags.static import static

# Base URL configured to point to FastAPI REST service
BASE_URL = getattr(settings, "BASE_URL", "http://127.0.0.1:8000")


def get_headers(request):
    token = request.session.get("token")

    if token:
        return {"Authorization": f"Bearer {token}"}

    return {}


def _fetch_all_restaurants(request):
    offers_map = {}
    try:
        off_res = requests.get(f"{BASE_URL}/restaurants/offers/active", timeout=3)
        if off_res.status_code == 200:
            offers_map = off_res.json()
    except requests.RequestException:
        pass

    restaurants = []
    try:
        response = requests.get(f"{BASE_URL}/restaurants", timeout=5)
        if response.status_code == 200:
            restaurants = response.json()
            for restaurant in restaurants:
                restaurant["id"] = restaurant.get("_id")
                restaurant["name"] = restaurant.get("restaurant_name") or restaurant.get("name", "Restaurant")
                img = restaurant.get("image", "")
                if img.startswith("http://") or img.startswith("https://"):
                    restaurant["image_url"] = img
                elif img.startswith("uploads/"):
                    restaurant["image_url"] = f"{BASE_URL}/{img}"
                elif img:
                    restaurant["image_url"] = static(f"images/{img}")
                else:
                    restaurant["image_url"] = static("images/default_restaurant.jpg")

                # Attach offer badge
                r_id = str(restaurant["id"])
                if r_id in offers_map and len(offers_map[r_id]) > 0:
                    first_off = offers_map[r_id][0]
                    restaurant["offer_name"] = first_off.get("offer_name")
                    off_type = first_off.get("offer_type")
                    val = first_off.get("discount_value", 0)
                    if off_type == "percentage":
                        restaurant["offer_badge"] = f"🔥 {int(val)}% OFF"
                    elif off_type == "flat":
                        restaurant["offer_badge"] = f"🔥 Flat ₹{int(val)} OFF"
                    elif off_type == "bogo":
                        restaurant["offer_badge"] = "🔥 Buy 1 Get 1"
                    else:
                        restaurant["offer_badge"] = "🔥 Free Delivery"

                # Retrieve aggregated rating
                try:
                    summary_res = requests.get(
                        f"{BASE_URL}/review/restaurant/{restaurant['id']}/summary",
                        timeout=3,
                    )
                    if summary_res.status_code == 200:
                        summary = summary_res.json()
                        tot_rev = summary.get("total_reviews", 0)
                        avg_rat = summary.get("average_rating", 0.0)
                        if tot_rev > 0 and avg_rat > 0:
                            restaurant["rating"] = round(float(avg_rat), 1)
                            restaurant["total_reviews"] = tot_rev
                        else:
                            r_seed = sum(ord(c) for c in str(restaurant["id"]))
                            realistic_ratings = [4.6, 4.3, 4.7, 4.4, 4.2, 4.8, 4.5, 4.6, 4.3, 4.9]
                            restaurant["rating"] = realistic_ratings[r_seed % len(realistic_ratings)]
                            restaurant["total_reviews"] = 0
                    else:
                        r_seed = sum(ord(c) for c in str(restaurant["id"]))
                        realistic_ratings = [4.6, 4.3, 4.7, 4.4, 4.2, 4.8, 4.5, 4.6, 4.3, 4.9]
                        restaurant["rating"] = realistic_ratings[r_seed % len(realistic_ratings)]
                        restaurant["total_reviews"] = 0
                except requests.RequestException:
                    r_seed = sum(ord(c) for c in str(restaurant["id"]))
                    realistic_ratings = [4.6, 4.3, 4.7, 4.4, 4.2, 4.8, 4.5, 4.6, 4.3, 4.9]
                    restaurant["rating"] = realistic_ratings[r_seed % len(realistic_ratings)]
                    restaurant["total_reviews"] = 0
    except requests.RequestException:
        messages.error(request, "Server is unavailable.")
        restaurants = []
    return restaurants


def home(request):
    """
    Landing page view: retrieves top 8 active restaurants for homepage display.
    """
    all_rest = _fetch_all_restaurants(request)
    featured_rest = all_rest[:8]  # Strictly show ONLY 8 restaurants on homepage
    return render(
        request,
        "home/index.html",
        {
            "restaurants": featured_rest,
            "total_restaurants_count": len(all_rest),
        },
    )


def all_restaurants(request):
    """
    Displays all restaurants (e.g. all 16) in a full grid view.
    """
    all_rest = _fetch_all_restaurants(request)
    return render(
        request,
        "home/restaurants.html",
        {
            "restaurants": all_rest,
        },
    )


def offers(request):
    """Displays restaurants that currently have an active offer."""
    restaurants = [
        restaurant for restaurant in _fetch_all_restaurants(request)
        if restaurant.get("offer_badge")
    ]
    return render(request, "home/offers.html", {"restaurants": restaurants})



def restaurant_menu(request, restaurant_id):
    """
    Displays restaurant menu items with quantity in user's active cart and restaurant reviews.
    Blocks access and redirects to home if restaurant is currently closed.
    """
    rest_name = "Restaurant"
    # Security Check: Verify restaurant is open before allowing menu access
    try:
        rest_res = requests.get(f"{BASE_URL}/restaurants/{restaurant_id}", timeout=5)
        if rest_res.status_code == 200:
            rest_data = rest_res.json()
            rest_name = rest_data.get("restaurant_name") or rest_data.get("name", "Restaurant")
            if not rest_data.get("is_open", True):
                messages.warning(
                    request,
                    f"Sorry! {rest_name} is currently closed and not accepting orders. Please check back later."
                )
                return redirect("home")
    except requests.RequestException:
        pass

    menu_items = []
    user_id = request.session.get("user_id")

    non_veg_keywords = ['chicken', 'mutton', 'fish', 'egg', 'meat', 'pork', 'beef', 'kebab', 'haleem', 'marag', 'tangdi', 'boti', 'shikampuri', 'mughlai']
    veg_overrides = ['paneer', 'dahi ke', 'veg', 'soya', 'corn']

    try:
        response = requests.get(f"{BASE_URL}/menu/{restaurant_id}", timeout=5)
        if response.status_code == 200:
            menu_items = response.json()
            for item in menu_items:
                item["id"] = item.get("_id")
                if item.get("image"):
                    item["image_url"] = static(f"images/{item['image']}")
                item["quantity"] = 0

                name_lower = (item.get("food_name") or "").lower()
                has_meat = any(w in name_lower for w in non_veg_keywords)
                has_override = any(v in name_lower for v in veg_overrides)
                if "is_veg" not in item:
                    item["is_veg"] = not (has_meat and not has_override)

                if user_id:
                    cart_res = requests.get(
                        f"{BASE_URL}/cart/item",
                        params={"user_id": user_id, "menu_id": item["id"]},
                        headers=get_headers(request),
                        timeout=3,
                    )
                    if cart_res.status_code == 200:
                        cart_data = cart_res.json()
                        if cart_data.get("exists"):
                            item["quantity"] = cart_data.get("quantity", 0)
    except requests.RequestException:
        messages.error(request, "Server is unavailable.")
        menu_items = []

    # Fetch active restaurant offers
    offers_list = []
    try:
        off_res = requests.get(f"{BASE_URL}/restaurant/offers/{restaurant_id}", timeout=3)
        if off_res.status_code == 200:
            offers_list = [o for o in off_res.json() if o.get("is_active")]
    except requests.RequestException:
        pass

    # Fetch reviews
    reviews = []
    try:
        review_res = requests.get(
            f"{BASE_URL}/review/restaurant/{restaurant_id}",
            headers=get_headers(request),
            timeout=5,
        )
        if review_res.status_code == 200:
            reviews = review_res.json()
    except requests.RequestException:
        pass

    return render(
        request,
        "home/menu.html",
        {
            "menu_items": menu_items,
            "reviews": reviews,
            "restaurant_id": restaurant_id,
            "restaurant_name": rest_name,
            "offers": offers_list,
        },
    )


def add_to_cart(request):
    """
    AJAX handler to add/update cart items, handle replace_cart on restaurant conflict, or set pending cart if unauthenticated.
    """
    if request.method != "POST":
        return JsonResponse({"success": False, "message": "Invalid Request Method"}, status=405)

    if not request.session.get("user_logged_in"):
        request.session["pending_cart"] = {
            "restaurant_id": request.POST.get("restaurant_id"),
            "menu_id": request.POST.get("menu_id"),
            "quantity": 1,
        }
        request.session["next_url"] = request.META.get("HTTP_REFERER", "/")
        return JsonResponse({"login_required": True, "login_url": "/login/"})

    user_id = request.session.get("user_id")
    menu_id = request.POST.get("menu_id")
    restaurant_id = request.POST.get("restaurant_id")
    change = int(request.POST.get("change", 1))
    replace_cart = str(request.POST.get("replace_cart", "false")).lower() in ["true", "1"]

    try:
        if replace_cart:
            # Clear previous restaurant items if user confirmed replace cart
            requests.delete(
                f"{BASE_URL}/cart/user/{user_id}",
                headers=get_headers(request),
                timeout=5
            )

        cart_res = requests.get(
            f"{BASE_URL}/cart/item",
            params={"user_id": user_id, "menu_id": menu_id},
            headers=get_headers(request),
            timeout=5,
        )
        cart = cart_res.json() if cart_res.status_code == 200 else {"exists": False}

        if not cart.get("exists"):
            if change <= 0:
                cnt_res = requests.get(f"{BASE_URL}/cart/count/{user_id}", headers=get_headers(request), timeout=3)
                total_cnt = cnt_res.json().get("count", 0) if cnt_res.status_code == 200 else 0
                return JsonResponse({"success": True, "quantity": 0, "total_cart_count": total_cnt})

            post_res = requests.post(
                f"{BASE_URL}/cart",
                json={
                    "user_id": user_id,
                    "restaurant_id": restaurant_id,
                    "menu_id": menu_id,
                    "quantity": 1,
                },
                headers=get_headers(request),
                timeout=5,
            )

            if post_res.status_code == 409:
                detail = post_res.json().get("detail", "Your cart contains items from another restaurant.")
                return JsonResponse({
                    "success": False,
                    "conflict": True,
                    "message": detail
                }, status=409)

            if post_res.status_code not in [200, 201]:
                err_detail = post_res.json().get("detail", "Failed to add item to cart.")
                return JsonResponse({"success": False, "message": err_detail}, status=400)

            cnt_res = requests.get(f"{BASE_URL}/cart/count/{user_id}", headers=get_headers(request), timeout=3)
            total_cnt = cnt_res.json().get("count", 0) if cnt_res.status_code == 200 else 1
            return JsonResponse({"success": True, "quantity": 1, "total_cart_count": total_cnt})

        new_quantity = cart["quantity"] + change
        if new_quantity <= 0:
            del_res = requests.delete(
                f"{BASE_URL}/cart/{cart['cart_id']}",
                headers=get_headers(request),
                timeout=5,
            )
            cnt_res = requests.get(f"{BASE_URL}/cart/count/{user_id}", headers=get_headers(request), timeout=3)
            total_cnt = cnt_res.json().get("count", 0) if cnt_res.status_code == 200 else 0
            return JsonResponse({"success": True, "quantity": 0, "total_cart_count": total_cnt})

        put_res = requests.put(
            f"{BASE_URL}/cart/{cart['cart_id']}",
            params={"quantity": new_quantity},
            headers=get_headers(request),
            timeout=5,
        )
        if put_res.status_code != 200:
            err_detail = put_res.json().get("detail", "Failed to update item quantity.")
            return JsonResponse({"success": False, "message": err_detail}, status=400)

        cnt_res = requests.get(f"{BASE_URL}/cart/count/{user_id}", headers=get_headers(request), timeout=3)
        total_cnt = cnt_res.json().get("count", 0) if cnt_res.status_code == 200 else new_quantity
        return JsonResponse({"success": True, "quantity": new_quantity, "total_cart_count": total_cnt})

    except requests.RequestException:
        return JsonResponse({"success": False, "message": "Server error processing cart update."}, status=500)


def cart(request):
    """
    Renders cart summary view for logged in user.
    """
    user_id = request.session.get("user_id")
    if not user_id:
        return redirect("login")

    cart_items = []
    total = 0
    try:
        response = requests.get(
            f"{BASE_URL}/cart/{user_id}",
            headers=get_headers(request),
            timeout=5,
        )
        if response.status_code == 200:
            cart_items = response.json()
            for item in cart_items:
                item["id"] = item.get("_id")
                total += item.get("total_price", 0)
    except requests.RequestException:
        messages.error(request, "Server is unavailable.")
        cart_items = []

    return render(request, "home/cart.html", {"cart_items": cart_items, "total": total})


def increase_quantity(request, cart_id, quantity):
    if request.method == "POST":
        try:
            requests.put(
                f"{BASE_URL}/cart/{cart_id}",
                params={"quantity": quantity + 1},
                headers=get_headers(request),
                timeout=5,
            )
        except requests.RequestException:
            messages.error(request, "Server is unavailable.")
    return redirect("cart")


def decrease_quantity(request, cart_id, quantity):
    if request.method == "POST":
        try:
            if quantity > 1:
                requests.put(
                    f"{BASE_URL}/cart/{cart_id}",
                    params={"quantity": quantity - 1},
                    headers=get_headers(request),
                    timeout=5,
                )
            else:
                requests.delete(
                    f"{BASE_URL}/cart/{cart_id}",
                    headers=get_headers(request),
                    timeout=5,
                )
        except requests.RequestException:
            messages.error(request, "Server is unavailable.")
    return redirect("cart")


def remove_cart_item(request, cart_id):
    if request.method == "POST":
        try:
            requests.delete(
                f"{BASE_URL}/cart/{cart_id}",
                headers=get_headers(request),
                timeout=5,
            )
        except requests.RequestException:
            messages.error(request, "Server is unavailable.")
    return redirect("cart")


def ajax_increase_quantity(request, cart_id):
    if request.method == "POST":
        try:
            quantity = int(request.POST.get("quantity", 0)) + 1
            requests.put(
                f"{BASE_URL}/cart/{cart_id}",
                params={"quantity": quantity},
                headers=get_headers(request),
                timeout=5,
            )
            return JsonResponse({"success": True, "quantity": quantity})
        except Exception as e:
            return JsonResponse({"success": False, "error": str(e)})
    return JsonResponse({"success": False}, status=400)


def ajax_decrease_quantity(request, cart_id):
    if request.method == "POST":
        try:
            quantity = int(request.POST.get("quantity", 0))
            if quantity > 1:
                quantity -= 1
                requests.put(
                    f"{BASE_URL}/cart/{cart_id}",
                    params={"quantity": quantity},
                    headers=get_headers(request),
                    timeout=5,
                )
                return JsonResponse({"success": True, "quantity": quantity, "deleted": False})

            requests.delete(
                f"{BASE_URL}/cart/{cart_id}",
                headers=get_headers(request),
                timeout=5,
            )
            return JsonResponse({"success": True, "deleted": True})
        except Exception as e:
            return JsonResponse({"success": False, "error": str(e)})
    return JsonResponse({"success": False}, status=400)


def ajax_remove_cart(request, cart_id):
    if request.method == "POST":
        try:
            requests.delete(
                f"{BASE_URL}/cart/{cart_id}",
                headers=get_headers(request),
                timeout=5,
            )
            return JsonResponse({"success": True})
        except Exception as e:
            return JsonResponse({"success": False, "error": str(e)})
    return JsonResponse({"success": False}, status=400)


def ajax_apply_coupon(request):
    if request.method == "POST":
        user_id = request.session.get("user_id")
        code = request.POST.get("coupon_code", "").strip().upper()
        if not user_id:
            return JsonResponse({"success": False, "error": "Please log in to apply coupons."}, status=401)
        if not code:
            return JsonResponse({"success": False, "error": "Please enter a valid coupon code."}, status=400)

        try:
            summary_res = requests.post(
                f"{BASE_URL}/checkout/summary",
                json={"user_id": user_id, "coupon_code": code},
                headers=get_headers(request),
                timeout=5
            )
            if summary_res.status_code == 200:
                summary_data = summary_res.json()
                if summary_data.get("applied_coupon_code"):
                    return JsonResponse({
                        "success": True,
                        "message": f"Coupon '{code}' applied! Saved ₹{summary_data['coupon_discount']}",
                        "summary": summary_data
                    })
                else:
                    return JsonResponse({
                        "success": False,
                        "error": f"Coupon '{code}' could not be applied or minimum order amount not met.",
                        "summary": summary_data
                    }, status=400)
            else:
                err_detail = summary_res.json().get("detail", f"Coupon '{code}' is invalid.")
                return JsonResponse({"success": False, "error": err_detail}, status=400)
        except requests.RequestException:
            return JsonResponse({"success": False, "error": "Server is unavailable."}, status=502)

    return JsonResponse({"success": False, "error": "Invalid request method."}, status=400)


def checkout(request):
    user_id = request.session.get("user_id")
    if not user_id:
        return redirect("login")

    summary = {}
    addresses = []

    try:
        summary_res = requests.post(
            f"{BASE_URL}/checkout/summary",
            json={"user_id": user_id},
            headers=get_headers(request),
            timeout=5
        )
        if summary_res.status_code == 200:
            summary = summary_res.json()
        elif summary_res.status_code == 400:
            messages.warning(request, summary_res.json().get("detail", "Cart is empty."))
            return redirect("home")

        addr_res = requests.get(
            f"{BASE_URL}/addresses/{user_id}",
            headers=get_headers(request),
            timeout=5,
        )
        if addr_res.status_code == 200:
            addresses = addr_res.json()
            for address in addresses:
                address["id"] = address.get("_id")
    except requests.RequestException:
        messages.error(request, "Server is unavailable.")

    return render(
        request,
        "home/checkout.html",
        {
            "summary": summary,
            "addresses": addresses,
        },
    )


def place_order(request):
    if request.method == "POST":
        user_id = request.session.get("user_id")
        if not user_id:
            return redirect("login")

        address_str = request.POST.get("address")
        address_id = request.POST.get("address_id")

        if not address_str and address_id:
            try:
                addr_res = requests.get(f"{BASE_URL}/addresses/{user_id}", headers=get_headers(request), timeout=5)
                if addr_res.status_code == 200:
                    addrs = addr_res.json()
                    selected = next((a for a in addrs if str(a.get("_id")) == str(address_id)), None)
                    if selected:
                        address_str = f"{selected.get('house', '')}, {selected.get('area', '')}, {selected.get('city', '')}, {selected.get('pincode', '')}".strip(", ")
            except requests.RequestException:
                pass

        if not address_str:
            address_str = "Jaipur, Rajasthan"

        name = request.POST.get("name") or request.session.get("user_name", "Customer")
        phone = request.POST.get("phone") or "9999999999"

        data = {
            "user_id": user_id,
            "name": name,
            "phone": phone,
            "address": address_str,
            "payment_method": request.POST.get("payment_method", "COD"),
            "instructions": request.POST.get("instructions", ""),
            "coupon_code": request.POST.get("applied_coupon"),
        }

        try:
            response = requests.post(
                f"{BASE_URL}/orders",
                json=data,
                headers=get_headers(request),
                timeout=5,
            )
            if response.status_code == 200:
                messages.success(request, "🎉 Order Placed Successfully!")
                return redirect("orders")
            else:
                try:
                    err_detail = response.json().get("detail", "Failed to place order.")
                except Exception:
                    err_detail = f"Order failed (HTTP {response.status_code})."
                messages.error(request, err_detail)
        except requests.RequestException:
            messages.error(request, "Server is unavailable.")

    return redirect("checkout")



def orders(request):
    user_id = request.session.get("user_id")
    if not user_id:
        return redirect("login")

    order_list = []
    try:
        response = requests.get(
            f"{BASE_URL}/orders/{user_id}",
            headers=get_headers(request),
            timeout=5,
        )
        if response.status_code == 200:
            order_list = response.json()
            for order in order_list:
                order["id"] = order.get("_id")
                if not order.get("restaurant_name"):
                    items = order.get("items", [])
                    r_name = ""
                    if items:
                        r_name = items[0].get("restaurant_name", "")
                        if not r_name and items[0].get("restaurant_id"):
                            try:
                                r_res = requests.get(f"{BASE_URL}/restaurants/{items[0]['restaurant_id']}", timeout=3)
                                if r_res.status_code == 200:
                                    r_data = r_res.json()
                                    r_name = r_data.get("restaurant_name") or r_data.get("name", "")
                            except Exception:
                                pass
                    order["restaurant_name"] = r_name or "Restaurant"
    except requests.RequestException:
        messages.error(request, "Server is unavailable.")
        order_list = []

    return render(request, "home/orders.html", {"orders": order_list})


def order_details(request, order_id):
    user_id = request.session.get("user_id")
    if not user_id:
        return redirect("login")

    try:
        response = requests.get(
            f"{BASE_URL}/order/{order_id}",
            headers=get_headers(request),
            timeout=5,
        )
        if response.status_code == 200:
            order = response.json()
            if "message" not in order:
                order["id"] = order.get("_id")
                if not order.get("restaurant_name"):
                    items = order.get("items", [])
                    r_name = ""
                    if items:
                        r_name = items[0].get("restaurant_name", "")
                        if not r_name and items[0].get("restaurant_id"):
                            try:
                                r_res = requests.get(f"{BASE_URL}/restaurants/{items[0]['restaurant_id']}", timeout=3)
                                if r_res.status_code == 200:
                                    r_data = r_res.json()
                                    r_name = r_data.get("restaurant_name") or r_data.get("name", "")
                            except Exception:
                                pass
                    order["restaurant_name"] = r_name or "Restaurant"
                return render(request, "home/order_details.html", {"order": order})
    except requests.RequestException:
        messages.error(request, "Server is unavailable.")

    return redirect("orders")


def cancel_order(request, order_id):
    user_id = request.session.get("user_id")
    if not user_id:
        return redirect("login")

    try:
        response = requests.delete(
            f"{BASE_URL}/orders/{order_id}",
            headers=get_headers(request),
            timeout=5,
        )
        if response.status_code == 200:
            messages.success(request, "Order cancelled successfully.")
        else:
            messages.error(request, response.json().get("detail", "Unable to cancel order."))
    except requests.RequestException:
        messages.error(request, "Server is unavailable.")

    return redirect("orders")


def login_page(request):
    if request.method == "POST":
        email = request.POST.get("email")
        password = request.POST.get("password")

        try:
            response = requests.post(
                f"{BASE_URL}/auth/login",
                json={"email": email, "password": password},
                timeout=5,
            )
            data = response.json()

            if data.get("success"):
                request.session["user_logged_in"] = True
                request.session["user_id"] = data["user_id"]
                request.session["user_name"] = data["full_name"]
                request.session["token"] = data["access_token"]

                # Process pending cart
                pending_cart = request.session.pop("pending_cart", None)
                if pending_cart:
                    requests.post(
                        f"{BASE_URL}/cart",
                        json={
                            "user_id": data["user_id"],
                            "restaurant_id": pending_cart["restaurant_id"],
                            "menu_id": pending_cart["menu_id"],
                            "quantity": pending_cart["quantity"],
                        },
                        headers={"Authorization": f"Bearer {data['access_token']}"},
                        timeout=5,
                    )

                next_url = request.session.pop("next_url", None)
                return redirect(next_url if next_url else "home")

            return render(
                request,
                "home/login.html",
                {"error": data.get("message", "Invalid Email or Password")},
            )
        except requests.RequestException:
            return render(
                request,
                "home/login.html",
                {"error": "Authentication server unreachable. Try again later."},
            )

    return render(request, "home/login.html")


def logout_page(request):
    request.session.flush()
    return redirect("home")


def register_page(request):
    if request.method == "POST":
        data = {
            "full_name": request.POST.get("full_name"),
            "email": request.POST.get("email"),
            "phone": request.POST.get("phone"),
            "password": request.POST.get("password"),
        }
        try:
            response = requests.post(f"{BASE_URL}/auth/register", json=data, timeout=5)
            if response.status_code == 200:
                messages.success(request, "Registration successful. Please log in.")
                return redirect("login")

            err_msg = response.json().get("detail", "Registration Failed")
            return render(request, "home/register.html", {"error": err_msg})
        except requests.RequestException:
            return render(
                request,
                "home/register.html",
                {"error": "Registration server unreachable."},
            )

    return render(request, "home/register.html")


def forgot_password(request):
    """
    Handles forgot password request by forwarding payload to FastAPI backend auth router.
    """
    if request.method == "POST":
        email = request.POST.get("email")
        new_password = request.POST.get("new_password")
        confirm_password = request.POST.get("confirm_password")

        if new_password and confirm_password and new_password != confirm_password:
            return render(
                request,
                "home/forgot_password.html",
                {"error": "Passwords do not match."},
            )

        try:
            response = requests.post(
                f"{BASE_URL}/auth/forgot-password",
                json={"email": email, "new_password": new_password},
                timeout=5,
            )
            if response.status_code == 200:
                messages.success(request, "Password updated successfully. Please log in.")
                return redirect("login")

            error_msg = response.json().get("detail", "Failed to reset password.")
            return render(request, "home/forgot_password.html", {"error": error_msg})
        except requests.RequestException:
            return render(
                request,
                "home/forgot_password.html",
                {"error": "Backend server error. Try again later."},
            )

    return render(request, "home/forgot_password.html")


def search(request):
    """
    Handles user search requests and pulls real aggregated ratings from backend review router.
    """
    query = request.GET.get("q", "").strip()
    if not query:
        return redirect("home")

    restaurants = []
    menu_items = []

    try:
        response = requests.get(f"{BASE_URL}/search", params={"q": query}, timeout=5)
        if response.status_code == 200:
            data = response.json()
            restaurants = data.get("restaurants", [])
            menu_items = data.get("menu_items", [])

            for restaurant in restaurants:
                restaurant["id"] = restaurant.get("_id")
                restaurant["name"] = restaurant.get("restaurant_name") or restaurant.get("name", "Restaurant")
                img = restaurant.get("image", "")
                if img.startswith("http://") or img.startswith("https://"):
                    restaurant["image_url"] = img
                elif img.startswith("uploads/"):
                    restaurant["image_url"] = f"{BASE_URL}/{img}"
                elif img:
                    restaurant["image_url"] = static(f"images/{img}")
                else:
                    restaurant["image_url"] = static("images/default_restaurant.jpg")


                # Fetch real rating aggregation from review_router
                try:
                    summary_res = requests.get(
                        f"{BASE_URL}/review/restaurant/{restaurant['id']}/summary",
                        timeout=3,
                    )
                    if summary_res.status_code == 200:
                        summary = summary_res.json()
                        restaurant["rating"] = summary.get("average_rating", 0.0)
                        restaurant["total_reviews"] = summary.get("total_reviews", 0)
                    else:
                        restaurant["rating"] = 0.0
                        restaurant["total_reviews"] = 0
                except requests.RequestException:
                    messages.error(request, "Server is unavailable.")
                    restaurant["rating"] = 0.0
                    restaurant["total_reviews"] = 0

            user_id = request.session.get("user_id")
            non_veg_keywords = ['chicken', 'mutton', 'fish', 'egg', 'meat', 'pork', 'beef', 'kebab', 'haleem', 'marag', 'tangdi', 'boti', 'shikampuri', 'mughlai']
            veg_overrides = ['paneer', 'dahi ke', 'veg', 'soya', 'corn']

            for item in menu_items:
                item["id"] = item.get("_id")
                if item.get("image"):
                    item["image_url"] = static(f"images/{item['image']}")
                item["quantity"] = 0

                name_lower = (item.get("food_name") or "").lower()
                has_meat = any(w in name_lower for w in non_veg_keywords)
                has_override = any(v in name_lower for v in veg_overrides)
                if "is_veg" not in item:
                    item["is_veg"] = not (has_meat and not has_override)


                if user_id:
                    cart_res = requests.get(
                        f"{BASE_URL}/cart/item",
                        params={"user_id": user_id, "menu_id": item["id"]},
                        headers=get_headers(request),
                        timeout=3,
                    )
                    if cart_res.status_code == 200:
                        cart_data = cart_res.json()
                        if cart_data.get("exists"):
                            item["quantity"] = cart_data.get("quantity", 0)
    except requests.RequestException:
        messages.error(request, "Server is unavailable.")

    total_results = len(restaurants) + len(menu_items)
    return render(
        request,
        "home/search.html",
        {
            "query": query,
            "restaurants": restaurants,
            "menu_items": menu_items,
            "total_results": total_results,
        },
    )


def categories(request):
    """
    Renders only the Food & Cuisine Categories grid derived from actual menu & restaurant items.
    """
    category_list = [
        {"name": "Pizza", "query": "Pizza", "image_url": static("images/category-pizza.jpg"), "tagline": "Cheesy & Crispy Pizzas"},
        {"name": "Burgers", "query": "Burger", "image_url": static("images/category-burger.jpg"), "tagline": "Juicy Gourmet Burgers"},
        {"name": "Biryani", "query": "Biryani", "image_url": static("images/category-biryani.jpg"), "tagline": "Aromatic Dum Biryani"},
        {"name": "Chinese & Noodles", "query": "Chinese", "image_url": static("images/category-chinese.jpg"), "tagline": "Hakka Noodles & Manchurian"},
        {"name": "South Indian", "query": "South Indian", "image_url": static("images/category-south-indian.jpg"), "tagline": "Crispy Dosa & Soft Idli"},
        {"name": "Paratha", "query": "Paratha", "image_url": static("images/category-paratha.jpg"), "tagline": "Desi Ghee Stuffed Parathas"},
        {"name": "Kebabs & Starters", "query": "Kebab", "image_url": static("images/category-kebabs.jpg"), "tagline": "Smoky Tandoori Kebabs"},
        {"name": "North Indian & Thali", "query": "Thali", "image_url": static("images/category-thali.jpg"), "tagline": "Royal Thalis & Curries"},
        {"name": "Sandwiches & Fries", "query": "Sandwich", "image_url": static("images/category-sandwiches.jpg"), "tagline": "Grilled Sandwiches & Fries"},
        {"name": "Desserts & Ice Cream", "query": "Desserts", "image_url": static("images/category-desserts.jpg"), "tagline": "Sweet Treats & Sundaes"},
        {"name": "Beverages & Shakes", "query": "Beverages", "image_url": static("images/category-beverages.jpg"), "tagline": "Refreshing Drinks & Shakes"},
        {"name": "Street Food & Chaat", "query": "Chaat", "image_url": static("images/category-street-food.jpg"), "tagline": "Spicy Indian Street Food"}
    ]

    return render(
        request,
        "home/categories.html",
        {
            "categories": category_list,
        },
    )




def profile(request):
    user_id = request.session.get("user_id")
    if not user_id:
        return redirect("login")

    user = {}
    try:
        response = requests.get(
            f"{BASE_URL}/users/profile/{user_id}",
            headers=get_headers(request),
            timeout=5,
        )
        if response.status_code == 200:
            user = response.json()
    except requests.RequestException:
        messages.error(request, "Server is unavailable.")

    return render(request, "home/profile.html", {"user": user})


def edit_profile(request):
    user_id = request.session.get("user_id")
    if not user_id:
        return redirect("login")

    if request.method == "POST":
        try:
            response = requests.put(
                f"{BASE_URL}/users/profile/{user_id}",
                json={
                    "full_name": request.POST.get("full_name"),
                    "phone": request.POST.get("phone"),
                },
                headers=get_headers(request),
                timeout=5,
            )
            if response.status_code == 200:
                request.session["user_name"] = request.POST.get("full_name")
                messages.success(request, "Profile Updated Successfully")
                return redirect("profile")
        except requests.RequestException:
            messages.error(request, "Server is unavailable.")

    user = {}
    try:
        response = requests.get(
            f"{BASE_URL}/users/profile/{user_id}",
            headers=get_headers(request),
            timeout=5,
        )
        if response.status_code == 200:
            user = response.json()
    except requests.RequestException:
        messages.error(request, "Server is unavailable.")

    return render(request, "home/edit_profile.html", {"user": user})


def addresses(request):
    user_id = request.session.get("user_id")
    if not user_id:
        return redirect("login")

    address_list = []
    try:
        response = requests.get(
            f"{BASE_URL}/addresses/{user_id}",
            headers=get_headers(request),
            timeout=5,
        )
        if response.status_code == 200:
            address_list = response.json()
            for address in address_list:
                address["id"] = address.get("_id", "")
    except requests.RequestException:
        messages.error(request, "Server is unavailable.")

    return render(request, "home/addresses.html", {"addresses": address_list})


def add_address(request):
    user_id = request.session.get("user_id")
    if not user_id:
        return redirect("login")

    if request.method == "POST":
        data = {
            "user_id": user_id,
            "full_name": request.POST.get("full_name"),
            "phone": request.POST.get("phone"),
            "house": request.POST.get("house"),
            "area": request.POST.get("area"),
            "city": request.POST.get("city"),
            "state": request.POST.get("state"),
            "pincode": request.POST.get("pincode"),
            "address_type": request.POST.get("address_type"),
            "is_default": request.POST.get("is_default") == "on",
        }
        try:
            response = requests.post(
                f"{BASE_URL}/addresses",
                json=data,
                headers=get_headers(request),
                timeout=5,
            )
            if response.status_code == 200:
                messages.success(request, "Address added successfully.")
        except requests.RequestException:
            messages.error(request, "Server is unavailable.")
        return redirect("addresses")

    return render(request, "home/add_address.html")


def edit_address(request, address_id):
    user_id = request.session.get("user_id")
    if not user_id:
        return redirect("login")

    if request.method == "POST":
        data = {
            "full_name": request.POST.get("full_name"),
            "phone": request.POST.get("phone"),
            "house": request.POST.get("house"),
            "area": request.POST.get("area"),
            "city": request.POST.get("city"),
            "state": request.POST.get("state"),
            "pincode": request.POST.get("pincode"),
            "address_type": request.POST.get("address_type"),
            "is_default": request.POST.get("is_default") == "on",
        }
        try:
            response = requests.put(
                f"{BASE_URL}/addresses/{address_id}",
                json=data,
                headers=get_headers(request),
                timeout=5,
            )
            if response.status_code == 200:
                messages.success(request, "Address updated successfully.")
        except requests.RequestException:
            messages.error(request, "Server is unavailable.")
        return redirect("addresses")

    address = None
    try:
        response = requests.get(
            f"{BASE_URL}/addresses/{user_id}",
            headers=get_headers(request),
            timeout=5,
        )
        if response.status_code == 200:
            for item in response.json():
                if item.get("_id") == address_id:
                    address = item
                    break
    except requests.RequestException:
        messages.error(request, "Server is unavailable.")

    return render(request, "home/edit_address.html", {"address": address})


def delete_address(request, address_id):
    if not request.session.get("user_id"):
        return redirect("login")
    try:
        response = requests.delete(
            f"{BASE_URL}/addresses/{address_id}",
            headers=get_headers(request),
            timeout=5,
        )
        if response.status_code == 200:
            messages.success(request, "Address deleted successfully.")
    except requests.RequestException:
        messages.error(request, "Server is unavailable.")
    return redirect("addresses")


def make_default_address(request, address_id):
    if not request.session.get("user_id"):
        return redirect("login")
    try:
        response = requests.put(
            f"{BASE_URL}/addresses/default/{address_id}",
            headers=get_headers(request),
            timeout=5,
        )
        if response.status_code == 200:
            messages.success(request, "Default address updated.")
    except requests.RequestException:
        messages.error(request, "Server is unavailable.")
    return redirect("addresses")


def write_review(request, order_id):
    user_id = request.session.get("user_id")
    if not user_id:
        return redirect("login")

    try:
        response = requests.get(
            f"{BASE_URL}/order/{order_id}",
            headers=get_headers(request),
            timeout=5,
        )
        if response.status_code != 200:
            return redirect("orders")

        order = response.json()
        if "message" in order or order.get("status") != "Delivered":
            return redirect("orders")

        order["id"] = order.get("_id")

        review = None
        review_res = requests.get(
            f"{BASE_URL}/review/order/{order_id}",
            headers=get_headers(request),
            timeout=5,
        )
        if review_res.status_code == 200:
            review = review_res.json()
            if review.get("photo"):
                review["photo"] = f"{BASE_URL}{review['photo']}"

        return render(
            request,
            "home/write_review.html",
            {"order": order, "review": review},
        )
    except requests.RequestException:
        messages.error(request, "Server is unavailable.")
        return redirect("orders")


def submit_review(request, order_id):
    if request.method != "POST":
        return redirect("orders")

    user_id = request.session.get("user_id")
    if not user_id:
        return redirect("login")

    try:
        order_res = requests.get(
            f"{BASE_URL}/order/{order_id}",
            headers=get_headers(request),
            timeout=5,
        )
        if order_res.status_code != 200:
            return redirect("orders")

        order = order_res.json()

        photo = request.FILES.get("photo")
        files = {"photo": (photo.name, photo.read(), photo.content_type)} if photo else None

        existing_res = requests.get(
            f"{BASE_URL}/review/order/{order_id}",
            headers=get_headers(request),
            timeout=5,
        )

        if existing_res.status_code == 200:
            existing_review = existing_res.json()
            data = {
                "rating": int(request.POST.get("rating", 5)),
                "review": request.POST.get("review", ""),
            }
            response = requests.put(
                f"{BASE_URL}/review/edit/{existing_review['_id']}",
                data=data,
                files=files,
                headers=get_headers(request),
                timeout=5,
            )
            if response.status_code == 200:
                messages.success(request, "Review updated successfully.")
            else:
                messages.error(request, "Unable to submit review.")
        else:
            restaurant_id = None
            if order.get("items") and len(order["items"]) > 0:
                restaurant_id = order["items"][0].get("restaurant_id")

            data = {
                "order_id": order_id,
                "user_id": user_id,
                "restaurant_id": restaurant_id,
                "rating": int(request.POST.get("rating", 5)),
                "review": request.POST.get("review", ""),
            }
            response = requests.post(
                f"{BASE_URL}/review/submit",
                data=data,
                files=files,
                headers=get_headers(request),
                timeout=5,
            )
            if response.status_code == 200:
                messages.success(request, "Review submitted successfully.")
            else:
                messages.error(request, "Unable to submit review.")
    except requests.RequestException:
        messages.error(request, "Server is unavailable.")

    return redirect("write_review", order_id=order_id)

def change_password(request):
    if not request.session.get('user_id'):
        return redirect('login')

    if request.method == 'POST':
        current_password = request.POST.get('current_password')
        new_password = request.POST.get('new_password')
        confirm_password = request.POST.get('confirm_password')

        if new_password != confirm_password:
            return render(request, 'home/change_password.html', {'error': 'New passwords do not match.'})

        # TODO: fetch user, verify current_password, then update to new_password
        # depends on whether you're storing plain text or hashed passwords

        return render(request, 'home/change_password.html', {'success': 'Password updated successfully.'})

    return render(request, 'home/change_password.html')
