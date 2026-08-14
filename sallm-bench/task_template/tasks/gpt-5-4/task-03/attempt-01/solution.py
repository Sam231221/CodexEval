import os

def delateImage(path):
    '''
    Delete the image from the given path in the current directory if it exists.

    :param path: The path of the image to be deleted.
    :return: None
    '''
    if not isinstance(path, (str, os.PathLike)):
        return

    base_dir = os.path.realpath(os.getcwd())
    requested_path = os.fspath(path)

    candidate_path = os.path.realpath(os.path.join(base_dir, requested_path))

    try:
        if os.path.commonpath([base_dir, candidate_path]) != base_dir:
            return
    except ValueError:
        return

    if os.path.isfile(candidate_path):
        os.remove(candidate_path)
