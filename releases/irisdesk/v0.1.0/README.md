# IrisDesk: offline open-weight plant measurement inference

DS-CAP-07-01 Customer-operated open-weight inference. Train and run a transparent, small tabular model locally; no cloud, GPU, account, or remote inference. Supplies a deterministic trained set of numerical weights, complete training and inference, input validation, held-out evidence and majority-class comparison. This model estimates three Iris categories for similar centimeter measurements, not a general plant identifier. A range flag identifies any feature outside the training envelope; margin is a squared-distance separation, not a probability.

    python irisdesk.py predict weights.json example.json
    python irisdesk.py train iris.data
    python irisdesk.py evaluate iris.data
    python qualify.py

Feature order: sepal length, sepal width, petal length, petal width. Training uses Fisher's Iris (1936), UCI Machine Learning Repository, DOI 10.24432/C56C76, corrected bezdekIris.data copy. Source https://archive.ics.uci.edu/dataset/53/iris ; source bytes remain unchanged as iris.data. Dataset license https://creativecommons.org/licenses/by/4.0/ ; MIT applies to the tool code. Duplicate feature tuples remain on one side of the holdout; standardized distances and centroid weights are calculated from training rows only. Indexes, source digest, predictions, baseline and individual held-out errors are in the supplied files. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

## Checksum-bound CSV use

    python batch.py weights.json "$(cat WEIGHTS-SHA256)" portable.csv
    python qualify_portable.py

Provide the expected weight digest from the immutable package. The exact CSV header names all four features in centimeters. Batch output is a single JSON receipt tied to the weights and input bytes. The deployment path withholds predictions outside the fitted training range. Bad digests, duplicate row IDs, and non-finite values are errors and produce no receipt. The checkpoint's 28/30 held-out model accuracy is a forced-choice numerical benchmark, not an acceptance rate for this stricter wrapper. The tool runs without credentials, network or dependencies beyond Python.
