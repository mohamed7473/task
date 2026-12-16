
import requests

url = "https://en.wikipedia.org/w/api.php"

params = {
    "action": "query",
    "list": "search",
    "srsearch": "dosa",
    "format": "json"
}

headers = {
    "User-Agent": "TiffinShopResearch/1.0 (educational Python project)"
}

try:
    response = requests.get(
        url,
        params=params,
        headers=headers,
        timeout=20
    )

    print("Status code:", response.status_code)

    response.raise_for_status()

    data = response.json()

    results = data["query"]["search"]

    if results:
        print("Wikipedia result:", results[0]["title"])
    else:
        print("No results found.")

except requests.exceptions.HTTPError as e:
    print("HTTP error:", e)
    print("Server response:", response.text[:500])

except requests.exceptions.RequestException as e:
    print("Request error:", e)

except (KeyError, ValueError) as e:
    print("Response parsing error:", e)
