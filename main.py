from services.parking import get_parking_info
from database.streets import search_streets
from datetime import datetime, timedelta
from dbm import error

import requests
from fastapi import FastAPI, Request, Form, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

app = FastAPI()
templates = Jinja2Templates(directory="templates")

app.mount("/static", StaticFiles(directory="static"), name="static")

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
    

@app.get("/api/street")
def get_street(street: str):

    street_info = get_street_info(street)

    if street_info is None:
        raise HTTPException(
            status_code=404,
            detail="Gatan hittades inte"
        )

    weekday_map = {
        "måndag": 1,
        "tisdag": 2,
        "onsdag": 3,
        "torsdag": 4,
        "fredag": 5
    }

    all_segments = []

    for feature in street_info["all_features"]:

        props = feature["properties"]

        weekday = props["START_WEEKDAY"].lower()
        cleaning_day = weekday_map[weekday]

        start_hour = props["START_TIME"] // 100
        end_hour = props["END_TIME"] // 100

        parking_info = get_parking_info(
            cleaning_day,
            start_hour,
            end_hour
        )

        parking_info["weekday"] = weekday
        parking_info["start_hour"] = start_hour
        parking_info["end_hour"] = end_hour

        parking_info["coordinates"] = [
            [coord[1], coord[0]]
            for coord in feature["geometry"]["coordinates"]
        ]

        all_segments.append(parking_info)

    return {
        "street": street,
        "segments": all_segments
    }

@app.get("/api/parking")
def parking_test(
    cleaning_day: int,
    start_hour: int,
    end_hour: int
):

    result = get_parking_info(
        cleaning_day,
        start_hour,
        end_hour
    )

    return result

@app.get("/", response_class=HTMLResponse)
def home(request: Request):

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"result": None}
    )

@app.post("/")
def search_street(request: Request, street: str = Form()):

    street = street.strip()

    if not street:
        result = None
    else:
        try:
            street_data = get_street(street)
        
        except HTTPException as error:
            street_data = None

            if error.status_code == 404:
                message = "Gatan hittades inte. Kontrollera stavningen."

            elif error.status_code == 503:
                message = "Parkeringstjänsten är tillfälligt otillgänglig."

            elif error.status_code == 502:
                message = "Kunde inte hämta tillförlitlig parkeringsinformation."

            else:
                message = "Ett fel uppstod. Försök igen."

            result = {
                "street": street,
                "status": message,
                "status_class": "error",
                "all_segments": [],
                "rules": []
            }

        else:
            segments = street_data["segments"]

            result = {
                "street": street,
                "all_segments": segments,
                "rules": []
            }

            statuses = {
                segment["status_class"]
                for segment in segments
            }

            if "red" in statuses:
                result["status"] = "⚠️ Parkeringsförbud på delar av gatan"
                result["status_class"] = "orange"

            elif "orange" in statuses:
                result["status"] = "🟠 Städning närmar sig"
                result["status_class"] = "orange"

            else:
                result["status"] = "🟢 Parkering tillåten"
                result["status_class"] = "green"

            seen_rules = set()

            for segment in segments:
                rule = (
                    segment["weekday"],
                    segment["start_hour"],
                    segment["end_hour"]
                )

                if rule not in seen_rules:
                    seen_rules.add(rule)

                    result["rules"].append({
                        "weekday": segment["weekday"],
                        "start_hour": segment["start_hour"],
                        "end_hour": segment["end_hour"],
                        "status_class": segment["status_class"]
                    })

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"result": result}
    )


@app.get("/autocomplete")
def autocomplete(q: str = ""):

    matches = search_streets(q)

    return matches