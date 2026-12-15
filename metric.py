"""Ocena jakości algorytmów liczenia dysparycji na zebranych seriach klatek.

Moduł zawiera całą logikę używaną wcześniej w `metric.ipynb`:
wczytywanie i prostowanie klatek, wyznaczanie maski drona, liczenie metryk
S1, S2, S3, optymalizację hiperparametrów (Optuna), ewaluację na osobnym
zbiorze testowym oraz zapis wyników, tabel i wykresów.

Przykłady użycia z wiersza poleceń:

    # optymalizacja S3 dla wszystkich algorytmów, skala 1 (128 poziomów), 3 seedy
    python metric.py optimize --metric s3 --scale 1 --seeds 0 1 2 --trials 250

    # to samo z filtrem bilateralnym przed liczeniem dysparycji
    python metric.py optimize --metric s3 --scale 1 --prefilter

    # zestawienie wyników (markdown + fragmenty tabel LaTeX) i wykresy
    python metric.py summarize
    python metric.py plot --metric s3 --scale 1

Wyniki trafiają do katalogu `results/metric/` (jeden plik JSON na przebieg),
a stan badań Optuny do `results/metric/optuna.db`, dzięki czemu przerwaną
optymalizację można wznowić tym samym poleceniem.
"""

from __future__ import annotations

import argparse
import dataclasses
import functools
import gc
import json
import math
import os
import pathlib
import statistics
import sys
import time
from collections.abc import Callable, Iterable, Sequence
from typing import Any

import cv2 as cv
import numpy as np

# ---------------------------------------------------------------------------
# Stałe i konfiguracja
# ---------------------------------------------------------------------------

CAM_WIDTH = 1600
CAM_HEIGHT = 1300
REPO_DIR = pathlib.Path(__file__).resolve().parent
DATAPATH = pathlib.Path(os.environ.get("JETSON_DATA", "/home/filip-kopyt/jetson-data"))
CALIBRATION_FILE = REPO_DIR / "calibration.ext"
RESULTS_DIR = REPO_DIR / "results" / "metric"

# Regulator ekspozycji stabilizuje się po ok. 50 klatkach; wcześniejsze klatki
# nie są używane ani do uśredniania sceny, ani do oceny.
STABLE_FROM = 50

# Klatki używane przez Optunę do doboru hiperparametrów: (seria, zakres klatek).
OPT_SERIES: list[tuple[int, range]] = [
    (0, range(60, 100)),
    (6, range(100, 140)),
    (1, range(120, 160)),
    (2, range(50, 80)),
]

# Klatki używane wyłącznie do raportowania wyników (rozłączne z OPT_SERIES).
TEST_SERIES: list[tuple[int, range]] = [
    (0, range(100, 200)),
    (6, range(150, 950)),
    (1, range(160, 280)),
    (2, range(80, 280)),
]

# Liczba poziomów dysparycji w zależności od skali klatek.
NDISP_FOR_SCALE = {1.0: 128, 0.75: 64, 0.5: 64}

# Próg (w pikselach) o jaki dysparycja piksela drona musi przewyższać
# dysparycję sceny, żeby piksel uznać za wykryty.
TAU = 1.0

# Klatki, na których dron jest widoczny (T_i > 0), ale algorytm nie wykrył ani
# jednego jego piksela (F_i = 0), nie wchodzą do S3 - ich odsetek M jest osobną
# metryką. Przy optymalizacji metryk z MISS_RATE_CONSTRAINED konfiguracje z
# M > MAX_MISS_RATE są niedopuszczalne (ograniczenie w Optunie).
MAX_MISS_RATE = 0.05
MISS_RATE_CONSTRAINED = ("s3",)

# Parametry maski drona (jak w pierwotnej wersji notebooka).
MASK_DIFF_THRESHOLD = 15
MASK_BLUR_SIGMA = 2
MASK_BIN_THRESHOLD = 5

ALGORITHMS = ("bm", "sgm_hh4", "sgm_hh", "csbp")
ALGORITHM_NAMES = {
    "bm": "Block Matching",
    "sgm_hh4": "Semi-Global Matching (HH4)",
    "sgm_hh": "Semi-Global Matching (HH)",
    "csbp": "Constant Space Belief Propagation",
}
ALGORITHM_SHORT = {"bm": "BM", "sgm_hh4": "SGM (HH4)", "sgm_hh": "SGM (HH)", "csbp": "CSBP"}
ALGORITHM_COLORS = {"bm": "orangered", "sgm_hh4": "green", "sgm_hh": "lime", "csbp": "mediumblue"}

# Czy przestrzeń przeszukiwania obejmuje filtr DisparityBilateralFilter.
USE_POSTFILTER = {"bm": True, "sgm_hh4": True, "sgm_hh": True, "csbp": False}

METRICS = ("s1", "s2", "s3")
METRIC_DIRECTION = {"s1": "maximize", "s2": "minimize", "s3": "minimize"}

type Matcher = Any  # cv.cuda.StereoBM | cv.cuda.StereoSGM | cv.cuda.StereoConstantSpaceBP
type Frame = np.ndarray


@dataclasses.dataclass(frozen=True)
class Config:
    """Ustawienia jednego eksperymentu."""

    scale: float = 1.0
    ndisp: int | None = None  # None -> NDISP_FOR_SCALE[scale]
    prefilter: bool = False  # filtr bilateralny przed liczeniem dysparycji

    @property
    def num_disparities(self) -> int:
        return self.ndisp if self.ndisp is not None else NDISP_FOR_SCALE[self.scale]

    @property
    def tag(self) -> str:
        pre = "_pre" if self.prefilter else ""
        return f"x{self.scale:g}_nd{self.num_disparities}{pre}"


# ---------------------------------------------------------------------------
# Wczytywanie klatek
# ---------------------------------------------------------------------------


@functools.cache
def _rectify_maps() -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    calib = cv.FileStorage(str(CALIBRATION_FILE), cv.FileStorage_READ)
    k1, d1 = calib.getNode("K1").mat(), calib.getNode("D1").mat()
    k2, d2 = calib.getNode("K2").mat(), calib.getNode("D2").mat()
    r1, r2, p1, p2, *_ = cv.stereoRectify(
        k1, d1, k2, d2, (CAM_WIDTH, CAM_HEIGHT),
        calib.getNode("R").mat(), calib.getNode("T").mat(), alpha=0,
    )
    lx, ly = cv.initUndistortRectifyMap(k1, d1, r1, p1, (CAM_WIDTH, CAM_HEIGHT), cv.CV_32FC1)
    rx, ry = cv.initUndistortRectifyMap(k2, d2, r2, p2, (CAM_WIDTH, CAM_HEIGHT), cv.CV_32FC1)
    return lx, ly, rx, ry


@functools.cache
def series_length(series: int) -> int:
    return len(list((DATAPATH / f"frames{series}").glob("frame*.raw")))


@functools.lru_cache(maxsize=512)
def load_frames(series: int, frame_no: int, scale: float) -> tuple[Frame, Frame]:
    """Wczytuje, prostuje i skaluje parę klatek (lewa, prawa)."""
    path = DATAPATH / f"frames{series}" / f"frame{frame_no}.raw"
    merged = np.fromfile(path, dtype=np.uint8).reshape((CAM_HEIGHT, CAM_WIDTH * 2))
    left, right = merged[:, :CAM_WIDTH], merged[:, CAM_WIDTH:]
    lx, ly, rx, ry = _rectify_maps()
    left = cv.remap(left, lx, ly, cv.INTER_NEAREST)
    right = cv.remap(right, rx, ry, cv.INTER_NEAREST)
    if scale != 1.0:
        left = cv.resize(left, None, fx=scale, fy=scale, interpolation=cv.INTER_AREA)
        right = cv.resize(right, None, fx=scale, fy=scale, interpolation=cv.INTER_AREA)
    return left, right


@functools.cache
def average_frames(series: int, scale: float) -> tuple[np.ndarray, np.ndarray]:
    """Średnia klatek serii po ustabilizowaniu się ekspozycji (scena bez drona).

    Wynik jest zapisywany w `results/metric/cache/`, żeby restart procesu po
    błędzie CUDA nie wymagał ponownego wczytywania całej serii.
    """
    frames = range(STABLE_FROM, series_length(series))
    cache = RESULTS_DIR / "cache" / f"avg_s{series}_x{scale:g}_from{STABLE_FROM}_n{len(frames)}.npz"
    if cache.exists():
        with np.load(cache) as data:
            return data["left"], data["right"]
    sum_l: np.ndarray | None = None
    sum_r: np.ndarray | None = None
    for i in frames:
        left, right = load_frames(series, i, scale)
        if sum_l is None or sum_r is None:
            sum_l = np.zeros(left.shape, np.float64)
            sum_r = np.zeros(right.shape, np.float64)
        sum_l += left
        sum_r += right
    assert sum_l is not None and sum_r is not None, f"pusta seria {series}"
    left_avg, right_avg = sum_l / len(frames), sum_r / len(frames)
    cache.parent.mkdir(parents=True, exist_ok=True)
    np.savez(cache, left=left_avg, right=right_avg)
    return left_avg, right_avg


def to_uint8(image: np.ndarray) -> Frame:
    return np.clip(np.rint(image), 0, 255).astype(np.uint8)


def drone_mask(frame: Frame, avg_frame: np.ndarray) -> np.ndarray:
    """Binarna maska drona (bool) dla lewej klatki."""
    diff = avg_frame - frame.astype(np.float64)
    diff[diff < MASK_DIFF_THRESHOLD] = 0
    # górna 1/3 kadru zawiera migające światła, które nie są dronem
    diff[: diff.shape[0] // 3, :] = 0
    diff = cv.GaussianBlur(diff, (0, 0), MASK_BLUR_SIGMA)
    return diff > MASK_BIN_THRESHOLD


# ---------------------------------------------------------------------------
# Algorytmy
# ---------------------------------------------------------------------------


@dataclasses.dataclass
class Algorithm:
    """Skonfigurowany algorytm dysparycji wraz z opcjonalnym filtrowaniem."""

    name: str
    matcher: Matcher
    postfilter: Any | None = None  # cv.cuda.DisparityBilateralFilter
    prefilter_sigma: float | None = None

    @property
    def disparity_scale(self) -> float:
        # cuda::StereoSGM zwraca dysparycję stałoprzecinkową z 4 bitami ułamkowymi,
        # cuda::StereoBM (CV_8U) i cuda::StereoConstantSpaceBP (CV_16S) - całkowitą.
        return 16.0 if self.name.startswith("sgm") else 1.0

    def compute(self, left: Frame, right: Frame) -> np.ndarray:
        """Zwraca mapę dysparycji w pikselach (float32); niepoprawne piksele <= 0."""
        stream = cv.cuda.Stream()
        gpu_left = cv.cuda.GpuMat(left)
        gpu_right = cv.cuda.GpuMat(right)
        if self.prefilter_sigma is not None:
            s = self.prefilter_sigma
            gpu_left = cv.cuda.bilateralFilter(gpu_left, 5, s, s, stream=stream)
            gpu_right = cv.cuda.bilateralFilter(gpu_right, 5, s, s, stream=stream)
        if self.name.startswith("sgm"):
            disp = self.matcher.compute_with_stream(gpu_left, gpu_right, stream)
        else:
            disp = self.matcher.compute(gpu_left, gpu_right, stream)
        if self.postfilter is not None:
            disp = self.postfilter.apply(disp, gpu_left, None, stream)
        stream.waitForCompletion()
        return disp.download().astype(np.float32) / self.disparity_scale


def make_algorithm(name: str, params: dict[str, Any], config: Config) -> Algorithm:
    """Tworzy algorytm na podstawie słownika hiperparametrów (jak z Optuny)."""
    ndisp = config.num_disparities
    match name:
        case "bm":
            matcher = cv.cuda.createStereoBM(ndisp, params["block_size"])
        case "sgm_hh4" | "sgm_hh":
            mode = cv.STEREO_SGBM_MODE_HH4 if name == "sgm_hh4" else cv.STEREO_SGBM_MODE_HH
            matcher = cv.cuda.createStereoSGM(
                0, ndisp, params["p1"], params["p2"], params["uniqueness_ratio"], mode
            )
        case "csbp":
            matcher = cv.cuda.createStereoConstantSpaceBP(
                ndisp, params["iters"], params["levels"], params["nr_plane"]
            )
        case _:
            raise ValueError(f"nieznany algorytm: {name}")

    postfilter = None
    if "filter_radius" in params:
        # Progi filtru są liczone z ndisp w jednostkach mapy dysparycji, więc
        # dla SGM (dysparycja x16) liczbę poziomów trzeba przeskalować.
        filter_ndisp = ndisp * (16 if name.startswith("sgm") else 1)
        postfilter = cv.cuda.createDisparityBilateralFilter(
            filter_ndisp, params["filter_radius"], params["filter_niter"]
        )
    return Algorithm(name, matcher, postfilter, params.get("sigma"))


def suggest_params(trial: Any, name: str, config: Config) -> dict[str, Any]:
    """Przestrzeń przeszukiwania hiperparametrów dla Optuny."""
    params: dict[str, Any] = {}
    match name:
        case "bm":
            params["block_size"] = trial.suggest_int("block_size", 3, 19, step=2)
        case "sgm_hh4" | "sgm_hh":
            p1 = trial.suggest_int("p1", 0, 50)
            params["p1"] = p1
            params["p2"] = trial.suggest_int("p2", p1, 200)
            params["uniqueness_ratio"] = trial.suggest_int("uniqueness_ratio", 0, 25)
        case "csbp":
            # Dolne granice wykluczają zdegenerowane konfiguracje (np. levels=1,
            # nr_plane=1), w których CSBP sprowadza się do lokalnego wyboru
            # najlepszej dysparycji bez propagacji przekonań między poziomami.
            params["iters"] = trial.suggest_int("iters", 2, 8)
            # OpenCV wymaga levels <= 8 i i tak przycina je do log2(ndisp)
            params["levels"] = trial.suggest_int("levels", 3, 8)
            params["nr_plane"] = trial.suggest_int("nr_plane", 2, 12)
    if config.prefilter:
        params["sigma"] = trial.suggest_float("sigma", 1, 100)
    if USE_POSTFILTER[name]:
        params["filter_radius"] = trial.suggest_int("filter_radius", 1, 7)
        params["filter_niter"] = trial.suggest_int("filter_niter", 1, 7)
    return params


# ---------------------------------------------------------------------------
# Metryki
# ---------------------------------------------------------------------------


@dataclasses.dataclass
class FrameResult:
    series: int
    frame: int
    total: int  # T_i - liczba pikseli maski drona
    found: int  # F_i - liczba wykrytych pikseli drona
    mean_disp: float | None  # średnia dysparycja wykrytych pikseli [px]


def score_frame(
    algorithm: Algorithm, series: int, frame_no: int, background_disp: np.ndarray, scale: float
) -> FrameResult:
    avg_left, _ = average_frames(series, scale)
    left, right = load_frames(series, frame_no, scale)
    mask = drone_mask(left, avg_left)
    disp = algorithm.compute(left, right)
    # Dron jest zawsze bliżej kamer niż tło, więc jego dysparycja musi być
    # większa od dysparycji sceny o więcej niż próg TAU.
    detected = mask & (disp > 0) & (disp - background_disp > TAU)
    found = int(np.count_nonzero(detected))
    mean_disp = float(disp[detected].mean()) if found else None
    return FrameResult(series, frame_no, int(np.count_nonzero(mask)), found, mean_disp)


def evaluate(
    algorithm: Algorithm, data: Sequence[tuple[int, range]], scale: float
) -> list[FrameResult]:
    results: list[FrameResult] = []
    for series, frames in data:
        avg_left, avg_right = average_frames(series, scale)
        background = algorithm.compute(to_uint8(avg_left), to_uint8(avg_right))
        for frame_no in frames:
            results.append(score_frame(algorithm, series, frame_no, background, scale))
    gc.collect()  # zwalnia GpuMat; bez tego CUDA potrafi zgłosić błąd dostępu do pamięci
    return results


def _consecutive_pairs(results: Sequence[FrameResult]) -> Iterable[tuple[FrameResult, FrameResult]]:
    """Pary kolejnych klatek tej samej serii, na których dron jest widoczny (T > 0)."""
    for prev, cur in zip(results, results[1:]):
        if (
            prev.series == cur.series
            and cur.frame == prev.frame + 1
            and prev.total > 0
            and cur.total > 0
        ):
            yield prev, cur


def s1_values(results: Sequence[FrameResult]) -> list[float]:
    return [r.found / r.total for r in results if r.total > 0]


def s2_values(results: Sequence[FrameResult]) -> list[float]:
    return [abs(cur.found - prev.found) for prev, cur in _consecutive_pairs(results)]


def s3_values(results: Sequence[FrameResult]) -> list[float]:
    """S3 dla par kolejnych klatek, na których dron został wykryty (F > 0)."""
    values = []
    for prev, cur in _consecutive_pairs(results):
        if prev.found == 0 or cur.found == 0 or cur.mean_disp is None:
            continue  # klatki bez wykrycia liczy osobno miss_rate()
        values.append(abs(cur.found - prev.found) * cur.mean_disp / math.sqrt(cur.found))
    return values


def miss_rate(results: Sequence[FrameResult]) -> float:
    """M - odsetek klatek z widocznym dronem, na których nic nie wykryto."""
    with_drone = [r for r in results if r.total > 0]
    if not with_drone:
        return math.nan
    return sum(r.found == 0 for r in with_drone) / len(with_drone)


def _rms(values: Sequence[float]) -> float:
    return math.sqrt(sum(v * v for v in values) / len(values)) if values else math.nan


def aggregate(results: Sequence[FrameResult]) -> dict[str, float]:
    """S1 - średnia, S2 i S3 - średnia kwadratowa (RMS)."""
    s1 = s1_values(results)
    return {
        "s1": statistics.fmean(s1) if s1 else math.nan,
        "s2": _rms(s2_values(results)),
        "s3": _rms(s3_values(results)),
        "miss_rate": miss_rate(results),
        "frames": len(results),
        "frames_with_drone": sum(r.total > 0 for r in results),
        "frames_without_detection": sum(r.total > 0 and r.found == 0 for r in results),
    }


# ---------------------------------------------------------------------------
# Odporność na błędy CUDA
# ---------------------------------------------------------------------------

# Kod wyjścia procesu, gdy kontekstu CUDA nie da się odzyskać; `overnight`
# uruchamia wtedy zadanie ponownie (badanie Optuny wznawia się z bazy).
CUDA_LOST_EXIT_CODE = 75


class CudaContextLost(RuntimeError):
    """Kontekst CUDA jest uszkodzony (np. po "illegal memory access")."""


def cuda_healthy() -> bool:
    """Sprawdza, czy GPU nadal wykonuje proste operacje."""
    try:
        ones = cv.cuda.GpuMat(np.ones((16, 16), np.uint8))
        return int(cv.cuda.add(ones, ones).download()[0, 0]) == 2
    except Exception:  # cv.error, a po utracie kontekstu także SystemError z wiązań
        return False


def recover_cuda(log: Callable[[str], None] = print) -> None:
    """Po błędzie CUDA próbuje zresetować urządzenie w tym samym procesie.

    Część błędów (np. niedozwolony dostęp do pamięci) psuje kontekst CUDA na
    stałe - wtedy reset nie pomaga i zgłaszany jest `CudaContextLost`, a proces
    trzeba uruchomić od nowa.
    """
    if cuda_healthy():
        return
    log("błąd CUDA - próbuję zresetować urządzenie")
    gc.collect()
    try:
        cv.cuda.resetDevice()
    except cv.error:
        pass
    if not cuda_healthy():
        raise CudaContextLost("kontekst CUDA nie odpowiada po resecie")
    log("reset urządzenia udany, kontynuuję")


# ---------------------------------------------------------------------------
# Optymalizacja i ewaluacja
# ---------------------------------------------------------------------------


def run_name(metric: str, algorithm: str, config: Config, seed: int) -> str:
    return f"{metric}_{algorithm}_{config.tag}_seed{seed}"


def optimize(
    metric: str,
    algorithm: str,
    config: Config,
    seed: int,
    n_trials: int,
    opt_data: Sequence[tuple[int, range]] | None = None,
    test_data: Sequence[tuple[int, range]] | None = None,
    log: Callable[[str], None] = print,
) -> dict[str, Any]:
    """Dobiera hiperparametry na `opt_data`, ocenia na `test_data` i zapisuje wynik."""
    import optuna

    opt_data = OPT_SERIES if opt_data is None else opt_data
    test_data = TEST_SERIES if test_data is None else test_data
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    name = run_name(metric, algorithm, config, seed)

    constrained = metric in MISS_RATE_CONSTRAINED

    def objective(trial: Any) -> float:
        params = suggest_params(trial, algorithm, config)
        key = _params_key(params)
        if key in crashing:
            # Konfiguracja, która już wcześniej wywołała błąd CUDA (część z nich
            # wywala się deterministycznie, np. CSBP x0.75 levels=3 nr_plane=8).
            # Nie uruchamiam jej ponownie; próba odrzucona jest dla TPE "zła",
            # więc sampler przestaje ją proponować.
            trial.set_user_attr("skipped_known_crash", True)
            log(f"[{name}] próba {trial.number}: pomijam {params} - wcześniej powodowało błąd CUDA")
            raise optuna.TrialPruned("konfiguracja znana z błędu CUDA")
        try:
            alg = make_algorithm(algorithm, params, config)
            metrics = aggregate(evaluate(alg, opt_data, config.scale))
            value = metrics[metric]
            trial.set_user_attr("miss_rate", metrics["miss_rate"])
        except cv.error as e:
            log(f"[{name}] próba {trial.number}: błąd OpenCV ({str(e).strip()[:200]})")
            trial.set_user_attr("cuda_error", str(e).strip()[:500])
            crashing.add(key)
            recover_cuda(log)  # zgłasza CudaContextLost, jeśli GPU nie da się odzyskać
            raise optuna.TrialPruned(f"błąd OpenCV: {e}") from e
        if math.isnan(value):
            raise optuna.TrialPruned("brak klatek (par klatek) z wykrytym dronem")
        return value

    def constraints(trial: Any) -> list[float]:
        # wartość <= 0 oznacza konfigurację dopuszczalną
        return [trial.user_attrs.get("miss_rate", 1.0) - MAX_MISS_RATE]

    study = optuna.create_study(
        study_name=name,
        storage=f"sqlite:///{RESULTS_DIR / 'optuna.db'}",
        load_if_exists=True,
        direction=METRIC_DIRECTION[metric],
        sampler=optuna.samplers.TPESampler(
            seed=seed, constraints_func=constraints if constrained else None
        ),
    )
    _fail_interrupted_trials(study)
    crashing = _crashing_params(study)
    if crashing:
        log(f"[{name}] konfiguracje pomijane po błędach CUDA: {sorted(crashing)}")
    started = time.monotonic()
    # Liczą się tylko próby faktycznie ocenione; pominięte i nieudane nie
    # zabierają budżetu. Limit prób łącznie chroni przed nieskończoną pętlą.
    max_attempts = n_trials * 3 + 50
    while effective_trials(study) < n_trials and len(study.trials) < max_attempts:
        study.optimize(objective, n_trials=n_trials - effective_trials(study))
    opt_seconds = time.monotonic() - started

    best, feasible = _best_trial(study, metric, constrained)
    if best is None:
        raise RuntimeError(f"[{name}] żadna próba nie zakończyła się poprawnie")
    if not feasible:
        log(f"[{name}] UWAGA: żadna próba nie spełnia M <= {MAX_MISS_RATE:.0%}; "
            "wybieram próbę z najmniejszym M")
    params = {k: v for k, v in best.params.items()}
    params = _normalize_params(params)
    log(f"[{name}] najlepsza wartość na danych optymalizacyjnych: {best.value:.4f}, {params}")

    try:
        test_results = evaluate(make_algorithm(algorithm, params, config), test_data, config.scale)
    except cv.error:
        recover_cuda(log)
        test_results = evaluate(make_algorithm(algorithm, params, config), test_data, config.scale)
    test_metrics = aggregate(test_results)
    log(f"[{name}] dane testowe: " + ", ".join(f"{k}={v:.4f}" for k, v in test_metrics.items()))

    record = {
        "metric": metric,
        "algorithm": algorithm,
        "config": dataclasses.asdict(config) | {"num_disparities": config.num_disparities},
        "seed": seed,
        "n_trials": effective_trials(study),
        "attempted_trials": len(study.trials),
        "optimization_seconds": opt_seconds,
        "params": params,
        "opt_value": best.value,
        # Numer próby (od 0), w której znaleziono najlepszy wynik. Jeśli jest
        # bliski liczbie prób, optymalizacja prawdopodobnie nie była zbieżna.
        "best_trial_number": best.number,
        "crashing_params": [dict(k) for k in sorted(_crashing_params(study))],
        "opt_miss_rate": best.user_attrs.get("miss_rate"),
        "max_miss_rate": MAX_MISS_RATE if constrained else None,
        "feasible": feasible,
        "test": test_metrics,
        "tau": TAU,
        "test_frames": [dataclasses.asdict(r) for r in test_results],
    }
    (RESULTS_DIR / f"{name}.json").write_text(json.dumps(record, indent=1))
    return record


def _best_trial(study: Any, metric: str, constrained: bool) -> tuple[Any | None, bool]:
    """Najlepsza zakończona próba; przy ograniczeniu - najlepsza dopuszczalna.

    Jeśli żadna próba nie spełnia ograniczenia, zwraca tę z najmniejszym M
    (drugi element krotki = False).
    """
    import optuna

    complete = [t for t in study.trials if t.state == optuna.trial.TrialState.COMPLETE]
    if not complete:
        return None, False
    sign = -1 if METRIC_DIRECTION[metric] == "maximize" else 1
    if not constrained:
        return min(complete, key=lambda t: sign * t.value), True
    feasible = [t for t in complete if t.user_attrs.get("miss_rate", 1.0) <= MAX_MISS_RATE]
    if feasible:
        return min(feasible, key=lambda t: sign * t.value), True
    return min(complete, key=lambda t: (t.user_attrs.get("miss_rate", 1.0), sign * t.value)), False


def finished_trials(study: Any) -> int:
    """Liczba zakończonych prób (także odrzuconych i nieudanych)."""
    return sum(t.state.is_finished() for t in study.trials)


def effective_trials(study: Any) -> int:
    """Próby faktycznie ocenione: zakończone lub odrzucone z powodu wyniku,
    bez nieudanych (błąd CUDA) i bez pominiętych znanych konfiguracji."""
    import optuna

    S = optuna.trial.TrialState
    return sum(
        t.state == S.COMPLETE
        or (t.state == S.PRUNED and not t.user_attrs.get("skipped_known_crash"))
        for t in study.trials
    )


def _params_key(params: dict[str, Any]) -> tuple:
    return tuple(sorted(params.items()))


def _crashing_params(study: Any) -> set[tuple]:
    """Parametry, które spowodowały błąd CUDA.

    Próba z zapisanym błędem OpenCV liczy się od razu. Próba przerwana bez
    zapisu (proces padł albo został zatrzymany ręcznie) - dopiero gdy te same
    parametry przerwały pracę co najmniej dwa razy.
    """
    import collections
    import optuna

    failed = [t for t in study.trials if t.state == optuna.trial.TrialState.FAIL]
    interrupted = collections.Counter(
        _params_key(t.params) for t in failed if "cuda_error" not in t.user_attrs
    )
    return {_params_key(t.params) for t in failed if "cuda_error" in t.user_attrs} | {
        k for k, n in interrupted.items() if n >= 2
    }


def _fail_interrupted_trials(study: Any) -> None:
    # Próby pozostawione w stanie RUNNING przez proces, który padł po błędzie
    # CUDA, oznaczam jako nieudane. Bezpieczne, bo jedno badanie liczy naraz
    # tylko jeden proces.
    import optuna

    for t in study.get_trials(deepcopy=False, states=(optuna.trial.TrialState.RUNNING,)):
        study._storage.set_trial_state_values(t._trial_id, state=optuna.trial.TrialState.FAIL)


def _normalize_params(params: dict[str, Any]) -> dict[str, Any]:
    # nazwa używana w starszych badaniach Optuny
    if "uniqness_ratio" in params:
        params["uniqueness_ratio"] = params.pop("uniqness_ratio")
    return params


# ---------------------------------------------------------------------------
# Wyniki: zestawienia i wykresy
# ---------------------------------------------------------------------------


def load_records(results_dir: pathlib.Path | None = None) -> list[dict[str, Any]]:
    results_dir = results_dir or RESULTS_DIR
    return [json.loads(p.read_text()) for p in sorted(results_dir.glob("*.json"))]


def _group(records: Iterable[dict[str, Any]]) -> dict[tuple[str, str, str], list[dict[str, Any]]]:
    groups: dict[tuple[str, str, str], list[dict[str, Any]]] = {}
    for r in records:
        cfg = Config(r["config"]["scale"], r["config"]["ndisp"], r["config"]["prefilter"])
        groups.setdefault((r["metric"], cfg.tag, r["algorithm"]), []).append(r)
    return groups


def _mean_std(values: Sequence[float]) -> tuple[float, float]:
    mean = statistics.fmean(values)
    std = statistics.stdev(values) if len(values) > 1 else 0.0
    return mean, std


def _best_trials(runs: Sequence[dict[str, Any]]) -> str:
    """Np. "212/250, 87/250" - po jednej pozycji na seed."""
    return ", ".join(
        f"{r.get('best_trial_number', '?')}/{r['n_trials']}"
        for r in sorted(runs, key=lambda r: r["seed"])
    )


def _fmt(value: float, digits: int = 1, comma: bool = False) -> str:
    text = f"{value:.{digits}f}"
    return text.replace(".", "{,}") if comma else text


def summarize(results_dir: pathlib.Path | None = None) -> str:
    """Zapisuje `summary.md` i `summary.tex`; zwraca treść markdown."""
    results_dir = results_dir or RESULTS_DIR
    groups = _group(load_records(results_dir))
    md = ["# Wyniki metryk (średnia ± odchylenie standardowe po seedach, dane testowe)", ""]
    tex = ["% Wygenerowane przez `python metric.py summarize`. Wiersze do tabel w pracy.", ""]

    for metric, tag in sorted({(m, t) for m, t, _ in groups}):
        md += [f"## {metric.upper()} — {tag}", "",
               "| Algorytm | seedy | test S1 [%] | test S2 | test S3 | test M [%] | opt. (wartość Optuny) | najlepsza próba / prób | parametry (seed 0) |",
               "|---|---|---|---|---|---|---|---|---|"]
        m_col = " & M [%] (test)" if metric in MISS_RATE_CONSTRAINED else ""
        tex += [f"% {metric.upper()} {tag}: Algorytm & {metric.upper()} (test){m_col} \\\\"]
        for alg in ALGORITHMS:
            runs = groups.get((metric, tag, alg))
            if not runs:
                continue
            cells = {}
            for key in ("s1", "s2", "s3", "miss_rate"):
                percent = key in ("s1", "miss_rate")
                vals = [r["test"][key] * (100 if percent else 1) for r in runs]
                cells[key] = _mean_std(vals)
            opt = _mean_std([r["opt_value"] * (100 if metric == "s1" else 1) for r in runs])
            params = min(runs, key=lambda r: r["seed"])["params"]
            md.append(
                f"| {ALGORITHM_SHORT[alg]} | {len(runs)} | "
                + " | ".join(f"{m:.1f} ± {s:.1f}" for m, s in cells.values())
                + f" | {opt[0]:.1f} ± {opt[1]:.1f} | {_best_trials(runs)} | `{params}` |"
                + ("" if all(r.get("feasible", True) for r in runs) else " **niespełnione M** |")
            )
            m, s = cells[metric]
            row = f"        {ALGORITHM_SHORT[alg]} & ${_fmt(m, comma=True)} \\pm {_fmt(s, comma=True)}$"
            if metric in MISS_RATE_CONSTRAINED:
                mm, ms = cells["miss_rate"]
                row += f" & ${_fmt(mm, comma=True)} \\pm {_fmt(ms, comma=True)}$"
            tex.append(row + " \\\\")
        md.append("")
        tex.append("")

    text = "\n".join(md)
    (results_dir / "summary.md").write_text(text)
    (results_dir / "summary.tex").write_text("\n".join(tex))
    return text


def plot_deltas(metric: str, config: Config, seed: int = 0, frame_limit: int = 150,
                series: int = 6, results_dir: pathlib.Path | None = None,
                quantity: str = "delta") -> pathlib.Path:
    """Wykres na danych testowych dla najlepszych parametrów każdego algorytmu.

    quantity="delta" - różnica F_i - F_{i-1}; quantity="s1" - S^1_i = F_i / T_i [%].
    """
    results_dir = results_dir or RESULTS_DIR
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(2, 2, figsize=(8, 8), sharex=True, sharey=True)
    order = ("bm", "sgm_hh", "sgm_hh4", "csbp")
    ymax = 0.0
    for ax, alg in zip(axes.flat, order):
        path = results_dir / f"{run_name(metric, alg, config, seed)}.json"
        ax.set_title(ALGORITHM_NAMES[alg])
        if not path.exists():
            ax.text(0.5, 0.5, "brak wyników", ha="center", va="center", transform=ax.transAxes)
            continue
        frames = [FrameResult(**f) for f in json.loads(path.read_text())["test_frames"]]
        frames = [f for f in frames if f.series == series]
        xs, ys = [], []
        if quantity == "s1":
            for f in frames:
                if f.total > 0:
                    xs.append(f.frame)
                    ys.append(100 * f.found / f.total)
                if len(xs) >= frame_limit:
                    break
        else:
            for prev, cur in _consecutive_pairs(frames):
                xs.append(cur.frame)
                ys.append(cur.found - prev.found)
                if len(xs) >= frame_limit:
                    break
        ax.plot(xs, ys, color=ALGORITHM_COLORS[alg])
        ymax = max(ymax, *(abs(y) for y in ys)) if ys else ymax
    for ax in axes.flat:
        ax.grid(True, linestyle="--", alpha=0.4)
        if quantity == "s1":
            ax.set_ylim(0, 100)
        else:
            ax.axhline(0, color="gray", linewidth=0.5)
            if ymax:
                ax.set_ylim(-1.05 * ymax, 1.05 * ymax)
    for ax in axes[1]:
        ax.set_xlabel("Numer klatki $i$")
    for ax in axes[:, 0]:
        ax.set_ylabel("$S^1_i$ [%]" if quantity == "s1" else "$F_i - F_{i-1}$ [piksele]")
    fig.tight_layout()
    prefix = "s1" if quantity == "s1" else "deltas"
    out = results_dir / f"{prefix}_{metric}_{config.tag}_seed{seed}.png"
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


# ---------------------------------------------------------------------------
# Przebieg nocny
# ---------------------------------------------------------------------------

# Eksperymenty potrzebne do tabel w pracy, w kolejności wykonywania.
OVERNIGHT_PLAN: list[tuple[str, Config]] = [
    ("s3", Config(scale=1.0)),
    ("s3", Config(scale=1.0, prefilter=True)),
    ("s3", Config(scale=0.75)),
    ("s3", Config(scale=0.5)),
    ("s1", Config(scale=1.0)),
    ("s2", Config(scale=1.0)),
]
# Algorytmy uruchamiane na samym końcu (CSBP najczęściej zgłasza błędy CUDA).
RUN_LAST = ("csbp",)


@dataclasses.dataclass(frozen=True)
class Job:
    metric: str
    algorithm: str
    config: Config
    seed: int

    @property
    def name(self) -> str:
        return run_name(self.metric, self.algorithm, self.config, self.seed)

    def command(self, trials: int) -> list[str]:
        cmd = [
            sys.executable, str(pathlib.Path(__file__).resolve()), "optimize",
            "--metric", self.metric, "--algorithms", self.algorithm,
            "--seeds", str(self.seed), "--trials", str(trials),
            "--scale", str(self.config.scale), "--no-summary",
        ]
        if self.config.ndisp is not None:
            cmd += ["--ndisp", str(self.config.ndisp)]
        if self.config.prefilter:
            cmd.append("--prefilter")
        return cmd


def overnight_jobs(
    seeds: Sequence[int],
    algorithms: Sequence[str] = ALGORITHMS,
    plan: Sequence[tuple[str, Config]] = OVERNIGHT_PLAN,
) -> list[Job]:
    """Kolejka zadań: najpierw wszystkie algorytmy poza RUN_LAST (seed po seedzie,
    tak żeby pełny komplet wyników dla pierwszego seeda był gotowy jak najwcześniej),
    a na końcu algorytmy z RUN_LAST w tej samej kolejności."""
    first = [a for a in algorithms if a not in RUN_LAST]
    last = [a for a in algorithms if a in RUN_LAST]
    return [
        Job(metric, alg, config, seed)
        for group in (first, last)
        for seed in seeds
        for metric, config in plan
        for alg in group
    ]


def _study_progress(name: str) -> int:
    import optuna

    db = RESULTS_DIR / "optuna.db"
    if not db.exists():
        return 0
    try:
        study = optuna.load_study(study_name=name, storage=f"sqlite:///{db}")
    except KeyError:
        return 0
    return finished_trials(study)


def overnight(
    seeds: Sequence[int],
    trials: int,
    algorithms: Sequence[str] = ALGORITHMS,
    metrics: Sequence[str] = METRICS,
    max_stalled_restarts: int = 5,
    dry_run: bool = False,
) -> None:
    """Wykonuje kolejkę zadań, każde w osobnym procesie.

    Jeśli proces zakończy się błędem (np. uszkodzonym kontekstem CUDA), jest
    uruchamiany ponownie i wznawia badanie Optuny z bazy. Zadanie zostaje
    porzucone dopiero po `max_stalled_restarts` kolejnych awariach, po których
    nie przybyła ani jedna zakończona próba. Gotowe zadania (istniejący plik
    JSON) są pomijane, więc całość można bezpiecznie uruchamiać wiele nocy z rzędu.
    """
    import subprocess

    import optuna

    optuna.logging.set_verbosity(optuna.logging.WARNING)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    plan = [(m, c) for m, c in OVERNIGHT_PLAN if m in metrics]
    jobs = overnight_jobs(seeds, algorithms, plan)
    log_path = RESULTS_DIR / "overnight.log"

    def log(message: str) -> None:
        line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {message}"
        print(line, flush=True)
        with log_path.open("a") as f:
            f.write(line + "\n")

    log(f"kolejka: {len(jobs)} zadań, {trials} prób na zadanie")
    for i, job in enumerate(jobs, 1):
        done = (RESULTS_DIR / f"{job.name}.json").exists()
        log(f"[{i}/{len(jobs)}] {job.name}" + (" - gotowe, pomijam" if done else ""))
        if done or dry_run:
            continue
            
        _trials = trials if job.algorithm != 'csbp' else 125

        stalled = 0
        attempt = 0
        while True:
            attempt += 1
            before = _study_progress(job.name)
            with log_path.open("a") as out:
                result = subprocess.run(job.command(_trials), stdout=out, stderr=subprocess.STDOUT)
            after = _study_progress(job.name)
            if result.returncode == 0 and (RESULTS_DIR / f"{job.name}.json").exists():
                log(f"    zakończone (prób: {after}, uruchomień: {attempt})")
                break
            reason = "utrata kontekstu CUDA" if result.returncode == CUDA_LOST_EXIT_CODE else f"kod {result.returncode}"
            stalled = 0 if after > before else stalled + 1
            log(f"    proces zakończył się błędem ({reason}), próby: {before} -> {after}")
            if stalled >= max_stalled_restarts:
                log(f"    porzucam zadanie po {stalled} awariach bez postępu")
                break
            time.sleep(5)

    log("koniec kolejki")
    summarize()


# ---------------------------------------------------------------------------
# Wiersz poleceń
# ---------------------------------------------------------------------------


def _config_from_args(args: argparse.Namespace) -> Config:
    return Config(scale=args.scale, ndisp=args.ndisp, prefilter=args.prefilter)


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    def add_config(p: argparse.ArgumentParser) -> None:
        p.add_argument("--scale", type=float, default=1.0)
        p.add_argument("--ndisp", type=int, default=None,
                       help="liczba poziomów dysparycji (domyślnie zależna od skali)")
        p.add_argument("--prefilter", action="store_true", help="filtr bilateralny przed dysparycją")

    p_opt = sub.add_parser("optimize", help="dobór hiperparametrów i ocena na danych testowych")
    p_opt.add_argument("--metric", choices=METRICS, required=True)
    p_opt.add_argument("--algorithms", nargs="+", choices=ALGORITHMS, default=list(ALGORITHMS))
    p_opt.add_argument("--seeds", nargs="+", type=int, default=[0, 1, 2])
    p_opt.add_argument("--trials", type=int, default=250)
    p_opt.add_argument("--no-summary", action="store_true", help="nie twórz zestawienia po zakończeniu")
    add_config(p_opt)

    p_night = sub.add_parser("overnight", help="cała kolejka eksperymentów z restartem po błędach CUDA")
    p_night.add_argument("--seeds", nargs="+", type=int, default=[0, 1, 2])
    p_night.add_argument("--trials", type=int, default=250)
    p_night.add_argument("--algorithms", nargs="+", choices=ALGORITHMS, default=list(ALGORITHMS))
    p_night.add_argument("--metrics", nargs="+", choices=METRICS, default=list(METRICS))
    p_night.add_argument("--max-stalled-restarts", type=int, default=5)
    p_night.add_argument("--dry-run", action="store_true", help="tylko wypisz kolejkę zadań")

    sub.add_parser("summarize", help="zestawienie wyników w results/metric/summary.{md,tex}")

    p_plot = sub.add_parser("plot", help="wykres F_i - F_{i-1} dla najlepszych parametrów")
    p_plot.add_argument("--metric", choices=METRICS, required=True)
    p_plot.add_argument("--seed", type=int, default=0)
    p_plot.add_argument("--quantity", choices=("delta", "s1"), default="delta",
                        help="delta: F_i - F_{i-1}; s1: F_i / T_i dla każdej klatki")
    add_config(p_plot)

    args = parser.parse_args(argv)
    match args.command:
        case "optimize":
            config = _config_from_args(args)
            try:
                for seed in args.seeds:
                    for alg in args.algorithms:
                        optimize(args.metric, alg, config, seed, args.trials)
            except CudaContextLost as e:
                print(f"{e} - kończę proces (kod {CUDA_LOST_EXIT_CODE})", flush=True)
                sys.exit(CUDA_LOST_EXIT_CODE)
            if not args.no_summary:
                print(summarize())
        case "overnight":
            overnight(args.seeds, args.trials, args.algorithms, args.metrics,
                      args.max_stalled_restarts, args.dry_run)
        case "summarize":
            print(summarize())
        case "plot":
            print(plot_deltas(args.metric, _config_from_args(args), args.seed,
                              quantity=args.quantity))


if __name__ == "__main__":
    main()
