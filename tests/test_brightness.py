"""순수 계산 테스트: 명도 통계, 권장값, 측정 기록."""
import numpy as np
import pytest

from src.core import brightness as bc


def _bgr(r, g, b, h=4, w=5):
    img = np.zeros((h, w, 3), dtype=np.uint8)
    img[:, :, 0] = b
    img[:, :, 1] = g
    img[:, :, 2] = r
    return img


def test_luminance_formula_bgr_order():
    stats = bc.calculate_image_stats(_bgr(200, 100, 50))
    expected = 0.299 * 200 + 0.587 * 100 + 0.114 * 50
    assert stats['avg_brightness'] == pytest.approx(expected)
    assert (stats['avg_r'], stats['avg_g'], stats['avg_b']) == (200.0, 100.0, 50.0)
    assert stats['std_brightness'] == pytest.approx(0.0)


def test_empty_roi_returns_none():
    assert bc.calculate_image_stats(np.zeros((0, 3, 3), dtype=np.uint8)) is None
    assert bc.calculate_image_stats(None) is None


def test_histogram_channel_is_unrounded_and_mean_matches_card():
    # 버림 변환이면 평균이 약 0.5 낮아지는 영상 (Y = 127.6 고정)
    rng = np.random.default_rng(0)
    img = rng.integers(0, 256, size=(40, 50, 3), dtype=np.uint8)
    stats = bc.calculate_image_stats(img)
    lum = stats['luminance_channel']
    assert lum.dtype.kind == 'f'
    # 히스토그램 평균선(=카드 평균) == 실수 명도 평균
    assert float(np.mean(lum)) == pytest.approx(stats['avg_brightness'])
    # 예전 uint8 버림 평균은 더 낮았다 (회귀 방지용 기록)
    assert np.mean(lum.astype(np.uint8)) < stats['avg_brightness'] - 0.3


def test_histogram_bins_unchanged_by_float_channel():
    rng = np.random.default_rng(1)
    img = rng.integers(0, 256, size=(30, 30, 3), dtype=np.uint8)
    lum = bc.calculate_image_stats(img)['luminance_channel']
    h_float, _ = np.histogram(lum.ravel(), 256, [0, 256])
    h_u8, _ = np.histogram(lum.astype(np.uint8).ravel(), 256, [0, 256])
    assert np.array_equal(h_float, h_u8)


@pytest.mark.parametrize("avg,status", [
    (118.0, 'ok'), (138.0, 'ok'), (128.0, 'ok'),
    (117.999, 'increase'), (138.001, 'decrease'),
])
def test_tolerance_boundaries(avg, status):
    assert bc.compute_recommendation(avg, 0.5)['status'] == status


def test_recommendation_values():
    dec = bc.compute_recommendation(158.0, 0.8)
    assert dec['adjustment'] == pytest.approx(30 / 255 * 0.8)
    assert dec['new_light_strength'] == pytest.approx(0.8 - 30 / 255 * 0.8)
    inc = bc.compute_recommendation(98.0, 0.95)  # 여유 0.05 → 최소 0.1
    assert inc['factor'] == pytest.approx(0.1)
    assert inc['new_light_strength'] == pytest.approx(min(1.0, 0.95 + 30 / 255 * 0.1))


def test_recommendation_lines_header_follows_scope():
    assert bc.recommendation_lines(150.0, 0.5, True)[0] == "[전체 이미지 분석 결과]"
    assert bc.recommendation_lines(150.0, 0.5, False)[0] == "[선택 영역 분석 결과]"


def test_measurement_uses_same_analysis_and_lsg():
    stats = bc.calculate_image_stats(_bgr(201, 150, 99))
    analysis = bc.make_analysis(stats, bc.SCOPE_ROI, "(70, 100) - (400, 300)")
    m = bc.build_measurement("2026-11-26 10:00:00", analysis, 0.73)
    # 평균명도는 반올림 전 실수, 판정(권장)에 쓴 값과 같다
    assert isinstance(m["평균명도"], float)
    assert m["평균명도"] == stats['avg_brightness']
    assert m["영역"] == "(70, 100) - (400, 300)"
    assert m["이미지명"] == "선택 영역"
    assert m["LightStrengthGain"] == "0.73"
    assert m["권장조정값"].split("\n") == bc.recommendation_lines(stats['avg_brightness'], 0.73, False)
    assert "0.73에서" in m["권장조정값"]


def test_measurement_full_scope():
    stats = bc.calculate_image_stats(_bgr(10, 10, 10))
    m = bc.build_measurement("t", bc.make_analysis(stats, bc.SCOPE_FULL, "ignored"), 0.5)
    assert (m["이미지명"], m["영역"]) == ("전체 이미지", "전체")


def test_format_cell():
    assert bc.format_cell(127.456) == "127.46"
    assert bc.format_cell("0.73") == "0.73"


def test_excel_mean_is_unrounded_number_with_format(tmp_path):
    from openpyxl import load_workbook
    stats = bc.calculate_image_stats(_bgr(201, 150, 99))
    m = bc.build_measurement("t", bc.make_analysis(stats, bc.SCOPE_FULL, ""), 0.5)
    path = bc.write_measurements_excel([m], str(tmp_path / "m.xlsx"))
    ws = load_workbook(path).active
    hdr = [c.value for c in ws[1]]
    cell = ws.cell(row=2, column=hdr.index("평균명도") + 1)
    assert cell.value == pytest.approx(stats['avg_brightness'], abs=1e-12)
    assert cell.number_format == "0.00"
