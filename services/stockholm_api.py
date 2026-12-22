import requests
from fastapi import HTTPException

def get_street_info(street_name):

    url = (
        "https://openparking.stockholm.se/"
        "LTF-Tolken/v1/servicedagar/street/"
        f"{street_name}"
    )

    try:
        response = requests.get(
            url,
            params={"outputFormat": "json"},
            timeout=10
        )

        response.raise_for_status()

        data = response.json()

    except requests.exceptions.HTTPError:
        raise HTTPException(
            status_code=502,
            detail="Fel vid hämtning av parkeringsinformation"
        )

    except (
        requests.exceptions.Timeout,
        requests.exceptions.ConnectionError
    ):
        raise HTTPException(
            status_code=503,
            detail="Parkeringstjänsten är tillfälligt otillgänglig"
        )

    except requests.exceptions.RequestException:
        raise HTTPException(
            status_code=502,
            detail="Kunde inte hämta parkeringsinformation"
        )

    except ValueError:
        raise HTTPException(
            status_code=502,
            detail="Ogiltigt svar från parkeringstjänsten"
        )

    if not isinstance(data, dict) or not isinstance(
        data.get("features"), list
    ):
        raise HTTPException(
            status_code=502,
            detail="Parkeringstjänsten skickade felaktig data"
        )

    if not data["features"]:
        return None

    feature = data["features"][0]

    return {
        "properties": feature["properties"],
        "coordinates": feature["geometry"]["coordinates"],
        "all_features": data["features"]
    }