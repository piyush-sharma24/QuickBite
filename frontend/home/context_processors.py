import requests
from django.conf import settings

BASE_URL = settings.BASE_URL

def cart_count(request):

    count = 0

    user_id = request.session.get("user_id")

    if user_id:

        try:

            response = requests.get(
                f"{BASE_URL}/cart/count/{user_id}"
            )

            if response.status_code == 200:
                count = response.json().get("count", 0)

        except Exception:
            pass

    return {
        "cart_count": count
    }
