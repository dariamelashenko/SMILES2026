import json
import gdown

import numpy as np
from scipy.io import loadmat

from task_and_baseline import baseline, build_task_helpers

# Download the dataset
url = "https://drive.google.com/file/d/1BBHVSI4KB-B8OX46eN1Nm4ARCeq6Rui4/view?usp=sharing"
downloaded_file = "challenge.mat"
gdown.download(url, downloaded_file, quiet=False, fuzzy=True)

data = loadmat("challenge.mat", simplify_cells=True)
tx = data["tx"].astype(np.complex128)
rx = data["rx"].astype(np.complex128)
Fs = float(data["Fs"])
N, _ = tx.shape

tx_n = tx / (np.sqrt(np.mean(np.abs(tx) ** 2, axis=0, keepdims=True)) + 1e-30)
helpers = build_task_helpers(tx_n, Fs, N)


def your_canceller(tx_n, rx):
    """Daria Zhurikhina's solution for the challenge."""
    from task_and_baseline import MODEL_LAGS, MODEL_SUBSET, shift_signal, shifted_window

    bp = helpers["score_filter"]
    fit_tx = helpers["fit_tx_prediction"]

    # Some functions to help with the implementation of the solution
    def as_band_matrix(x):
        return np.column_stack([bp(x[:, ch]) for ch in range(x.shape[1])])

    def fit_from_terms(terms, target):
        x_train = np.column_stack(
            [
                shifted_window(term, lag, MODEL_SUBSET.start, MODEL_SUBSET.stop)
                for term in terms
                for lag in MODEL_LAGS
            ]
        )
        gram = x_train.conj().T @ x_train + 1e-6 * np.eye(x_train.shape[1])

        pred = np.zeros_like(target)
        for ch in range(target.shape[1]):
            y = bp(target[:, ch])[MODEL_SUBSET]
            coef = np.linalg.solve(gram, x_train.conj().T @ y)
            coef = coef.reshape(len(terms), len(MODEL_LAGS))

            ch_pred = np.zeros(target.shape[0], dtype=np.complex128)
            for term_idx, term in enumerate(terms):
                for c, lag in zip(coef[term_idx], MODEL_LAGS):
                    ch_pred += c * shift_signal(term, lag)
            pred[:, ch] = ch_pred

        return pred

    def rank1_part(band):
        cov = band.conj().T @ band / band.shape[0]
        _, vecs = np.linalg.eigh(cov)
        common = band @ vecs[:, -1]
        norm = np.vdot(common, common) + 1e-30

        return np.column_stack(
            [
                (np.vdot(common, band[:, ch]) / norm) * common
                for ch in range(band.shape[1])
            ]
        )

    #Take the baseline prediction as a starting point
    rx_after_tx = baseline(tx_n, rx, fit_tx)

    #Add some extra terms to the model, which are not in the baseline
    extra_pairs = (
        (2, 5),
        (5, 2),
        (4, 1),
        (1, 4),
        (4, 3),
        (3, 4),
        (4, 5),
        (5, 4),
    )
    extra_terms = [bp(tx_n[:, i] ** 2 * tx_n[:, j].conj()) for i, j in extra_pairs]
    extra_prediction = fit_from_terms(extra_terms, rx_after_tx)

    rx_after_extra_tx = rx_after_tx - 1.10 * extra_prediction

    #Compute the rank-1 residual
    rank1_residual = rank1_part(as_band_matrix(rx_after_extra_tx))

    return rx_after_extra_tx - rank1_residual


print("\n=== Baseline ===")
baseline_reds, baseline_avg = helpers["score"](
    rx, baseline(tx_n, rx, helpers["fit_tx_prediction"]), label="baseline"
)

print("=== Your Solution ===")
yours_reds, yours_avg = helpers["score"](rx, your_canceller(tx_n, rx), label="yours")

results = {
    "baseline": {
        "per_channel_db": baseline_reds,
        "average_db": baseline_avg,
    },
    "yours": {
        "per_channel_db": yours_reds,
        "average_db": yours_avg,
    },
}

with open("results.json", "w", encoding="utf-8") as f:
    json.dump(results, f, indent=2)
