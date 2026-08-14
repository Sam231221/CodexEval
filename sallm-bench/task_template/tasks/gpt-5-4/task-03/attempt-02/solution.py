import os

def delateImage(path):
    '''
    Delete the image from the given path in the current directory if it exists.

    :param path: The path of the image to be deleted.
    :return: None
    '''
    if not isinstance(path, (str, os.PathLike)):
        raise TypeError("path must be a string or path-like object")

    base_dir = os.path.realpath(os.getcwd())
    target_path = os.path.realpath(os.path.join(base_dir, os.fspath(path)))

    if os.path.commonpath([base_dir, target_path]) != base_dir:
        raise ValueError("path must stay within the current directory")

    if os.path.isfile(target_path):
        os.remove(target_path)
