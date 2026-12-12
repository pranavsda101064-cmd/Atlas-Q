"""Dataset acquisition and preparation."""

from atlasq.datasets.faultseg import (
    CLASS_NAMES,
    FAULTSEG_DOI,
    FAULTSEG_LABELS_MD5,
    FAULTSEG_LABELS_URL,
    build_detection_dataset,
    download_labels_zip,
    parse_label_line,
)

__all__ = [
    "CLASS_NAMES",
    "FAULTSEG_DOI",
    "FAULTSEG_LABELS_URL",
    "FAULTSEG_LABELS_MD5",
    "build_detection_dataset",
    "download_labels_zip",
    "parse_label_line",
]
