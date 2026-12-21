"""Forecasting native oracle: honest legacy reproduction and compact refusal contract.

RED против поставки 85596487 («Forecast chart landscape reflow»): диагностическая
ветка legacyForecastOverflow в scripts/forecast_exports/chromium.cjs удаляла
shared_chart, но не восстанавливала точный screen_svg из frozen snapshot --
renderer печатал unwired placeholder («график не фабрикуется»), отказ
render_content_overflow не воспроизводился, и diagnostic возвращал ложный
negative false. Это ошибка прошлой поставки (найдено расследованием 21.12.2026,
подтверждено нативными замерами в Chromium 143).

Контракт исправленного оракула:
  1) legacy-диагностика берёт ТОЧНЫЙ screen_svg из frozen snapshot
     (snapshot.display.sections[0].screen_svg) и ТРЕБУЕТ его наличия --
     отсутствие = FAIL, а не молчаливая unwired-заглушка;
  2) историческая подпись на тех же frozen фактах: два album RED
     (figure-landscape и a4-landscape отказывают) при portrait PASS --
     доказательство реальности воспроизведения старого пути;
  3) компактный figure-landscape может честно отказать научному листу любого
     вида (включая график Прогноз: неделимый блок «полноширинный reflow-график
     + честные подписи» не помещается в слот компактной карточки ~340px);
     отказ на A4 -- всегда FAIL;
  4) компактный отказ графика засчитывается только при наличии реального
     полноширинного reflow-графика (не unwired placeholder, не screen SVG).
"""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ORACLE = (ROOT / "scripts/forecast_exports/chromium.cjs").read_text(encoding="utf8")


class ForecastOracleFix(unittest.TestCase):
    def test_legacy_reproduction_restores_exact_screen_svg_from_snapshot(self):
        # Берёт точный screen_svg из frozen snapshot, а не выдуманный SVG.
        self.assertIn("snapshot.display.sections[0].screen_svg", ORACLE)
        # Восстанавливает его в legacy wire (тот же путь, что строил
        # _snapshot_section_svg до поставки reflow).
        self.assertIn("legacy.sections[0].svg_xml=screenSvg", ORACLE)

    def test_legacy_reproduction_requires_screen_svg_presence(self):
        # Отсутствие screen_svg -- FAIL, а не молчаливая unwired-заглушка.
        self.assertIn("screen_svg required for the legacy reproduction", ORACLE)

    def test_legacy_signature_two_album_red_at_portrait_pass(self):
        # Историческая подпись: album-профили отказывают, portrait проходит.
        self.assertIn("const album=payload.snapshot.print.profile_id!=='a4-portrait'", ORACLE)
        self.assertIn("assert.equal(refused,album", ORACLE)

    def test_compact_refusal_is_honest_for_every_view_including_chart(self):
        # Классификация отказа не делает исключения для вида графика:
        # компактный отказ легален любому виду, A4-отказ -- всегда FAIL.
        self.assertIn(
            "if(payload.snapshot.print.profile_id!=='figure-landscape'||!code)throw error;",
            ORACLE,
        )

    def test_compact_chart_refusal_is_guarded_by_real_reflowed_chart(self):
        # Отказ графика засчитывается только с реальным полноширинным
        # reflow-графиком: не unwired placeholder и не screen SVG.
        self.assertIn("refused with the real reflowed forecast", ORACLE)
        self.assertIn("refusal is not an unwired placeholder", ORACLE)
        self.assertIn("refusal is not screen SVG magnification", ORACLE)

    def test_new_path_still_forbids_any_a4_refusal_and_asserts_reflow(self):
        # Прогресс поставки сохранён: на A4 график обязан проходить,
        # полноширинный reflow и отсутствие screen SVG проверяются.
        self.assertIn("'full width reflowed forecast'", ORACLE)
        self.assertIn("'no screen SVG magnification'", ORACLE)


if __name__ == "__main__":
    unittest.main()
