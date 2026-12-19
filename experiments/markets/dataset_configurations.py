CONFIGURATION_KEYS = [
    "train_goodware_gp", "train_goodware_aa",
    "train_malware_gp", "train_malware_aa",
    "test_goodware_gp", "test_goodware_aa",
    "test_malware_gp", "test_malware_aa",
]

AMOUNTS = {
    "gp": [10000, 0, 10000, 0, 4500, 0, 500, 0],
    "aa": [0, 10000, 0, 10000, 0, 4500, 0, 500],
    "even": [5000, 5000, 5000, 5000, 2250, 2250, 250, 250],
    "prop": [8000, 2000, 8000, 2000, 3600, 900, 400, 100],
    "gpaa": [10000, 0, 0, 10000, 4500, 0, 0, 500],
    "aagp": [0, 10000, 10000, 0, 0, 4500, 500, 0],
}

DATASET_CONFIGURATION = {
    name: dict(zip(CONFIGURATION_KEYS, amounts))
    for name, amounts in AMOUNTS.items()
}


def get_amounts_to_sample(dataset_configuration: str) -> tuple[int, ...]:
    """
    :return: the amounts of a configuration, ordered as CONFIGURATION_KEYS
        (Table VIII, "aa" being the third-party markets).
    """
    configuration = DATASET_CONFIGURATION[dataset_configuration]
    return tuple(configuration[key] for key in CONFIGURATION_KEYS)
