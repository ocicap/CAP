"""Read local text documents into the same page-aware session as PDFs."""
from pathlib import Path
import re
from xml.etree import ElementTree
from zipfile import ZipFile, BadZipFile

FORMATS = {".txt", ".md", ".csv", ".tsv", ".json", ".log", ".py", ".html", ".xml", ".yaml", ".yml", ".docx"}


def open_document(text, reader, fa):
    match = re.fullmatch(r'(?:open|read|باز کن|بخوان)\s+["“]?(.+?\.\w{1,8})["”]?(?: and read(?: it)?)?[.!؟]?', text, re.I)
    if not match:
        return None
    name = Path(match[1]).expanduser()
    if name.suffix.lower() not in FORMATS:
        return None
    candidates = {p.resolve() for base in (Path.cwd(), Path.home(), Path.home()/"Downloads", Path.home()/"Documents")
                  if (p := base/name).is_file()}
    if len(candidates) != 1:
        return "مسیر دقیق فایل را بگو." if fa else "Give me the full file path."
    path = candidates.pop()
    try:
        if path.stat().st_size > 8_000_000:
            raise ValueError
        if path.suffix.lower() == ".docx":
            with ZipFile(path) as archive:
                item = archive.getinfo("word/document.xml")
                if item.file_size > 8_000_000:
                    raise ValueError
                doc = ElementTree.fromstring(archive.read(item))
                contents = "\n".join(n.text for n in doc.iter() if n.tag.endswith("}t") and n.text)
        else:
            contents = path.read_text(encoding="utf-8-sig")
        if not contents.strip():
            raise ValueError
    except (OSError, ValueError, BadZipFile, KeyError, ElementTree.ParseError):
        return "این فایل قابل خواندن نیست." if fa else "I couldn't extract text from that file."
    reader.path = path
    reader.pages = [contents[i:i+3500] for i in range(0,len(contents),3500)]
    reader.last_page = reader.read_page = reader.read_offset = 0
    return reader.read_next(fa)
