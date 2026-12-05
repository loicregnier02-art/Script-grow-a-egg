"""Agrandissement IA des dessins : Real-ESRGAN x4plus anime 6B (ONNX), par tuiles avec recouvrement.

Les sources de l'edit 6 images sont petites (e3 : 350 × 452 px, e2 : 542 × 1200) et la caméra
les agrandit ×1,5 à ×3 : un simple Lanczos donne une image molle. Real-ESRGAN anime reconstruit
des traits d'encre nets et des aplats propres. On agrandit ×4 puis on réduit (INTER_AREA) à
l'échelle voulue, ce qui garde la netteté sans artefacts de suréchantillonnage.

Modèle : https://huggingface.co/RekluzLabs/realesrgan_anime6b.onnx (entrée RVB 0..1, sortie ×4).
"""
import os

import cv2
import numpy as np
import onnxruntime as ort

_S = {}


def _sess(model):
    if model not in _S:
        so = ort.SessionOptions()
        so.intra_op_num_threads = os.cpu_count()
        _S[model] = ort.InferenceSession(model, so, providers=['CPUExecutionProvider'])
    return _S[model]


def esrgan4(rgb, model, tile=256, pad=16):
    """RVB uint8 (H, W) -> RVB uint8 (4H, 4W)."""
    s = _sess(model)
    h, w = rgb.shape[:2]
    src = cv2.copyMakeBorder(rgb, pad, pad, pad, pad, cv2.BORDER_REFLECT_101).astype(np.float32) / 255
    out = np.zeros((4 * h, 4 * w, 3), np.float32)
    for y0 in range(0, h, tile):
        for x0 in range(0, w, tile):
            y1, x1 = min(h, y0 + tile), min(w, x0 + tile)
            sub = src[y0:y1 + 2 * pad, x0:x1 + 2 * pad]
            r = s.run(None, {s.get_inputs()[0].name: sub.transpose(2, 0, 1)[None]})[0][0].transpose(1, 2, 0)
            out[4 * y0:4 * y1, 4 * x0:4 * x1] = r[4 * pad:4 * pad + 4 * (y1 - y0), 4 * pad:4 * pad + 4 * (x1 - x0)]
    return (np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)


def upscale(rgb, k, model):
    """Agrandit d'un facteur k (≤ 4) : ESRGAN ×4 puis réduction à la taille exacte."""
    h, w = rgb.shape[:2]
    big = esrgan4(rgb, model)
    size = (round(w * k), round(h * k))
    return cv2.resize(big, size, interpolation=cv2.INTER_AREA) if k < 4 else big
