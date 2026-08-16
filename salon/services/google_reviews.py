import requests
from django.conf import settings

FIND_PLACE_URL = "https://maps.googleapis.com/maps/api/place/findplacefromtext/json"
PLACE_DETAILS_URL = "https://maps.googleapis.com/maps/api/place/details/json"


class GoogleReviewsError(RuntimeError):
    pass


def _resolve_place_id(api_key):
    if settings.GOOGLE_PLACE_ID:
        return settings.GOOGLE_PLACE_ID

    params = {
        "input": settings.GOOGLE_PLACE_QUERY,
        "inputtype": "textquery",
        "fields": "place_id",
        "key": api_key,
    }
    response = requests.get(FIND_PLACE_URL, params=params, timeout=20)
    response.raise_for_status()
    payload = response.json()

    candidates = payload.get("candidates", [])
    if not candidates:
        return ""
    return candidates[0].get("place_id", "")


def fetch_google_reviews(max_reviews=20):
    api_key = settings.GOOGLE_PLACES_API_KEY
    if not api_key:
        raise GoogleReviewsError("GOOGLE_PLACES_API_KEY is missing.")

    place_id = _resolve_place_id(api_key)
    if not place_id:
        raise GoogleReviewsError("Could not resolve place id. Set GOOGLE_PLACE_ID in environment.")

    params = {
        "place_id": place_id,
        "fields": "name,rating,user_ratings_total,reviews,url",
        "reviews_sort": "newest",
        "key": api_key,
    }
    response = requests.get(PLACE_DETAILS_URL, params=params, timeout=20)
    response.raise_for_status()
    payload = response.json()

    status = payload.get("status")
    if status != "OK":
        message = payload.get("error_message", "Unknown Google Places API error")
        raise GoogleReviewsError(f"Google Places API error: {status}. {message}")

    raw_reviews = payload.get("result", {}).get("reviews", [])[:max_reviews]
    reviews = []
    for review in raw_reviews:
        reviews.append(
            {
                "author_name": review.get("author_name", "Anonymous"),
                "author_profile_url": review.get("author_url", ""),
                "profile_photo_url": review.get("profile_photo_url", ""),
                "rating": review.get("rating", 5),
                "text": review.get("text", ""),
                "relative_time_description": review.get("relative_time_description", ""),
            }
        )

    return {
        "place_id": place_id,
        "place_url": payload.get("result", {}).get("url", ""),
        "reviews": reviews,
    }
