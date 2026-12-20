"""화면 흐름 동일성 테스트: 화면 카드·히스토그램 평균선·권장 문구·저장 기록이 같은 값인지."""
import numpy as np
import pytest

tk = pytest.importorskip("tkinter")
import Vision_Cal  # noqa: E402
from src.core import brightness as bc  # noqa: E402


@pytest.fixture(scope="module")
def tk_root():
    try:
        root = tk.Tk()
    except tk.TclError as e:
        pytest.skip(f"화면 없음: {e}")
    root.withdraw()
    yield root
    root.destroy()


@pytest.fixture
def app(monkeypatch, tk_root):
    for name in ("showinfo", "showerror", "askyesno"):
        monkeypatch.setattr(Vision_Cal.messagebox, name, lambda *a, **k: True)
    root = tk.Toplevel(tk_root)
    root.withdraw()
    a = Vision_Cal.명도측정프로그램(root)
    # 왼쪽 위(기준 영역 포함)는 어둡고 나머지는 밝은 영상: 전체 평균 ≠ ROI 평균
    img = np.full((400, 500, 3), 220, dtype=np.uint8)
    img[100:300, 70:400] = 60
    a.image = img
    a.display_image()
    a.scale_factor = 1.0
    a.zoom_factor = 1.0
    yield a
    root.destroy()


def _recommend_text(a):
    return a.recommend_text.get("1.0", tk.END)


def test_full_then_preset_saves_roi(app):
    app.analyze_full_image()
    full_avg = app.current_analysis['stats']['avg_brightness']

    app.preset_combo.current(1)
    app.on_preset_selected(None)
    roi = app.current_analysis
    assert roi['scope'] == bc.SCOPE_ROI
    roi_avg = roi['stats']['avg_brightness']
    assert roi_avg != pytest.approx(full_avg)

    # 화면: 머리말은 선택 영역, 카드 = ROI 평균
    assert _recommend_text(app).startswith("[선택 영역 분석 결과]")
    assert app.brightness_label.cget("text") == f"{roi_avg:.2f} / 255"

    app.save_measurement()
    m = app.measurements[-1]
    assert m["이미지명"] == "선택 영역"
    assert m["영역"] == app.region_label.cget("text") == "(70, 100) - (400, 300)"
    assert m["평균명도"] == roi_avg
    assert f"{m['평균명도']:.2f}" in app.brightness_label.cget("text")


def test_histogram_mean_line_equals_card(app):
    app.analyze_full_image()
    mean_line = app.ax.lines[1].get_xdata()[0]
    assert mean_line == app.current_analysis['stats']['avg_brightness']
    assert app.full_brightness_label.cget("text") == f"{mean_line:.2f} / 255"


def test_slider_change_updates_recommendation_and_record(app):
    app.analyze_full_image()
    app.light_strength_var.set(0.40)
    assert "0.40에서" in _recommend_text(app)
    app.save_measurement()
    m = app.measurements[-1]
    assert m["LightStrengthGain"] == "0.40"
    assert "0.40에서" in m["권장조정값"]


def test_invalid_drag_clears_result(app):
    app.analyze_full_image()
    # 넓이 0 드래그(클릭)
    app.start_x = app.end_x = 50
    app.start_y = app.end_y = 50
    app.calculate_brightness()
    assert app.current_analysis is None
    assert _recommend_text(app).strip() == bc.no_verdict_text(bc.REASON_EMPTY_REGION)
    # 판정 없음 문구는 GREY (DESIGN_GUIDE 5.1)
    assert "no_verdict" in app.recommend_text.tag_names("1.0")
    assert app.recommend_text.tag_cget("no_verdict", "foreground") == bc.NO_VERDICT_COLOR == "#6c7086"
    assert app.brightness_label.cget("text") == "—"
    app.save_measurement()
    assert app.measurements == []
