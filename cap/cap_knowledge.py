"""Small bilingual reference shelf for the desktop, available before model setup."""

import re
from random import choice


# Match a whole question so mentioning a topic in an unrelated request never
# diverts a command (e.g. "open my Doctor Strange review").
_ENTRIES = (
    (
        r"(?:how (?:did|does) (?:marvel.s )?(?:dr|doctor) strange (?:from marvel )?(?:get|gain|learn) (?:his )?(?:powers?|magic)|دکتر استرنج (?:چطور|چگونه) قدرتش را (?:به دست آورد|گرفت))",
        "In the 2016 film, Stephen Strange injures his hands in a car crash. Searching for a cure takes him to Kamar-Taj, where the Ancient One trains him in the mystic arts. The sling ring helps him open portals, but the magic takes study and practice. Even the cape shows up after class.",
        "در فیلم سال ۲۰۱۶، دست‌های استیون استرنج در تصادف آسیب می‌بیند. او در جست‌وجوی درمان به کامارتاج می‌رسد و آنجا زیر نظر استاد کهن هنرهای عرفانی را یاد می‌گیرد. حلقه در باز کردن دروازه‌ها کمکش می‌کند، اما جادو را با تمرین یاد می‌گیرد.",
    ),
    (
        r"what is (?:a )?leitmotif|لایت موتیف چیست",
        "A leitmotif is a recurring musical idea tied to a character, place, or idea. A film composer can change its instruments or harmony as the story changes. Listen for whose presence you sense before they appear.",
        "لایت‌موتیف یک ایدهٔ موسیقایی تکرارشونده است که با شخصیت، مکان یا مفهومی پیوند دارد. آهنگساز می‌تواند با تغییر سازها یا هارمونی همان ایده، تغییر داستان را به گوش ما برساند.",
    ),
    (
        r"what is (?:the difference between )?a cover(?: song| and a remix)?|فرق کاور و ریمیکس چیست",
        "A cover is a new performance of an existing song. A remix typically reworks material from an existing recording. Same composition, two different ways to make it your own.",
        "کاور اجرای تازه‌ای از یک ترانه است. در ریمیکس معمولاً از صدای ضبط‌شدهٔ قبلی استفاده می‌کنند و تنظیم یا ترکیب آن را تغییر می‌دهند.",
    ),
    (
        r"(?:what is frankenstein about|فرانکنشتاین درباره چیست)",
        "Mary Shelley’s Frankenstein follows Victor Frankenstein, who brings a living being into the world and abandons him. The creature gets to tell his side. Pay attention to who is telling each part before you decide whom to trust.",
        "در رمان فرانکنشتاین اثر مری شلی، ویکتور موجودی زنده می‌آفریند و بعد رهایش می‌کند. خود آن موجود هم داستانش را تعریف می‌کند. موقع خواندن دقت کن که هر بخش را چه کسی روایت می‌کند.",
    ),
    (
        r"what is progressive overload|اضافه بار تدریجی چیست",
        "Progressive overload means gradually increasing what your muscles have to do as you adapt. If you can complete your usual sets with steady form, adding a repetition is one way to progress. A heavier weight is only one option.",
        "اضافه‌بار تدریجی یعنی هم‌زمان با سازگار شدن بدن، فشار تمرین را کم‌کم بیشتر کنی. وقتی ست‌ها را با فرم مناسب انجام می‌دهی، یک تکرار بیشتر هم می‌تواند پیشرفت باشد.",
    ),
    (
        r"what is sleep hygiene|بهداشت خواب چیست",
        "Sleep hygiene means habits that support regular sleep. A consistent wake time and a dark, quiet bedroom are good places to start. Try changing one habit at a time so you can tell what helps.",
        "بهداشت خواب یعنی عادت‌هایی که به خواب منظم کمک می‌کنند. ساعت بیداری ثابت و اتاق تاریک و آرام نقطهٔ شروع خوبی هستند.",
    ),
    (
        r"(?:what are (?:the )?signs of (?:a )?stroke|علائم سکته مغزی چیست)",
        "Sudden face drooping, weakness in one arm, or trouble speaking can signal a stroke. If this is happening now, call your local emergency number immediately, even if the symptoms go away. Note when the person was last known to be well.",
        "افتادگی ناگهانی صورت، ضعف یک دست یا مشکل ناگهانی در گفتار می‌تواند نشانهٔ سکتهٔ مغزی باشد. اگر الان چنین اتفاقی افتاده، فوراً با اورژانس محلی تماس بگیر، حتی اگر علائم برطرف شوند. آخرین زمانی را که فرد بدون این علائم بود یادداشت کن.",
    ),
)

_JOKES = (
    ("My bookmark filed for overtime. Apparently one more chapter is never one.",
     "نشانک کتابم اضافه‌کاری می‌خواهد. می‌گوید این «فقط یک فصل دیگر» هیچ‌وقت یک فصل نیست."),
    ("My alarm clock joined a band. Finally, someone actually wants an encore.",
     "ساعت زنگ‌دارم عضو یک گروه موسیقی شد. بالاخره یکی پیدا شد که ازش اجرای دوباره بخواهد."),
)


def joke_requested(text: str) -> bool:
    return text.casefold().strip().rstrip(".!?؟") in {
        "tell me a joke", "got a joke", "یه جوک بگو", "یک جوک بگو",
    }


def answer(text: str, persian: bool) -> str | None:
    query = " ".join(re.sub(r"[.,!?؟،‌-]+", " ", text.casefold()).split())
    if joke_requested(query):
        return choice(_JOKES)[int(persian)]
    for pattern, english, farsi in _ENTRIES:
        if re.fullmatch(pattern, query):
            return farsi if persian else english
    return None
