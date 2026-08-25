import time

import requests
from django.conf import settings
from django.urls import reverse

BASE_URL = settings.BASE_URL


def _empty_notifications(title, text, enabled=False):
    return {
        "enabled": enabled,
        "count": 0,
        "items": [],
        "empty_title": title,
        "empty_text": text,
    }


def _cache_notifications(request, cache_key, builder, fallback):
    cached = request.session.get(cache_key)
    now = time.time()

    if cached and now - cached.get("timestamp", 0) < 45:
        return cached.get("data", fallback)

    try:
        data = builder()
    except Exception:
        data = fallback

    request.session[cache_key] = {
        "timestamp": now,
        "data": data,
    }
    return data


def build_customer_notifications(request):
    fallback = _empty_notifications(
        "No updates yet",
        "Your order and offer updates will appear here.",
        enabled=bool(request.session.get("user_id")),
    )

    user_id = request.session.get("user_id")
    if not user_id:
        return fallback

    headers = {}
    token = request.session.get("token")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    def builder():
        items = []

        try:
            response = requests.get(
                f"{BASE_URL}/orders/{user_id}",
                headers=headers,
                timeout=4,
            )
            if response.status_code == 200:
                orders = response.json()[:4]
                for order in orders:
                    order_id = order.get("_id") or order.get("id")
                    restaurant_name = order.get("restaurant_name")
                    if not restaurant_name:
                        first_item = (order.get("items") or [{}])[0]
                        restaurant_name = first_item.get("restaurant_name", "Restaurant")

                    status = (order.get("status") or "Pending").strip()
                    lower_status = status.lower()

                    if status == "Delivered" and not order.get("reviewed"):
                        items.append(
                            {
                                "icon": "fa-solid fa-star",
                                "tone": "success",
                                "title": "Rate your recent order",
                                "message": f"{restaurant_name} delivered your food. Leave a review while it is fresh.",
                                "href": reverse("write_review", args=[order_id]),
                            }
                        )
                    elif status == "Cancelled":
                        items.append(
                            {
                                "icon": "fa-solid fa-circle-xmark",
                                "tone": "danger",
                                "title": "Order cancelled",
                                "message": f"Your order from {restaurant_name} was cancelled.",
                                "href": reverse("order_details", args=[order_id]),
                            }
                        )
                    else:
                        items.append(
                            {
                                "icon": "fa-solid fa-bag-shopping",
                                "tone": "warning" if status in {"Pending", "Preparing", "Ready"} else "primary",
                                "title": f"Order {status}",
                                "message": f"{restaurant_name} order is now {lower_status}.",
                                "href": reverse("order_details", args=[order_id]),
                            }
                        )
        except requests.RequestException:
            pass

        try:
            offers_response = requests.get(
                f"{BASE_URL}/restaurants/offers/active",
                timeout=4,
            )
            if offers_response.status_code == 200:
                offers_map = offers_response.json()
                live_offers = sum(1 for value in offers_map.values() if value)
                if live_offers:
                    items.append(
                        {
                            "icon": "fa-solid fa-tag",
                            "tone": "primary",
                            "title": "Fresh offers are live",
                            "message": f"{live_offers} restaurants are running offers near you right now.",
                            "href": reverse("offers"),
                        }
                    )
        except requests.RequestException:
            pass

        items = items[:5]
        return {
            "enabled": True,
            "count": len(items),
            "items": items,
            "empty_title": "No updates yet",
            "empty_text": "Your order and offer updates will appear here.",
        }

    return _cache_notifications(request, "customer_notifications_cache", builder, fallback)


def build_restaurant_notifications(request):
    fallback = _empty_notifications(
        "No restaurant alerts",
        "Kitchen updates, reviews, and order activity will appear here.",
        enabled=bool(request.session.get("restaurant_logged_in")),
    )

    token = request.session.get("restaurant_token")
    if not token:
        return fallback

    headers = {"Authorization": f"Bearer {token}"}

    def builder():
        items = []

        try:
            response = requests.get(
                f"{BASE_URL}/restaurant/dashboard",
                headers=headers,
                timeout=5,
            )
            if response.status_code != 200:
                return fallback

            dashboard = response.json()
            restaurant = dashboard.get("restaurant") or {}

            if not restaurant.get("is_open", True):
                items.append(
                    {
                        "icon": "fa-solid fa-store-slash",
                        "tone": "danger",
                        "title": "Kitchen is offline",
                        "message": "Your restaurant is hidden from customers until you switch it live again.",
                        "href": reverse("restaurant_dashboard"),
                    }
                )

            pending_orders = int(dashboard.get("pending_orders") or 0)
            preparing_orders = int(dashboard.get("preparing_orders") or 0)
            if pending_orders or preparing_orders:
                items.append(
                    {
                        "icon": "fa-solid fa-fire-burner",
                        "tone": "warning",
                        "title": "Kitchen queue needs attention",
                        "message": f"{pending_orders} pending and {preparing_orders} preparing orders are active now.",
                        "href": reverse("restaurant_orders"),
                    }
                )

            recent_reviews = dashboard.get("recent_reviews") or []
            if recent_reviews:
                review = recent_reviews[0]
                reviewer = review.get("user_name") or review.get("customer_name") or "A customer"
                rating = review.get("rating") or 5
                items.append(
                    {
                        "icon": "fa-solid fa-star",
                        "tone": "success",
                        "title": "New customer review",
                        "message": f"{reviewer} left a {rating}-star review for your restaurant.",
                        "href": reverse("restaurant_reviews"),
                    }
                )

            if int(dashboard.get("total_menu") or 0) < 5:
                items.append(
                    {
                        "icon": "fa-solid fa-utensils",
                        "tone": "primary",
                        "title": "Expand your menu",
                        "message": "Adding more dishes can improve discoverability and repeat orders.",
                        "href": reverse("restaurant_add_menu"),
                    }
                )
        except requests.RequestException:
            return fallback

        items = items[:5]
        return {
            "enabled": True,
            "count": len(items),
            "items": items,
            "empty_title": "No restaurant alerts",
            "empty_text": "Kitchen updates, reviews, and order activity will appear here.",
        }

    return _cache_notifications(request, "restaurant_notifications_cache", builder, fallback)


def build_delivery_notifications(request):
    fallback = _empty_notifications(
        "No delivery alerts",
        "Pickup updates and active delivery reminders will appear here.",
        enabled=bool(request.session.get("delivery_logged_in")),
    )

    token = request.session.get("delivery_token")
    if not token:
        return fallback

    headers = {"Authorization": f"Bearer {token}"}

    def builder():
        items = []

        try:
            response = requests.get(
                f"{BASE_URL}/delivery/dashboard",
                headers=headers,
                timeout=5,
            )
            if response.status_code != 200:
                return fallback

            data = response.json()
            partner = data.get("partner") or {}
            active_order = data.get("active_order") or {}
            pending_pickups = int(data.get("pending_pickups") or 0)
            today_deliveries = int(data.get("today_deliveries") or 0)

            if active_order:
                order_number = active_order.get("order_id") or active_order.get("id") or "current order"
                status = active_order.get("status", "In progress")
                items.append(
                    {
                        "icon": "fa-solid fa-motorcycle",
                        "tone": "warning",
                        "title": "Active delivery in progress",
                        "message": f"Order {order_number} is currently marked as {status.lower()}.",
                        "href": reverse("active_orders"),
                    }
                )

            if pending_pickups:
                items.append(
                    {
                        "icon": "fa-solid fa-box-open",
                        "tone": "primary",
                        "title": "Pickup queue waiting",
                        "message": f"You have {pending_pickups} pickup{'s' if pending_pickups != 1 else ''} waiting for action.",
                        "href": reverse("available_orders"),
                    }
                )

            if today_deliveries:
                items.append(
                    {
                        "icon": "fa-solid fa-circle-check",
                        "tone": "success",
                        "title": "Solid work today",
                        "message": f"You have already completed {today_deliveries} deliveries today.",
                        "href": reverse("delivery_history"),
                    }
                )

            approval_status = (partner.get("approval_status") or "").lower()
            if approval_status and approval_status != "approved":
                items.append(
                    {
                        "icon": "fa-solid fa-id-card",
                        "tone": "danger",
                        "title": "Account review pending",
                        "message": f"Your partner account status is {partner.get('approval_status')}.",
                        "href": reverse("delivery_profile"),
                    }
                )
        except requests.RequestException:
            return fallback

        items = items[:5]
        return {
            "enabled": True,
            "count": len(items),
            "items": items,
            "empty_title": "No delivery alerts",
            "empty_text": "Pickup updates and active delivery reminders will appear here.",
        }

    return _cache_notifications(request, "delivery_notifications_cache", builder, fallback)
