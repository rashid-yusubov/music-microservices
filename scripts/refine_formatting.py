import docx
from docx import Document


def main():
    doc_path = r"C:\РТУ МИРЭА\4 КУРС\7 СЕМЕСТР\Микросервисная архитектура\Практическая работа №6\ПР5-8_ИКБО-63-23_ЮсубовРХ.docx"
    doc = Document(doc_path)

    # 1. Находим "ПРАКТИЧЕСКАЯ РАБОТА №5" и ставим page_break_before
    p5_idx = None
    for i, p in enumerate(doc.paragraphs):
        if "ПРАКТИЧЕСКАЯ РАБОТА №5" in p.text.upper():
            p5_idx = i
            p.paragraph_format.page_break_before = True
            break
    print("Set page_break_before on ПРАКТИЧЕСКАЯ РАБОТА №5 at index:", p5_idx)

    # 2. Находим "ЗАКЛЮЧЕНИЕ" и ставим page_break_before
    for p in doc.paragraphs:
        if p.text.strip() == "ЗАКЛЮЧЕНИЕ":
            p.paragraph_format.page_break_before = True
            print("Set page_break_before on ЗАКЛЮЧЕНИЕ")
            break

    # 3. Удаляем пустые параграфы между концом введения и ПР5
    # Конец введения — это параграф со словом "микросервисов."
    intro_end_idx = None
    for i in range(p5_idx - 1, -1, -1):
        if "микросервисов." in doc.paragraphs[i].text:
            intro_end_idx = i
            break
    print("Intro end index:", intro_end_idx)

    if intro_end_idx is not None and p5_idx is not None:
        to_remove = []
        for i in range(intro_end_idx + 1, p5_idx):
            if not doc.paragraphs[i].text.strip():
                to_remove.append(doc.paragraphs[i])
        print("Removing empty paragraphs count:", len(to_remove))
        for p in to_remove:
            p._element.getparent().remove(p._element)

    doc.save(doc_path)
    print("Refinement completed successfully!")


if __name__ == "__main__":
    main()
