"""명도 계산·권장값·측정 기록 (화면 없이 쓰는 순수 계산).

화면 카드, 히스토그램 평균선, 권장 문구, 측정 기록(Excel·HTML)은 모두 이 모듈의
같은 분석 결과(``make_analysis``)에서 값을 가져간다. 반올림은 표시할 때만 한다.
"""

import numpy as np

TARGET_BRIGHTNESS = 128
TOLERANCE = 10

# 판정 없음 표기 (DESIGN_GUIDE 5.1): '— 판정 없음 | <이유>'
REASON_EMPTY_REGION = "선택 영역 넓이가 0입니다 (마우스로 끌어 영역을 지정하세요)"
# 판정 없음 글자색 GREY (DESIGN_GUIDE 2장 색 표·5.1)
NO_VERDICT_COLOR = "#6c7086"


def no_verdict_text(reason):
    return f"— 판정 없음 | {reason}"


SCOPE_FULL = "full"
SCOPE_ROI = "roi"


def calculate_image_stats(image_bgr):
    """BGR 배열(전체 또는 ROI)의 명도·색 통계. 값은 모두 반올림 전 실수."""
    if image_bgr is None or image_bgr.size == 0:
        return None

    b = image_bgr[:, :, 0].astype(float)
    g = image_bgr[:, :, 1].astype(float)
    r = image_bgr[:, :, 2].astype(float)
    # Y' = 0.299*R' + 0.587*G' + 0.114*B'
    luminance = 0.299 * r + 0.587 * g + 0.114 * b

    return {
        # 히스토그램도 이 실수 배열을 쓴다 (uint8 버림 변환 안 함)
        'luminance_channel': luminance,
        'avg_brightness': float(np.mean(luminance)),
        'std_brightness': float(np.std(luminance)),
        'min_brightness': float(np.min(luminance)),
        'max_brightness': float(np.max(luminance)),
        'avg_r': float(np.mean(r)),
        'avg_g': float(np.mean(g)),
        'avg_b': float(np.mean(b)),
    }


def format_rgb(stats):
    return f"R:{stats['avg_r']:.0f}, G:{stats['avg_g']:.0f}, B:{stats['avg_b']:.0f}"


def make_analysis(stats, scope, region_text):
    """화면·기록이 함께 쓰는 현재 분석 결과."""
    return {
        'scope': scope,
        'region': "전체" if scope == SCOPE_FULL else region_text,
        'stats': stats,
    }


def compute_recommendation(avg_brightness, current_light_strength,
                           target=TARGET_BRIGHTNESS, tolerance=TOLERANCE):
    """권장 LightStrengthGain 계산 (판정은 여기 한 곳)."""
    diff = abs(avg_brightness - target)
    if diff <= tolerance:
        return {'status': 'ok', 'diff': diff, 'factor': None,
                'adjustment': 0.0, 'new_light_strength': current_light_strength}

    if avg_brightness > target:
        factor = current_light_strength
        adjustment = (diff / 255) * factor
        return {'status': 'decrease', 'diff': diff, 'factor': factor,
                'adjustment': adjustment,
                'new_light_strength': max(0.0, current_light_strength - adjustment)}

    factor = max(0.1, 1.0 - current_light_strength)
    adjustment = (diff / 255) * factor
    return {'status': 'increase', 'diff': diff, 'factor': factor,
            'adjustment': adjustment,
            'new_light_strength': min(1.0, current_light_strength + adjustment)}


def recommendation_lines(avg_brightness, current_light_strength, is_full_analysis,
                         target=TARGET_BRIGHTNESS):
    """권장 문구 줄 목록. 첫 줄은 분석 범위 머리말."""
    rec = compute_recommendation(avg_brightness, current_light_strength, target)
    analysis_type = "전체 이미지" if is_full_analysis else "선택 영역"
    lines = [f"[{analysis_type} 분석 결과]"]

    if rec['status'] == 'ok':
        lines.append(f"현재 명도({avg_brightness:.2f})가 목표값(128±10)에 근접합니다. 조정이 불필요합니다.")
    elif rec['status'] == 'decrease':
        lines.append(f"명도({avg_brightness:.2f})가 목표(128)보다 {rec['diff']:.1f} 높습니다.")
        lines.append(f"LightStrengthGain을 {current_light_strength:.2f}에서 {rec['new_light_strength']:.2f}로 감소시키는 것을 권장합니다.")
        lines.append(f"조정량: -{rec['adjustment']:.3f} (= -{rec['diff']:.1f}/255 * {rec['factor']:.2f})")
    else:
        lines.append(f"명도({avg_brightness:.2f})가 목표(128)보다 {rec['diff']:.1f} 낮습니다.")
        lines.append(f"LightStrengthGain을 {current_light_strength:.2f}에서 {rec['new_light_strength']:.2f}로 증가시키는 것을 권장합니다.")
        lines.append(f"조정량: +{rec['adjustment']:.3f} (= +{rec['diff']:.1f}/255 * {rec['factor']:.2f})")
    return lines


def build_measurement(now, analysis, light_strength):
    """측정 기록 한 줄. 평균명도는 반올림 전 실수, 권장 문구는 같은 분석·LSG로 다시 만든다."""
    stats = analysis['stats']
    is_full = analysis['scope'] == SCOPE_FULL
    return {
        "날짜시간": now,
        "이미지명": "전체 이미지" if is_full else "선택 영역",
        "영역": analysis['region'],
        "평균명도": stats['avg_brightness'],
        "RGB평균": format_rgb(stats),
        "LightStrengthGain": f"{light_strength:.2f}",
        "권장조정값": "\n".join(
            recommendation_lines(stats['avg_brightness'], light_strength, is_full)),
    }


def format_cell(value):
    """보고서·목록 표시용 (실수는 소수 2자리)."""
    if isinstance(value, float):
        return f"{value:.2f}"
    return value


def write_measurements_excel(measurements, path, columns=None):
    """측정 기록 → .xlsx. 평균명도 칸은 반올림 전 숫자 그대로 두고 표시 형식만 0.00."""
    import pandas as pd

    df = pd.DataFrame(measurements, columns=columns)
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        df.to_excel(writer, index=False)
        ws = writer.sheets[next(iter(writer.sheets))]
        if "평균명도" in df.columns:
            col = df.columns.get_loc("평균명도") + 1
            for (cell,) in ws.iter_rows(min_row=2, min_col=col, max_col=col):
                if isinstance(cell.value, (int, float)):
                    cell.number_format = "0.00"
    return path
