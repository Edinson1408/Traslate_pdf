import time
import fitz  # PyMuPDF
from deep_translator import GoogleTranslator
from requests.exceptions import RequestException

INPUT_PDF = "Martin_Kleppmann_Designing-Data-Intensive.pdf"
OUTPUT_PDF = "Martin_Kleppmann_Designing-Data-Intensive-S.pdf"

SOURCE_LANG = "en"
TARGET_LANG = "es"

MAX_RETRIES = 4
RETRY_WAIT_SECONDS = 2
REQUEST_PAUSE_SECONDS = 0.25  # pausa entre traducciones para evitar bloqueos


def safe_translate(translator: GoogleTranslator, text: str) -> str:
    text = (text or "").strip()
    if not text:
        return text

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            return translator.translate(text)
        except RequestException as e:
            if attempt == MAX_RETRIES:
                print(f"[WARN] Falló traducción tras {MAX_RETRIES} intentos: {e}")
                return text  # fallback al original
            time.sleep(RETRY_WAIT_SECONDS)
        except Exception as e:
            # Cubre errores inesperados del proveedor
            if attempt == MAX_RETRIES:
                print(f"[WARN] Error inesperado al traducir: {e}")
                return text
            time.sleep(RETRY_WAIT_SECONDS)


def main():
    translator = GoogleTranslator(source=SOURCE_LANG, target=TARGET_LANG)

    doc = fitz.open(INPUT_PDF)

    # Capa opcional para contenido traducido
    ocg_xref = doc.add_ocg("Spanish", on=True)

    textflags = fitz.TEXTFLAGS_BLOCKS

    total_blocks = 0
    translated_blocks = 0

    for page_num, page in enumerate(doc, start=1):
        blocks = page.get_text("blocks", flags=textflags)

        for block in blocks:
            # Formato típico: (x0, y0, x1, y1, "texto", block_no, block_type)
            x0, y0, x1, y1, text = block[:5]
            text = (text or "").strip()

            if not text:
                continue

            total_blocks += 1
            translated_text = safe_translate(translator, text)

            # Inserta traducción en misma zona (ajusta font/size según tu PDF)
            rect = fitz.Rect(x0, y0, x1, y1)
            page.insert_textbox(
                rect,
                translated_text,
                fontsize=10,
                fontname="helv",
                color=(0, 0, 0),
                overlay=True,
                oc=ocg_xref,
            )

            translated_blocks += 1
            time.sleep(REQUEST_PAUSE_SECONDS)

        print(f"Página {page_num}: procesada")

    doc.save(OUTPUT_PDF, garbage=4, deflate=True)
    doc.close()

    print(f"\nListo. Bloques totales: {total_blocks}, traducidos: {translated_blocks}")
    print(f"Archivo generado: {OUTPUT_PDF}")


if __name__ == "__main__":
    main()