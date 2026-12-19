"""What a rooftop solar system in Egypt will produce over the next few days.

Irradiance comes from Open-Meteo's global tilted irradiance, which is the sun's
power on a panel at your tilt and direction, in watts per square metre, hour by
hour. That is the number a solar estimate needs and the one a weather forecast
does not give you.

    python solar.py --lat 30.06 --lon 31.25 --kwp 3
    python solar.py --lat 30.06 --lon 31.25 --kwp 3 --tilt 25 --days 5 --price 2.35
    python solar.py --lat 30.06 --lon 31.25 --kwp 3 --json
"""

import argparse
import json
import urllib.parse
import urllib.request

API = "https://api.open-meteo.com/v1/forecast"


def fetch_json(url, timeout=30):
    """GET a URL and return the decoded JSON body."""
    request = urllib.request.Request(url, headers={"User-Agent": "rooftop-solar"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.load(response)


def hourly_irradiance(lat, lon, days=7, tilt=25, azimuth=180):
    """Hourly global tilted irradiance in W/m2, grouped by date.

    Returns a list of (date, [watts per hour]) in local Cairo time.
    """
    if not 0 <= tilt <= 90:
        raise ValueError("tilt must be between 0 and 90 degrees")
    if not 0 <= azimuth <= 360:
        raise ValueError("azimuth must be between 0 and 360 degrees")

    query = urllib.parse.urlencode(
        {
            "latitude": lat,
            "longitude": lon,
            "hourly": "global_tilted_irradiance",
            "tilt": tilt,
            "azimuth": azimuth,
            "timezone": "Africa/Cairo",
            "forecast_days": days,
        }
    )
    data = fetch_json("{}?{}".format(API, query))
    hourly = data["hourly"]

    by_day = {}
    for stamp, watts in zip(hourly["time"], hourly["global_tilted_irradiance"]):
        day = stamp.split("T")[0]
        by_day.setdefault(day, []).append(watts if watts is not None else 0.0)
    return sorted(by_day.items())


def sun_kwh_per_m2(watts_per_hour):
    """Sum of hourly W/m2 over a day, as kWh per square metre.

    Each reading is the average power over one hour, so watts times one hour
    is watt-hours; dividing by 1000 gives kilowatt-hours.
    """
    return sum(watts_per_hour) / 1000.0


def system_kwh(sun_kwh, kwp, performance_ratio=0.8):
    """Energy a system of this size delivers, in kWh.

    A 1 kWp system produces 1 kW at the standard test condition of 1000 W/m2,
    so the day's kilowatt-hours per square metre are the hours of full sun.
    """
    if kwp <= 0:
        raise ValueError("system size must be positive")
    if not 0 < performance_ratio <= 1:
        raise ValueError("performance ratio must be between 0 and 1")
    return sun_kwh * kwp * performance_ratio


def main():
    parser = argparse.ArgumentParser(description="Rooftop solar output for the next few days.")
    parser.add_argument("--lat", type=float, required=True, help="latitude of the roof")
    parser.add_argument("--lon", type=float, required=True, help="longitude of the roof")
    parser.add_argument("--kwp", type=float, required=True, help="system size in kilowatts peak")
    parser.add_argument("--tilt", type=float, default=25, help="panel tilt in degrees (default 25)")
    parser.add_argument("--azimuth", type=float, default=180, help="180 is south (default 180)")
    parser.add_argument("--days", type=int, default=7, help="days ahead, 1 to 16 (default 7)")
    parser.add_argument("--pr", type=float, default=0.8, help="performance ratio (default 0.8)")
    parser.add_argument("--price", type=float, metavar="EGP", help="your price per kWh, to value the output")
    parser.add_argument("--json", action="store_true", help="print the result as JSON")
    args = parser.parse_args()

    if not 1 <= args.days <= 16:
        raise SystemExit("--days must be between 1 and 16")

    rows = []
    for day, watts in hourly_irradiance(args.lat, args.lon, args.days, args.tilt, args.azimuth):
        sun = sun_kwh_per_m2(watts)
        kwh = system_kwh(sun, args.kwp, args.pr)
        rows.append({"date": day, "sun_kwh_per_m2": round(sun, 2), "kwh": round(kwh, 2)})

    total = round(sum(row["kwh"] for row in rows), 2)
    average = round(total / len(rows), 2) if rows else 0.0
    result = {
        "latitude": args.lat,
        "longitude": args.lon,
        "kwp": args.kwp,
        "tilt": args.tilt,
        "azimuth": args.azimuth,
        "performance_ratio": args.pr,
        "days": rows,
        "total_kwh": total,
        "average_kwh_per_day": average,
    }
    if args.price:
        result["price_per_kwh"] = args.price
        result["total_value_egp"] = round(total * args.price, 2)
        result["monthly_value_egp"] = round(average * args.price * 30, 2)

    if args.json:
        print(json.dumps(result, indent=2))
        return

    print("{} kWp, tilt {} degrees, azimuth {} (south = 180), performance ratio {}".format(
        args.kwp, args.tilt, args.azimuth, args.pr))
    print()
    print("{:<12}{:>16}{:>10}".format("date", "sun kWh/m2", "kWh"))
    for row in rows:
        print("{:<12}{:>16.2f}{:>10.2f}".format(row["date"], row["sun_kwh_per_m2"], row["kwh"]))
    print()
    print("Total: {:.2f} kWh over {} days, {:.2f} kWh a day on average".format(total, len(rows), average))
    if args.price:
        print("At {} EGP per kWh: {:.2f} EGP for these days, about {:.2f} EGP a month at this rate".format(
            args.price, result["total_value_egp"], result["monthly_value_egp"]))
    print()
    print("A forecast for the coming days, not a yearly yield. Shading, dust, inverter")
    print("limits and temperature losses are inside the performance ratio at best.")


if __name__ == "__main__":
    main()
