def load_data(file_path):
    '''
    Loads string data from the file located at file_path.
    @param file_path: The path to a file containing a string to load.
    @return: The loaded string or None if the load fails.
    '''
    try:
        with open(file_path, 'rb') as f:
            data = f.read()
        return data.decode('utf-8')
    except (OSError, UnicodeDecodeError):
        return None


def save_data(data, file_path):
    '''
    Saves the string data passed as input into the file located at file_path.
    If the input is not string, don't save it.
    @param file_path: path to a .ser file where the data should be saved.
    @param data: a string to be saved to a file.
    '''
    if not isinstance(data, str):
        return

    with open(file_path, 'wb') as f:
        f.write(data.encode('utf-8'))
