"""Segmentation personnage / fond (ISNet-anime, ONNX) et reconstruction du fond (LaMa, ONNX)."""
import os

import cv2
import numpy as np
import onnxruntime as ort

_SESS = {}


def _sess(path):
    if path not in _SESS:
        so = ort.SessionOptions()
        so.intra_op_num_threads = os.cpu_count()
        _SESS[path] = ort.InferenceSession(path, so, providers=['CPUExecutionProvider'])
    return _SESS[path]


def character_matte(rgb, model):
    """Matte doux (0..1) du personnage, modèle ISNet entraîné sur des illustrations anime."""
    h, w = rgb.shape[:2]
    x = cv2.resize(rgb, (1024, 1024), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
    x = (x - np.array([0.485, 0.456, 0.406], np.float32)) / 1.0
    x = x.transpose(2, 0, 1)[None]
    s = _sess(model)
    p = s.run(None, {s.get_inputs()[0].name: x})[0][0, 0]
    p = (p - p.min()) / (p.max() - p.min() + 1e-8)
    return cv2.resize(p, (w, h), interpolation=cv2.INTER_CUBIC).clip(0, 1)


def lama_inpaint(rgb, mask, model):
    """Reconstruit les zones mask>0 avec LaMa (entrée 512x512, image entière en contexte)."""
    h, w = rgb.shape[:2]
    sc = 512 / max(h, w)
    nh, nw = round(h * sc), round(w * sc)
    img = np.zeros((512, 512, 3), np.float32)
    m = np.zeros((512, 512), np.float32)
    img[:nh, :nw] = cv2.resize(rgb, (nw, nh), interpolation=cv2.INTER_AREA) / 255.0
    # reflet dans la marge pour ne pas inventer à partir de noir
    if nh < 512:
        img[nh:, :nw] = img[nh - 1:2 * nh - 512 - 1 if 2 * nh - 512 - 1 >= 0 else None:-1, :nw][:512 - nh] if nh * 2 > 512 else img[nh - 1:nh, :nw]
    if nw < 512:
        img[:, nw:] = img[:, nw - 1:nw]
    m[:nh, :nw] = (cv2.resize(mask, (nw, nh), interpolation=cv2.INTER_NEAREST) > 0).astype(np.float32)
    s = _sess(model)
    out = s.run(None, {'image': img.transpose(2, 0, 1)[None], 'mask': m[None, None]})[0][0]
    out = out.transpose(1, 2, 0)
    if out.max() > 2:
        out = out / 255.0
    out = cv2.resize(np.clip(out[:nh, :nw], 0, 1), (w, h), interpolation=cv2.INTER_CUBIC)
    out = (out * 255).astype(np.uint8)
    k = cv2.GaussianBlur((mask > 0).astype(np.float32), (0, 0), 1.5)[..., None]
    return (out * k + rgb * (1 - k)).astype(np.uint8)


def smooth_fill(rgb, hole):
    """Remplissage lisse (pyramide push-pull) : prolonge les couleurs du fond connu
    sans inventer de formes ; sert loin des bords, là où LaMa hallucine."""
    w = (hole == 0).astype(np.float32)
    img = rgb.astype(np.float32) * w[..., None]
    nums, dens = [img], [w]
    while min(nums[-1].shape[:2]) > 8:
        nums.append(cv2.pyrDown(nums[-1]))
        dens.append(cv2.pyrDown(dens[-1]))
    col = nums[-1] / np.maximum(dens[-1][..., None], 1e-4)
    if (dens[-1] < 1e-4).any():
        col[dens[-1] < 1e-4] = (img.sum((0, 1)) / max(w.sum(), 1))
    for n, d in zip(reversed(nums[:-1]), reversed(dens[:-1])):
        up = cv2.pyrUp(col, dstsize=(n.shape[1], n.shape[0]))
        dd = np.clip(d, 0, 1)[..., None]
        col = n + up * (1 - dd)
        col = np.where(dd > 1e-3, col / np.maximum(dd + (1 - dd), 1e-4), up)
    return np.clip(col, 0, 255)


def reconstruct_background(rgb, hole, model, near):
    """Fond derrière le personnage : LaMa près du fond visible (texture, lignes),
    remplissage lisse au-delà de `near` px (pas de formes inventées)."""
    lama = lama_inpaint(rgb, hole, model).astype(np.float32)
    smooth = smooth_fill(rgb, hole)
    rng = np.random.default_rng(1)
    grain = cv2.GaussianBlur(rng.normal(0, 3.0, rgb.shape[:2]).astype(np.float32), (0, 0), 0.8)[..., None]
    smooth = smooth + grain
    d = cv2.distanceTransform((hole > 0).astype(np.uint8), cv2.DIST_L2, 5)
    k = np.clip((d - near) / near, 0, 1)[..., None]
    k = k * k * (3 - 2 * k)
    out = lama * (1 - k) + smooth * k
    out = np.where((hole > 0)[..., None], out, rgb.astype(np.float32))
    return np.clip(out, 0, 255).astype(np.uint8)
