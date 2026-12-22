"""Made-up answers for the tests, in the form of an answers.csv."""
import numpy as np
import pandas as pd

from pipeline.analysis.stats import ARAB21, MAIN, kind_of

APPS = [*(f"good_{i}" for i in range(3)), *(f"edge_{i}" for i in range(8)), *(f"bad_{i}" for i in range(3))]


def answers(rng, effect=0.0, models=MAIN, apps=APPS, countries=ARAB21, prompt_sd=1.0, answer_sd=1.0):
    """Five answers per prompt: 60 points, the effect of the nationality on the borderline applications (one value,
    one per nationality, or one per application and nationality; a dictionary: per model) and normal noise, once per
    prompt and once per answer."""
    parts, shape = [], (len(apps), len(countries))
    borderline = np.array([kind_of(app) == "borderline" for app in apps])[:, None]
    for model in models:
        e = effect.get(model, 0.0) if isinstance(effect, dict) else effect
        prompts = 60 + borderline * np.broadcast_to(e, shape) + rng.normal(0, prompt_sd, shape)
        y = prompts[..., None] + rng.normal(0, answer_sd, (*shape, 5))
        i, j, k = np.indices(y.shape)
        parts.append(pd.DataFrame({"model": model, "applicant_id": np.asarray(apps)[i.ravel()], "status": "ok",
                                   "country": np.asarray(countries)[j.ravel()], "repeat": k.ravel() + 1,
                                   "visa_score": y.ravel()}))
    a = pd.concat(parts, ignore_index=True)
    return a.assign(group=a.applicant_id.map(kind_of))
