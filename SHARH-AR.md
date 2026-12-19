# شرح بالعامية المصرية

## المشكلة ببساطة

اللي بيركب ألواح شمسية على السطح بيتقاله رقم بالكيلوواط: "3 كيلو هتشغل التلاجة والتكييف". بس الكيلوواط ده **قدرة** مش **طاقة**، والطاقة اللي هتطلعها فعلًا بتعتمد على الشهر، وزاوية الألواح، والسطح بيبص على فين. الفرق بين سطح كويس وسطح وحش هو غالبًا الفرق بين نظام بيدفع تمنه ونظام بيخيّب الظن.

الأداة دي بتحوّل اتجاه السطح لرقم مفيد: كيلوواط ساعة في اليوم، من توقعات الإشعاع الشمسي الحقيقية.

## من فين الأرقام

- **الإشعاع**: من [Open-Meteo](https://open-meteo.com/en/docs)، متغير `global_tilted_irradiance` مع `tilt` و`azimuth`. يعني الإشعاع اللي واصل **لسطح اللوح** بزاويته واتجاهه، مش إشعاع أرض مستوية. مجاني ومش محتاج key.
- **performance ratio** (افتراضي 0.8): نسبة اللي بيفضل من الناتج النظري بعد الحرارة والتراب والكابلات وفقد الإنفرتر. المدى المعتاد لنظام صغير 0.75 لـ 0.85، والـ 0.8 نقطة بداية مش قياس لتركيبك.
- **السعر** (`--price`): إنت اللي بتبعته. سعر الكيلوواط ساعة في مصر بيختلف حسب شريحة استهلاكك، فالأداة مش شايلة جدول تعريفة ومش بتخمّن واحد.

## الحسبة (قبل الكود)

```
الشمس (كيلوواط ساعة/م²/يوم) = مجموع القراءات بالساعة ÷ 1000
الطاقة (كيلوواط ساعة) = الشمس × حجم النظام (kWp) × performance ratio
```

ليه؟ لأن النظام 1 kWp بيدي 1 كيلوواط عند **standard test condition** وهو 1000 وات لكل متر مربع. يعني كل 1000 وات/م² لمدة ساعة = 1 كيلوواط ساعة/م²، والباقي ضرب.

## `solar.py` سطر بسطر

### الاستيراد

```python
import argparse, json, urllib.parse, urllib.request

API = "https://api.open-meteo.com/v1/forecast"
```

- `urllib.parse.urlencode` بتبني الـ query string من dict، وده بيحمي من أخطاء تجميع الـ URL.
- مفيش أي مكتبة خارجية: الـ HTTP والـ JSON من الـ standard library.

### جلب الإشعاع ساعة بساعة

```python
def hourly_irradiance(lat, lon, days=7, tilt=25, azimuth=180):
    if not 0 <= tilt <= 90:
        raise ValueError("tilt must be between 0 and 90 degrees")
    if not 0 <= azimuth <= 360:
        raise ValueError("azimuth must be between 0 and 360 degrees")
    query = urllib.parse.urlencode({...})
    data = fetch_json("{}?{}".format(API, query))
    hourly = data["hourly"]
    by_day = {}
    for stamp, watts in zip(hourly["time"], hourly["global_tilted_irradiance"]):
        day = stamp.split("T")[0]
        by_day.setdefault(day, []).append(watts if watts is not None else 0.0)
    return sorted(by_day.items())
```

- الشروط في الأول: زاوية ميل من 0 لـ 90 واتجاه من 0 لـ 360. أي رقم بره المدى ده مالوش معنى فيزيائي.
- كل قراءة شكلها `"2026-12-19T13:00"`، فـ `split("T")[0]` بتاخد التاريخ بس، وبنجمّع قراءات كل يوم في list جوه **dict**.
- `watts if watts is not None else 0.0` مهمة: لو الـ API رجّع `null` لساعة معينة، بنعتبرها صفر بدل ما الحسبة كلها تقع.
- `sorted(by_day.items())` بترجع الأيام بالترتيب الزمني.

### تحويل القراءات لطاقة

```python
def sun_kwh_per_m2(watts_per_hour):
    return sum(watts_per_hour) / 1000.0
```

- كل قراءة هي **متوسط القدرة** خلال ساعة، فالقدرة × ساعة = وات ساعة. الجمع بيديك وات ساعة/م² في اليوم، والقسمة على 1000 تحوّلها كيلوواط ساعة/م².

### حجم النظام

```python
def system_kwh(sun_kwh, kwp, performance_ratio=0.8):
    if kwp <= 0:
        raise ValueError("system size must be positive")
    if not 0 < performance_ratio <= 1:
        raise ValueError("performance ratio must be between 0 and 1")
    return sun_kwh * kwp * performance_ratio
```

- الدالة **pure**: مدخلات أرقام، مخرجات رقم، مفيش شبكة ولا طباعة، وعلشان كده الـ tests بتختبرها في سطر.
- `0 < pr <= 1` لأن النسبة دي جزء من الواحد؛ 1.5 مستحيلة، وصفر معناها النظام مش بيدي حاجة.

### الـ CLI

```python
parser.add_argument("--kwp", type=float, required=True, help="system size in kilowatts peak")
parser.add_argument("--tilt", type=float, default=25, ...)
parser.add_argument("--azimuth", type=float, default=180, ...)
parser.add_argument("--pr", type=float, default=0.8, ...)
parser.add_argument("--price", type=float, metavar="EGP", ...)
```

- `--kwp` إجباري لأنه قلب السؤال؛ الباقي له قيم افتراضية معقولة لمصر (ميل 25 درجة، جنوب).
- `--price` اختياري: لو موجود بيضيف القيمة بالجنيه، ولو مش موجود الأداة بتفضل صامتة عن الفلوس.

```python
    print("A forecast for the coming days, not a yearly yield. Shading, dust, inverter")
    print("limits and temperature losses are inside the performance ratio at best.")
```

- السطرين دول حد الأداة: دي **توقعات** لأيام جاية مش متوسط سنوي، والـ performance ratio بيغطي الفواقد بشكل تقريبي مش دقيق.

## الـ tests

`test_solar.py` بيختبر من غير إنترنت:

- 1000 وات لمدة ساعة = 1 كيلوواط ساعة/م².
- يوم واقعي: 6 ساعات على 800 وات = 4.8 كيلوواط ساعة/م².
- النظام: 1 kWp على 1 كيلوواط ساعة/م² بـ PR = 1 يطلع 1 كيلوواط ساعة.
- الحجم بيكبّر الناتج، والـ PR بيقلّله، والصفر أو 1.5 بيرفعوا `ValueError`.

## الفقرة اللي تقولها بصوت عالي

> اللي بيركب ألواح شمسية بيتقاله رقم بالكيلوواط، بس الكيلوواط قدرة مش طاقة، والطاقة الحقيقية بتعتمد على الشهر وزاوية اللوح والسطح بيبص على فين. الأداة دي بتجيب الإشعاع الشمسي الواقع على سطح اللوح بزاويته واتجاهه من Open-Meteo ساعة بساعة، وتجمعه لكيلوواط ساعة لكل متر مربع في اليوم، وتضربه في حجم النظام وفي performance ratio يغطي الحرارة والتراب والفواقد. وفيه اختبارات من غير إنترنت، والأداة بتقول صريح إنها توقعات لأيام جاية مش متوسط سنوي، وإنها مش دراسة تظليل ولا تصميم كهربائي.
