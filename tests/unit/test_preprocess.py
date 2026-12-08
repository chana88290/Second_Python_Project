import cv2
import numpy as np

from attendance_synth.infra.preprocess import Binarize, Denoise, Deskew, Grayscale, RemoveLines


def make_lines(angle):
    image = np.full((400, 600), 255, np.uint8)
    for y in range(50, 350, 40):
        cv2.line(image, (20, y), (580, y), 0, 3)
    matrix = cv2.getRotationMatrix2D((300, 200), angle, 1.0)
    return cv2.warpAffine(image, matrix, (600, 400), borderMode=cv2.BORDER_REPLICATE)


def row_score(image):
    return float(np.var((image < 128).sum(axis=1)))


def test_deskew_straightens_tilted_lines():
    tilted = make_lines(2.0)
    fixed = Deskew()(tilted)
    assert row_score(fixed) > row_score(tilted) * 2


def test_deskew_keeps_straight_image():
    straight = make_lines(0.0)
    assert np.array_equal(Deskew()(straight), straight)


def test_grayscale_makes_single_channel():
    rgb = np.dstack([make_lines(0.0)] * 3)
    assert Grayscale()(rgb).ndim == 2


def test_binarize_outputs_only_black_and_white():
    result = Binarize()(Denoise()(make_lines(1.0)))
    assert set(np.unique(result).tolist()) <= {0, 255}

def make_table():
    image = np.full((300, 400), 255, np.uint8)
    cv2.line(image, (20, 50), (380, 50), 0, 3)
    cv2.line(image, (100, 20), (100, 280), 0, 3)
    cv2.putText(image, "22", (120, 200), cv2.FONT_HERSHEY_SIMPLEX, 1.2, 0, 3)
    return image


def test_remove_lines_erases_long_rules_and_keeps_text():
    cleaned = RemoveLines(min_length=80)(make_table())
    assert cleaned[50, 200] == 255
    assert cleaned[150, 100] == 255
    assert (cleaned[160:215, 115:200] == 0).sum() > 100