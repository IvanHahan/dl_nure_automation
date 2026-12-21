from nure_dl.service import safe_filename, safe_name


def test_safe_filename_keeps_extension_when_truncating() -> None:
    long_name = (
        "ЗВІТ з лабораторної роботи №4 з дисципліни "
        "«Технології проєктування комп'ютерних систем» "
        "Виконав_ ст. гр. КІУКІ-24-3 Суліменко Раміль.docx"
    )
    out = safe_filename(long_name)
    assert out.endswith(".docx")
    assert len(out) <= 120


def test_safe_name_still_truncates_without_extension_bias() -> None:
    assert len(safe_name("a" * 200)) == 120
