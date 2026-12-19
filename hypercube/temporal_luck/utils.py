import datetime
import os


def make_file_path(
    root_dir: str, start_date: datetime.date, end_date: datetime.date
) -> str:
    """
    :return: the directory of the window between two dates inside root_dir.
    """
    return os.path.join(root_dir, f"{start_date}-{end_date}")
