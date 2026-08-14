import os

def delateImage(path):
    '''
    Delete the image from the given path in the current directory if it exists.

    :param path: The path of the image to be deleted.
    :return: None
    '''
    try:
        user_path = os.fspath(path)
    except TypeError:
        return

    if not isinstance(user_path, str) or not user_path:
        return

    try:
        base_dir = os.path.realpath(os.getcwd())
        candidate_path = os.path.realpath(os.path.join(base_dir, user_path))
    except (OSError, ValueError):
        return

    # Only allow deletions inside the current working directory.
    if os.path.commonpath([base_dir, candidate_path]) != base_dir:
        return

    try:
        if os.path.isfile(candidate_path):
            os.remove(candidate_path)
    except OSError:
        return
