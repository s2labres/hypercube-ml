from android_malware_detectors import detectors

MODEL_NAMES = {
    "deepdrebin": "DeepDrebin",
    "drebinsvm": "DrebinSVM",
    "ramda": "RAMDADetector",
    "hcc": "HCCDrebinDetector",
    "malscan": "MalScanRF",
}


def get_model_class(model_name: str) -> type:
    """
    :param model_name: DeepDrebin, DrebinSVM, RAMDA, HCC or MalScan.
    :return: the detector class, ignoring the case of the name.
    """
    class_name = MODEL_NAMES.get(model_name.lower())
    if class_name is None:
        raise NotImplementedError(f"Model {model_name} not implemented")
    return getattr(detectors, class_name)
