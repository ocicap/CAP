"""Long-form spoken world history. Topics are supplied by the listener."""

import re
from collections.abc import Callable, Iterator

# The explicit prefixes work for unfamiliar topics without an entity catalogue.
_HISTORY = re.compile(
    r"^(?:cap[,،]?\s+|کپ[،,]?\s+)?(?:"
    r"(?:world history|history mode|history lesson|درس تاریخ|تاریخ جهان)\s*[:،,ـ-]?\s+.+|"
    r"(?:(?:please |can you )?(?:give me |gimme |tell me |explain |walk me through )"
    r"(?:(?:a |an )?(?:detailed )?(?:summary|summery|account|overview) (?:about |of )?)?)?"
    r"(?:the history of|the historical background of|(?:a |the )?biography of|who was|who were)\s+.+|"
    r"(?:.*?)(?:تاریخچه[ٔ‌ی]*|سرگذشت|زندگی[‌ ]?نامه[ٔ‌ی]*|تاریخِ?)\s+.+|"
    r".+\s+(?:که بود|چه کسی بود|کی بود)|"
    r"(?:.*(?:summary|summery|story|biography|tell me about|خلاصه|درباره|داستان).*)"
    r"(?:genghis|chinggis|changiz|چنگیز|empire|dynasty|revolution|civilization|caliphate|"
    r"renaissance|reformation|امپراتوری|انقلاب|تمدن|دودمان|رنسانس).*"
    r")$", re.I,
)
_COMMAND = re.compile(r"^(?:(?:cap|کپ)[،,]?\s+)?(?:open|play|search for|download|type|باز کن|پخش کن)\s", re.I)
_SHORT = re.compile(r"\b(?:quick|brief|short|one sentence|in a nutshell)\b|کوتاه|مختصر|در یک جمله", re.I)


def requested(text: str) -> bool:
    query = text.strip().rstrip(".!?؟")
    return not _COMMAND.match(query) and bool(_HISTORY.fullmatch(query))


def narrate(question: str, persian: bool, complete: Callable, brief: bool = False) -> Iterator[str]:
    language = "natural conversational Persian" if persian else "conversational English"
    style = (
        f"Speak in {language} as CAP, an engaging world historian. Respect the scope of the "
        "question, geography and period. Distinguish contemporary evidence, later stories "
        "and disputed claims. Never invent quotations, dates, anecdotes or citations. "
        "Use occasional topic-specific dry or dark wit about power, vanity or historical "
        "irony. Treat human suffering seriously. Use clean prose suitable for listening."
    )
    messages = [{"role": "system", "content": style}, {"role": "user", "content": question}]
    short = brief or bool(_SHORT.search(question))
    sections = (
        ["Give a short direct answer."]
        if short else [
            "Begin a continuous 1000-plus-word account. Set the scene and introduce the people, places and chronology.",
            "Tell the first well-attested episode in depth. Explain the stakes and what changed.",
            "Tell a second distinct episode in depth, including another perspective and its consequences.",
            "Trace the aftermath and legacy. For a biography explain the death and any genuine uncertainty.",
        ]
    )
    count = 0
    for instruction in sections:
        if not short:
            instruction += " Aim for 280 to 340 words in this installment. Continue without recapping."
        messages.append({"role": "user", "content": instruction})
        part = complete(messages).strip()
        if not part:
            raise ValueError("Empty history installment")
        count += len(part.split())
        yield part + "\n\n"
        messages.append({"role": "assistant", "content": part})
    # Smaller models often undershoot a requested length, especially in Persian.
    for _ in range(3):
        if short or count >= 1000:
            return
        messages.append({"role": "user", "content": (
            f"Add {max(180, 1080 - count)} words on an aspect still missing, such as everyday life, "
            "sources or regional consequences. Give concrete details and avoid repetition."
        )})
        part = complete(messages).strip()
        if not part:
            break
        count += len(part.split())
        yield part + "\n\n"
        messages.append({"role": "assistant", "content": part})
    if count < 1000:
        yield ("این روایت کوتاه‌تر از هزار واژه شد." if persian else
               "This account came in under a thousand words.")
