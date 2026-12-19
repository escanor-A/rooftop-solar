# rooftop-solar

What a rooftop solar system in Egypt will actually produce over the next few days, in kilowatt-hours.

```bash
python solar.py --lat 30.06 --lon 31.25 --kwp 3 --days 7
```

```
3.0 kWp, tilt 25 degrees, azimuth 180 (south = 180), performance ratio 0.8

date              sun kWh/m2       kWh
2026-12-19              1.53      3.68
2026-12-20              1.54      3.71
2026-12-21              1.53      3.68
2026-12-22              1.54      3.71
2026-12-23              1.72      4.14
2026-12-24              1.87      4.48
2026-12-25              1.45      3.48

Total: 26.88 kWh over 7 days, 3.84 kWh a day on average
```

## The problem

Someone putting panels on a roof in Egypt is told a number in kilowatts: "3 kW will run your fridge and the air conditioner". But a kilowatt of panels is not a kilowatt-hour of electricity, and how many hours of real sun you get depends on the month, the tilt of the panels, and which way the roof faces. The difference between a good roof and a bad one is often the difference between a system that pays for itself and one that disappoints.

This tool turns a roof's orientation into the number that matters: kilowatt-hours per day, from the live irradiance forecast.

## What it does

- Fetches **global tilted irradiance** for your coordinate, tilt and azimuth from Open-Meteo: the sun's power arriving on your panel surface, hour by hour, in W/m².
- Adds the hours into kWh per square metre per day.
- Multiplies by the system size and a performance ratio to get delivered kWh.
- With `--price`, values the output in pounds.

```bash
python solar.py --lat 30.06 --lon 31.25 --kwp 3 --tilt 25 --azimuth 180 --price 2.35
```

The price is yours to supply. The residential price per kWh in Egypt depends on your consumption tier, so the tool does not carry a tariff table and does not guess one. In the example above 2.35 EGP is just a number to show the arithmetic.

## Where the numbers come from

**Irradiance**: the [Open-Meteo forecast API](https://open-meteo.com/en/docs), variable `global_tilted_irradiance`, with `tilt` and `azimuth` parameters. Open-Meteo computes it from the solar position and the radiation forecast, so it already accounts for the panel's angle and direction rather than giving you flat-ground sunlight. Free, no key.

**Performance ratio** (default 0.8) is the share of the theoretical output that survives real conditions: heat, dust, wiring, inverter losses. 0.75 to 0.85 is the usual range for a small rooftop system; 0.8 is a starting point, not a measurement of your installation.

## The arithmetic

```
sun (kWh/m2/day) = sum of hourly W/m2 / 1000     # one hour of 1000 W/m2 is 1 kWh/m2
energy (kWh)     = sun (kWh/m2/day) * kWp * performance ratio
```

A 1 kWp system produces 1 kW at the standard test condition of 1000 W/m², so the day's kWh per square metre is effectively the number of full-sun hours, and the rest is multiplication.

## What this is not

- **Not a yearly yield.** It is a weather forecast for the next days. For an annual estimate use a long-term dataset such as PVGIS, which averages years of satellite irradiance.
- **Not a shading study.** A wall, a water tank or the neighbour's building can halve a roof's output, and this tool cannot see any of them.
- **Not an electrical design.** Inverter sizing, string voltage, cable losses and battery round-trip efficiency are all outside it.
- **Not a quote.** It says what the panels would produce, not what an installer will charge.

## Run it

Python 3.8 or newer, no packages.

```bash
git clone https://github.com/escanor-A/rooftop-solar.git
cd rooftop-solar
python solar.py --lat 30.06 --lon 31.25 --kwp 3
python solar.py --lat 29.31 --lon 30.84 --kwp 5 --tilt 20 --days 10 --pr 0.75
python solar.py --lat 30.06 --lon 31.25 --kwp 3 --json
```

`--tilt` is the panel angle from the ground, `--azimuth` is the compass direction with 180 as due south, which is the usual choice in Egypt.

## Tests

```bash
python -m unittest -v test_solar
```

The tests cover the hourly sum, a realistic day, the size scaling, the performance ratio, and the rejected inputs. They need no network.

## Layout

```
solar.py        fetch tilted irradiance, sum it, scale it to a system
test_solar.py   unit tests for the solar maths
```

## Licence

MIT.
